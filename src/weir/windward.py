"""Storm-bent crowns and lee thickets along the two sides of the Spillway."""
from pathlib import Path
import tomllib

import numpy as np

from kit import PACKAGE, export
from canopy import ATLAS, Tree, tree
from woodlot import broadleaf, evergreen
from shapes import BARK
from wayside import WINDFALL
from copse import BRAMBLES
from verges import place
from zones.groves import reserve

# Narrow forks rise above the ground-level roots. Keep the lower trunk on
# the original obstacle, shifting the high foliage away from the tow rope.
ALDERS={
    "green-pair": (3.61,.08,[(-1.21,.04,5.82,1.31,2.65),(1.48,-.13,5.66,1.49,2.31)]),
    "landing-shade": (3.1,-.31,[(-2.41,0,5.11,1.65,2.58),(-.7,.4,5.43,1.55,2.54),(.31,-1.4,4.37,1.37,2.54)]),
    "root-chair": (2.85,.33,[(.22,-1.43,4.76,1.71,2.29),(.56,.87,5.81,2.1,3.72),(2,0,4.46,1.19,2.31)]),
    "weaver": (4.4,-.15,[(0,0,7.46,2.07,3.81),(-1.68,.92,6.67,1.51,2.62),(1.43,1.19,6.44,1.48,2.66)]),
    "ferry-arch": (4.74,.49,[(-.64,.1,6.27,1.67,2.28),(1.65,-.44,6.69,1.53,2.37),(2.43,.57,5.95,1.28,1.82)]),
    "frost-hollow": (3.66,.18,[(.31,.26,6.35,1.47,3.32),(-1.3,-1,5.24,1.24,2.32),(1.51,.21,5.28,1.31,2.12)]),
}

LARCHES={
    "twin-tip": [(8.82,-.74,2,[1.81,1.73,1.24,.88,.64]),(7.02,1.21,3.64,[1.36,1.03,.54])],
    "drift-crown": [(7.39,1.08,3.82,[2.26,1.53,.93])],
    "banded-crown": [(8.13,-.11,1.13,[1.43,1.34,.64,1.58,1.46,.93,.66])],
    "lightning-split": [(6.91,.82,1.6,[1.74,1.17,1.08,.67]),(5.34,-1.41,3.09,[1.31,.82])],
    "winch-tree": [(7.56,-.6,1.34,[2.24,2.05,1.58,1.14,.81,.45])],
    "low-harbour": [(5.91,.01,.92,[2.15,1.66,1.57,1.08,.67])],
    "saw-tip": [(9.4,.31,3.25,[1.45,1.76,1.23,.72,1.01,.51])],
}


def build():
    for family,paint,r,h in [(ALDERS,broadleaf,.38,5),(LARCHES,evergreen,.28,4)]:
        for i,(name,design) in enumerate(family.items()):
            lean=(-.13,.19,.061,-.09,.15,-.17,.08)[i]
            def collision(m):
                m.loft([(-.30,0,0,r,r),(h,0,0,.66*r,.66*r)],8,BARK)
            export("windward",name,lambda m:tree(m,paint,design,1861+i,lean),collision,ATLAS,Tree())


def dress(rows,walk,ground):
    rng=np.random.default_rng(1861)
    sizes={}
    skirt=[]
    for i,line in enumerate(rows):
        if not line.startswith("shape"):
            continue
        item=Path(tomllib.loads(line)["shape"])
        if item.parent.name not in ("forest","windward","strand") or item.stem=="low-coppice":
            continue
        if item.parent.name=="strand" and item.stem not in (
            "pool-willow","flood-comb","punt-shade","river-braid","night-roost","storm-willow"):
            continue
        x,_,z=tomllib.loads(rows[i+1])["position"]
        sx,sy,sz=tomllib.loads(rows[i+3])["scale"]
        n=sizes.get(item.stem,0)
        sizes[item.stem]=n+1
        rows[i+3]=f"scale=[{sx},{round(sy*(.78,1.24,1.01)[n%3],4)},{sz}]"
        if 12<min(x,z,128-x,128-z):
            skirt.append((x,z))
    blocked=~walk.copy()
    for i,(x,z) in enumerate([(38,42),(23,51),(40,53),(59,42),(77,43),(101,43),
                              (89,54),(35,75),(42,85),(57,85),(67,85),(85,77),
                              (91,88),(99,79),(105,68),(23,86),(82,87)]):
        names=("amber-stool","fan-stool","wind-flag","sickle","lost-leader","lantern")
        group,name="aspen",names[i%len(names)]
        if i%3==1:
            group,name="woodlot",("split-snag","bare-crook","white-limb")[(i//3)%3]
        yaw=int(rng.integers(360))
        scale=round(float(rng.uniform(.84,1.2)),3)
        if reserve(walk,blocked,f"obj/blocking/{group}/{name}.glb",x,z,yaw,scale):
            place(rows,ground,"blocking/"+group,name,x,z,yaw,scale)
            skirt.append((x,z))
    for i,(x,z) in enumerate(skirt):
        for j in range(2):
            a=1.27*i+j*2.3
            u,v=round(float(x+.95*np.cos(a)),3),round(float(z+.95*np.sin(a)),3)
            if abs(ground(x,z)-ground(u,v))>.36:
                continue
            if j:
                place(rows,ground,"decor/thickets",tuple(BRAMBLES)[i%len(BRAMBLES)],u,v,34*i,.82)
            else:
                place(rows,ground,"decor/wayside",WINDFALL[i%len(WINDFALL)],u,v,27*i,1.38)


if __name__=="__main__":
    build()
