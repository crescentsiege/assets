"""Build two low, non-blocking meadow drifts with bent blades and cupped flower heads."""
from math import cos, sin, pi
import numpy as np
from PIL import Image

from shapes import Surface, Glb, material, progressive, PACKAGE

DEST=PACKAGE/"obj/decor/meadow"
TEXTURE="obj/decor/meadow/meadow-paint.ktx2"


def palette():
    # Root, blade tip and vein colours for each strip of the painted plant atlas.
    colours=[((41,61,37),(115,141,62)),((58,75,38),(160,160,76)),
             ((38,72,40),(110,155,77)),((70,89,46),(151,174,85)),
             ((121,116,74),(241,228,170)),((119,107,95),(232,215,208)),
             ((118,86,40),(228,184,74)),((56,68,37),(114,126,61))]
    atlas=Image.new("RGB",(256,256))
    v,u=np.mgrid[0:1:128j,0:1:64j]
    for i,(root,tip) in enumerate(colours):
        amount=(1-v)*.82+.15*np.exp(-((u-.5)*12)**2)+.03*np.sin(u*33+v*8)
        rgb=np.array(root)+(np.array(tip)-root)*amount[...,None]
        atlas.paste(Image.fromarray(np.uint8(np.clip(rgb,0,255))),(i%4*64,i//4*128))
    return atlas


class Plants(Surface):
    @staticmethod
    def map_uv(slot,u,v):
        return ((slot%4+.05+.90*u)/4,(slot//4+.03+.94*v)/2)

    def leaf(self,x,y,z,angle,length,width,rise,slot):
        dx,dz=cos(angle),sin(angle)
        mid=(x+dx*length*.48,y+rise*.63,z+dz*length*.48)
        left=(mid[0]-dz*width,mid[1],mid[2]+dx*width)
        right=(mid[0]+dz*width,mid[1],mid[2]-dx*width)
        tip=(x+dx*length,y+rise,z+dz*length)
        base=(x,y,z)
        face=[base,left,tip,right]
        uv=[(.5,1),(0,.5),(.5,0),(1,.5)]
        self.simple_face(face,slot,uv)
        self.simple_face(face[::-1],slot,uv[::-1])

    def head(self,x,y,z,angle,clover):
        n=6 if clover else 7
        radius=.031 if clover else .049
        for i in range(n):
            a=angle+2*pi*i/n
            self.leaf(x,y,z,a,radius,.014 if clover else .013,.024 if clover else -.006,5 if clover else 4)
        centre=[(x+.018*cos(angle-2*pi*i/6),y+.009,z+.018*sin(angle-2*pi*i/6)) for i in range(6)]
        self.simple_face(centre,5 if clover else 6,[(.5+.4*cos(i*pi/3),.25+.18*sin(i*pi/3)) for i in range(6)])


def drift(name,seed,clover):
    rng=np.random.default_rng(seed)
    mesh=Plants()
    levels=[]
    for phase in range(3):
        for _ in range(6 if phase==0 else 7):
            x,z=rng.uniform(-.9,.9),rng.uniform(-.53,.53)
            a=rng.uniform(0,2*pi)
            for j in range(5):
                ang=a+j*1.26
                mesh.leaf(x,-.035,z,ang,rng.uniform(.11,.28),rng.uniform(.012,.026),
                          rng.uniform(.10,.31),int(rng.integers(0,3)))
            if clover:
                for j in range(3):
                    mesh.leaf(x,.05,z,a+j*2*pi/3,.083,.036,.026,3)
            for j in range(2 if phase==0 else 1):
                h=float(rng.uniform(.18,.33) if clover else rng.uniform(.23,.46))
                off=float(rng.uniform(.03,.085))
                sx,sz=x+cos(a+j)*off,z+sin(a+j)*off
                mesh.leaf(x,0,z,a+j,off,.008,h,7)
                mesh.head(sx,h,sz,a+j,clover)
        levels.append((len(mesh.positions),len(mesh.indices)))
    glb=Glb()
    material(glb,TEXTURE)
    primitive=mesh.primitive(glb)
    primitive["extensions"]={"CS_progressive_mesh":progressive(glb,levels)}
    glb.doc["extensionsUsed"].extend(("CS_shape","CS_progressive_mesh"))
    glb.doc.update(nodes=[{"children":[1],"extensions":{"CS_shape":{}}},{"mesh":0}],
                   meshes=[{"primitives":[primitive]}],scenes=[{"nodes":[0]}],scene=0)
    glb.write(DEST/(name+".glb"))


if __name__=="__main__":
    DEST.mkdir(parents=True,exist_ok=True)
    palette().save(DEST/"meadow-paint.png")
    drift("white-clover",714,True)
    drift("oxeye-drift",715,False)
