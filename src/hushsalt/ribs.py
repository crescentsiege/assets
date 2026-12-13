"""Mineral wings left by the Hushsalt brine spring and its wooden gauge rack."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/sedge'))
from fittings import Shipyard, export, atlas, spar, OAK, BRONZE, SLATE, PAINT

DEST = ROOT/'package/obj/blocking/hushsalt'
TEXTURE = 'obj/blocking/hushsalt/evaporite.ktx2'


def mineral(mesh):
    # One long stepped fin survives in the distance. Smaller blades meet at
    # its base as windward brine deposits coalesce.
    mesh.loft([(-.60,0,0,2.1,.85), (.38,0,0,2.30,.91),
               (1.6,.20,.08,1.74,.46), (3.45,.51,.17,1.10,.25),
               (4.15,.86,.19,.34,.11)], 6, SLATE)
    yield
    for sign in (-1,1):
        mesh.loft([(-.45,sign*.75,-.24,1.0,.57),(.53,sign*.94,-.20,.81,.41),
                   (2.05,sign*1.44,-.21,.56,.22),(2.43,sign*1.58,-.24,.13,.08)],6,PAINT)
    yield
    for i in range(4):
        mesh.loft([(-.3,-1.22+i*.7,.63,.41,.27),(.33,-1.25+i*.71,.58,.34,.25),
                   (.63+.11*(i%2),-1.18+i*.72,.48,.15,.12)],6,SLATE)
    yield


def gauges(mesh):
    for x in (-1.3,1.3):
        mesh.box(x,-.34,0,.29,2.60,.31,OAK)
    mesh.box(0,1.86,0,2.9,.19,.26,OAK)
    yield
    for x,length in ((-.8,1.04),(-.28,1.25),(.26,.9),(.81,1.45)):
        spar(mesh,(x,1.85,0),(x,1.85-length,.02),.065,BRONZE,6)
        mesh.box(x,1.76-length,.015,.22,.11,.13,PAINT)
    yield
    for x in (-1.3,1.3):
        spar(mesh,(x,.15,.05),(x*.59,1.83,.05),.075,OAK,6)
    yield


def build():
    DEST.mkdir(parents=True,exist_ok=True)
    texture = DEST/'evaporite.png'
    atlas(texture)
    image = Image.open(texture)
    y,x = np.mgrid[:256,:171]
    for slot, base in ((SLATE,[164,163,154]), (PAINT,[185,169,151])):
        layer = y + 11*np.sin(x/34) + 4*np.sin(x/13+y/85)
        shade = .88 + .055*np.cos(layer/11) + .15*np.exp(-((layer%36-8)/2.9)**2)
        oxide = np.exp(-((layer%68-31)/5)**2)
        rgb = shade[...,None]*base + oxide[...,None]*[12,-10,-18]
        image.paste(Image.fromarray(rgb.clip(0,255).astype('uint8')),
                    (slot%3*171,slot//3*256))
    image.save(texture)
    export('hushsalt','brine-fin',mineral,
           lambda m:m.loft([(-.35,0,0,2.25,.88),(.53,0,0,2.20,.78),
                            (2.4,.42,.12,1.24,.38),(4.15,.85,.18,.35,.12)],6,0),
           TEXTURE,Shipyard(),always_lods=True)
    export('hushsalt','depth-comb',gauges,lambda m:m.box(0,-.3,0,2.85,2.55,.32,0),
           TEXTURE,Shipyard(),always_lods=True)


if __name__ == '__main__':
    build()
