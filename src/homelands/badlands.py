"""Spurs of copper-bearing rock and agaves beside the caravan track."""
from math import cos, sin, pi
import tomllib

import numpy as np

from land import terrain_sampler
from banks import STONES, small_shape
from canopy import SNAGS
from copse import LOGS, BRAMBLES, STORES
from country import ROADS, SIDE, trail_distance
from masonry import Masonry, agave_leaves, METAL, WOOD, BANNER, BED
from roadwork import LOADS
from verges import place
from woodlot import COPSE
from zones.groves import islands, reserve, restrictions


# Relative positions, outer rosette scale and height of the flower stalk.
FANS={
    "spear-spray":[(0,0,.76,1.87)],
    "wind-rosette":[(-.4,.1,.64,0),(.36,-.24,.36,0)],
    "ember-crown":[(-.2,-.32,.76,2.23),(.41,.61,.47,1.4)],
    "rim-bloom":[(-.67,0,.47,1.44),(.4,0,.63,0)],
    "dry-star":[(-.53,-.4,.53,0),(.29,.32,.69,2.73),(.61,-.41,.37,0)],
    "sage-cup":[(0,0,.83,0),(.82,.12,.34,0),(-.26,.71,.24,0)],
    "torch-fan":[(-.48,.16,.58,2.47),(.38,-.21,.67,2.12)],
    "coral-tips":[(-.78,.16,.41,1.25),(.06,-.19,.64,1.84),(.83,.37,.33,.98)],
    "ground-star":[(-.22,.36,.38,0),(.62,.09,.29,0),(-.47,-.39,.44,0)],
}
ORE=("broken-bench","lime-chimneys","shell-slab","fault-line","drip-ledge","quarry-tooth",
     "flint-step","eroded-v","white-hogback","mill-face","spoil-foot","book-ends")
GRASSES=("salt-ears","switch-oats","bare-panicle","wind-tuft","copper-rattle","straw-tail")
DRY=("down-thyme","chalk-star","cinder-mallow","goatsbeard","golden-mat","cotton-weed")
DEBRIS=("core-samples","hollow-cut","saw-dust","spilled-lime","split-round","tailings")
GROUPS={
    "decor/rosettes":FANS, "blocking/spoil":ORE,"decor/seedheads":GRASSES,
    "decor/downland":DRY,"decor/spoil":DEBRIS,"decor/banks":STONES,
    "decor/thickets":BRAMBLES,"blocking/copse":(*LOGS,*STORES),
    "blocking/woodlot":(*COPSE,*SNAGS),"blocking/roadwork":LOADS,
}
MOTIFS=[
    (ORE,ORE,FANS,STONES,GRASSES),
    (SNAGS,LOGS,BRAMBLES,COPSE,GRASSES,DRY),
    (ORE,FANS,ORE,DRY,FANS),
    (ORE,BRAMBLES,GRASSES,STONES,COPSE),
    (SNAGS,COPSE,FANS,GRASSES,BRAMBLES),
    (FANS,DRY,LOGS,STONES,ORE),
]


def rosette(m,design):
    for x,z,w,h in design:
        m.loft([(-.34,x,z,.31*w,.34*w),(.06,x,z,.49*w,.41*w)],6,BED)
        agave_leaves(m,x,z,w,.01)
        if h:
            m.loft([(-.12,x,z,.064,.064),(h,x+.16*w,z,.026,.032)],6,WOOD)
    yield
    for x,z,w,h in design:
        if not h:
            continue
        for i in range(8):
            angle=i*pi*.74
            y=h*(.66+.043*i)
            u,v=.18*w*cos(angle),.21*w*sin(angle)
            a=x+.16*w*y/h
            m.loft([(y,a,z,.036,.036),(y+.073,a+u,z+v,.079,.073),
                    (y+.23,a+1.1*u,z+1.1*v,.029,.031)],5,METAL if i%3 else BANNER)
    if not any(h for _,_,_,h in design):
        agave_leaves(m,.06,-.55,.28,-.06)
    yield


def build():
    for name,design in FANS.items():
        mesh=Masonry()
        small_shape(name,mesh,rosette(mesh,design),"obj/blocking/embercut/stonework.ktx2","rosettes")


def workshops():
    yield from [
        ("market-load",51.7,51.7,12,1.12),("stake-bundle",53.2,52.5,8,1.14),
        ("fuel-stack",109,91,23,1.05),("provision-stack",108,90,41,.97),
        ("quarry-tooth",117,79,142,1.4),("fault-line",116,82,40,1.51),
        ("broken-bench",154,120,28,1.69),("windthrow",157,121,43,1.4),
        ("book-ends",156,133,35,2.07),("spoil-foot",162,129,72,1.62),
        ("fuel-stack",548,435,42,1.3),("market-load",553,435,133,1.09),
        ("lime-chimneys",550,429,45,2.47),("flint-step",553,431,23,1.62),
        ("eroded-v",538,442,17,2.2),("white-hogback",540,431,7,2.31),
        ("slatted-case",550,433,121,1.42),("tile-hod",552,434,67,1.16),
        ("drip-ledge",892,836,44,2.21),("shell-slab",890,837,21,1.45),
        ("fuel-stack",887,831,70,1.31),("provision-stack",886,830,123,1.11),
        ("quarry-tooth",877,827,24,2.73),("windthrow",878,841,92,1.31),
        ("mill-face",872,841,92,1.94),("fault-line",895,842,32,2.16),
    ]
    rng=np.random.default_rng(9244)
    for x,z in ((45,48),(53,53),(78,62),(93,63),(106,74),(95,76),(118,81),(120,75),
                (76,86),(102,89),(111,99),(137,115),(148,123),(154,120),(155,134),
                (548,434),(553,431),(544,428),(889,831),(891,838),(896,842)):
        for i in range(7):
            a,b=rng.normal((x,z),1.64)
            family=(FANS,DEBRIS,STONES,DRY,GRASSES)[i%5]
            yield str(rng.choice(tuple(family))),round(float(a),3),round(float(b),3),i*47,.97


def dress(rows,walk):
    field=dict(road=ROADS["embercut"],town=192,side=SIDE,inset=18)
    objects=tomllib.loads("\n".join(rows))["objects"]
    groups=islands("embercut",objects,MOTIFS,9312,206,field=field)
    scatter(rows,walk,(*workshops(),*groups))


def thickets(rows,walk):
    # Survey again after the drywood canopy is in place. This preserves
    # the clearings occupied by the established trees and their roots.
    field=dict(road=ROADS["embercut"],town=192,side=SIDE,inset=18)
    objects=tomllib.loads("\n".join(rows))["objects"]
    groups=islands("embercut",objects,MOTIFS,1641,52,field=field)
    scatter(rows,walk,groups)


def scatter(rows,walk,placements):
    blocked=~walk.copy()
    for l,t,r,b in restrictions("embercut"):
        blocked[t:b+1,l:r+1]=True
    sample=terrain_sampler("embercut")
    for name,x,z,yaw,scale in placements:
        group=next(k for k,values in GROUPS.items() if name in values)
        if group.startswith("blocking"):
            if trail_distance("embercut",x,z)<5.5:
                continue
            if not reserve(walk,blocked,f"obj/{group}/{name}.glb",x,z,yaw,scale):
                continue
        place(rows,sample,group,name,x,z,yaw,scale)


if __name__=="__main__":
    build()
