"""Build textured area shapes, their progressive detail and solid collision."""
from pathlib import Path
import sys
import struct
from math import sqrt,dist,ceil

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from assetlib import Mesh,Glb,material,PACKAGE

STONE,WOOD,ROOF,PLASTER,WINDOW,CLOTH,BARK,LEAF,NEEDLE=range(9)
ATLAS="obj/blocking/village/reach-materials.ktx2"

def uv(mat,u,v):
    return ((mat%3+.02+.96*u)/3,(mat//3+.02+.96*v)/3)

class Surface(Mesh):
    map_uv = staticmethod(uv)

    def face(self,points,mat,coords=None):
        if len(points)==4 and mat in (STONE,ROOF,PLASTER):
            a,b,c,d=points
            cols=ceil(dist(a,b)/2.2)
            rows=ceil(dist(a,d)/2.2)
            if cols*rows>1:
                def point(i,j):
                    u,v=i/cols,j/rows
                    return tuple((1-v)*((1-u)*a[k]+u*b[k])+v*((1-u)*d[k]+u*c[k]) for k in range(3))
                for j in range(rows):
                    for i in range(cols):
                        self.simple_face([point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)],mat)
                return
        self.simple_face(points,mat,coords)

    def simple_face(self,points,mat,coords=None):
        start=len(self.positions)
        a,b,c=points[:3]
        v=[b[i]-a[i] for i in range(3)]
        w=[c[i]-a[i] for i in range(3)]
        cross=(v[1]*w[2]-v[2]*w[1],v[2]*w[0]-v[0]*w[2],v[0]*w[1]-v[1]*w[0])
        length=sqrt(sum(t*t for t in cross))
        normal=tuple(t/length for t in cross)
        if coords is None:
            coords=([(0,1),(1,1),(1,0),(0,0)] if len(points)==4 else [(0,1),(1,1),(.5,0)])
        for p,(u,s) in zip(points,coords): self.vertex(p,normal,self.map_uv(mat,u,s))
        for i in range(1,len(points)-1): self.indices.extend((start,start+i,start+i+1))

    def box(self,x,y,z,w,h,d,mat):
        a,b=x-w/2,x+w/2
        c,e=z-d/2,z+d/2
        t=y+h
        for q in (((a,y,e),(b,y,e),(b,t,e),(a,t,e)),((b,y,c),(a,y,c),(a,t,c),(b,t,c)),
                  ((a,y,c),(a,y,e),(a,t,e),(a,t,c)),((b,y,e),(b,y,c),(b,t,c),(b,t,e)),
                  ((a,t,e),(b,t,e),(b,t,c),(a,t,c)),((a,y,c),(b,y,c),(b,y,e),(a,y,e))):
            self.face(q,mat)

    def loft(self,rows,sides,mat):
        start=len(self.uv)
        self.rings(rows,sides)
        self.uv[start:]=[self.map_uv(mat,u,v) for u,v in self.uv[start:]]

def progressive(glb,levels):
    # An entire building remains legible from across the green. At long range the
    # outer silhouette survives after the small applied fittings have collapsed.
    steps=[]
    distances=[]
    for (v0,i0),(v1,i1) in zip(levels,levels[1:]):
        steps.extend((i1-i0,v1-v0,0,0,0,0))
    for index,(vertices,_) in enumerate(reversed(levels)):
        threshold=45.0+index*72.0/(len(levels)-1)
        distances.extend((struct.unpack("<I",struct.pack("<f",threshold))[0],vertices))
    return {"min_vertices":levels[0][0],"min_indices":levels[0][1],
            "steps":glb.accessor(((v,) for v in steps),"SCALAR",5125),
            "lod":glb.accessor(((v,) for v in distances),"SCALAR",5125)}


def export(group,name,paint,collide,texture=ATLAS,mesh=None,*,always_lods=False):
    if mesh is None: mesh=Surface()
    levels=[(len(mesh.positions),len(mesh.indices)) for _ in paint(mesh)]
    glb=Glb()
    material(glb,texture)
    prim=mesh.primitive(glb)
    if len(mesh.indices)>900 or always_lods:
        if len(levels)<2: raise ValueError(f"{name} needs coarse geometry")
        prim["extensions"]={"CS_progressive_mesh":progressive(glb,levels)}
        glb.doc["extensionsUsed"].append("CS_progressive_mesh")
    hull=Surface()
    collide(hull)
    glb.doc["extensionsUsed"].extend(("CS_shape","CS_collision"))
    glb.doc.update(nodes=[{"children":[1],"extensions":{"CS_shape":{"collision":2}}},{"mesh":0},{"mesh":1}],
                   meshes=[{"primitives":[prim]},{"primitives":[hull.primitive(glb,collision=True)]}],
                   scenes=[{"nodes":[0]}],scene=0)
    glb.write(PACKAGE/f"obj/blocking/{group}/{name}.glb")
