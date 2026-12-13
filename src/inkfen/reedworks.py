"""The woven fish creels and tall drying fans of the Inkfen netters."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/sedge'))
from fittings import OAK, PAINT, ROPE, Shipyard, atlas, export, spar

DEST = ROOT/'package/obj/blocking/inkfen'
ATLAS = 'obj/blocking/inkfen/osier.ktx2'


def creel(mesh):
    mesh.loft([(-.23,0,0,1.03,.82),(.13,0,0,1.19,.93),(.69,0,0,1.36,1.01),
               (1.23,0,0,1.02,.84),(1.50,0,0,.64,.53)],10,ROPE)
    yield
    for i in range(7):
        angle=2*pi*i/7
        x,z=cos(angle),sin(angle)
        spar(mesh,(1.16*x,-.15,.91*z),(1.37*x,.76,1.02*z),.046,OAK,5)
        spar(mesh,(1.37*x,.76,1.02*z),(.66*x,1.52,.56*z),.046,OAK,5)
    yield
    mesh.loft([(1.46,0,0,.68,.56),(1.58,0,0,.64,.53)],10,OAK)
    mesh.loft([(1.56,0,0,.54,.44),(1.61,0,0,.51,.41)],10,PAINT)
    yield


def drying_fan(mesh):
    spar(mesh,(-.58,-.42,.13),(-.24,3.10,.03),.105,OAK,7)
    spar(mesh,(.65,-.42,-.10),(.18,3.02,.02),.09,OAK,7)
    mesh.box(0,2.36,.0,2.96,.14,.16,ROPE)
    yield
    for i in range(-3,4):
        x=i*.40
        spar(mesh,(.09*x,.78,.03),(x,2.43+.14*(3-abs(i)),.02),.041,OAK,5)
    yield
    for i in range(-3,3):
        x,xx=i*.40,(i+1)*.40
        top=2.37+.11*(3-abs(i))
        mesh.simple_face([(x,top,.067),(xx,top-.055,.067),(xx*.47,1.53,.084),(x*.48,1.43,.084)],ROPE)
        mesh.simple_face([(x*.48,1.43,.071),(xx*.47,1.53,.071),(xx,top-.055,.053),(x,top,.053)],ROPE)
    yield


def build():
    DEST.mkdir(parents=True,exist_ok=True)
    texture=DEST/'osier.png'
    atlas(texture)
    image=Image.open(texture)
    y,x=np.mgrid[:256,:171]
    # Pale, split willow passes over and under the darker upright reeds.
    stripe=(y//13)%2
    lift=(x//18+stripe)%2
    seam=np.minimum(y%13,12-y%13)/6
    upright=np.exp(-((x%18-9)/2.8)**2)
    shade=.76+.13*seam+.20*upright*lift+.09*np.sin(y*.42+x*.032)
    tile=shade[...,None]*[142,137,96]
    image.paste(Image.fromarray(np.uint8(tile.clip(0,255))), (ROPE%3*171,ROPE//3*256))
    image.save(texture)
    export('inkfen','river-creel',creel,lambda m:m.loft([(-.23,0,0,1.12,.91),(.74,0,0,1.32,.99),(1.58,0,0,.60,.50)],8,0),ATLAS,Shipyard(),always_lods=True)
    export('inkfen','drying-fan',drying_fan,lambda m:m.box(0,-.4,0,1.38,3.34,.30,0),ATLAS,Shipyard(),always_lods=True)


if __name__=='__main__':
    build()
