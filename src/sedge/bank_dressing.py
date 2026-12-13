"""Adapt Bellwater's cottage and meadow surfaces to the reed cutters' bank."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reach"))
from meadow_plants import Plants, TEXTURE
from shapes import Glb, PACKAGE, ROOF, STONE, export, material, progressive
from village import VillageSurface
from sheds import WEATHER, loft, paint


class ShakeRoof(VillageSurface):
    def face(self,points,mat,coords=None):
        if mat != ROOF:
            return super().face(points,mat,coords)
        # Cut overlapping cedar courses into both slopes. The wood atlas already
        # contains three sawn faces. Stagger their joints and expose end grain.
        direction=1 if max(p[0] for p in points)>1 else -1
        for course in range(5):
            for shake in range(-1,8):
                high=max(0,course/5-.015);low=(course+1)/5
                left=max(-2.4,-2.4+(shake+(course%2)*.5)*.74)
                right=min(2.4,-2.4+(shake+1+(course%2)*.5)*.74)-.013
                if left>=right:continue
                def point(f,z,lip):
                    return (direction*3.05*f,5.25-2.13*f+lip,z)
                verts=[point(low,right,.083),point(low,left,.083),
                       point(high,left,.012),point(high,right,.012)]
                uv=[(.25,.90),(.64,.90),(.64,.11),(.25,.11)]
                if direction<0:verts.reverse();uv.reverse()
                self.simple_face(verts,12+(course+shake)%3,uv)
                lip=[point(low,left,.083),point(low,right,.083),point(low,right,.026),point(low,left,.026)]
                self.simple_face(lip if direction>0 else lip[::-1],13)


def rushes(dest):
    mesh=Plants()
    rng=np.random.default_rng(5081)
    levels=[]
    # Build each tier from complete tussocks. The seed heads survive at distance.
    for count in (4,4,5):
        for _ in range(count):
            x,z=rng.uniform(-1.20,1.20),rng.uniform(-.73,.73)
            h=rng.uniform(.94,1.47);bend=rng.uniform(.08,.19)
            mesh.loft([(-.12,x,z,.023,.023),(h,x+bend,z,.012,.012)],4,7)
            mesh.loft([(h-.17,x+bend,z,.015,.015),(h-.14,x+bend,z,.037,.037),
                       (h+.05,x+bend+.008,z,.035,.035),(h+.08,x+bend+.009,z,.014,.014)],5,6)
            for angle in rng.uniform(0,2*np.pi,5):
                mesh.leaf(x,-.10,z,angle,rng.uniform(.25,.54),rng.uniform(.025,.052),
                          h*rng.uniform(.52,.91),int(rng.integers(0,3)))
        levels.append((len(mesh.positions),len(mesh.indices)))
    glb=Glb();material(glb,TEXTURE)
    primitive=mesh.primitive(glb)
    primitive["extensions"]={"CS_progressive_mesh":progressive(glb,levels)}
    glb.doc["extensionsUsed"].extend(("CS_shape","CS_progressive_mesh"))
    glb.doc.update(nodes=[{"children":[1],"extensions":{"CS_shape":{}}},{"mesh":0}],
                   meshes=[{"primitives":[primitive]}],scenes=[{"nodes":[0]}],scene=0)
    glb.write(dest/"reed-bed.glb")


def build():
    decor=PACKAGE/"obj/decor/sedge";decor.mkdir(exist_ok=True,parents=True)
    houses=PACKAGE/"obj/blocking/lockyard";houses.mkdir(exist_ok=True,parents=True)
    rushes(decor)
    paint()
    export("lockyard","net-shed",loft,lambda m:m.box(0,-.28,0,5.11,3.7,4.13,STONE),
           WEATHER,ShakeRoof(2))

if __name__=="__main__":build()
