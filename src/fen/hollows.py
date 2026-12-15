"""Alder hummocks, peat shelves and the curing yards along the lamp road."""
from math import radians, cos, sin
import tomllib
import numpy as np

from mire import LAMP, DRY, POOLS, ground, distance
from strand import CRAGS, WILLOWS
from copse import BRAMBLES, LOGS, ROCKS, STORES
from canopy import SNAGS
from woodlot import COPSE, BEECH
from banks import REEDS, STONES
from poolside import MARSH
from verges import place
from zones.groves import islands, reserve, restrictions

FAMILIES = {
    "blocking/copse": (*LOGS,*ROCKS,*STORES),
    "blocking/strand": (*CRAGS,*WILLOWS),
    "blocking/woodlot": (*COPSE,*BEECH,*SNAGS),
    "decor/thickets": tuple(BRAMBLES),
    "decor/banks": (*REEDS,*STONES),
    "decor/marsh": tuple(MARSH),
}
FIELD = [(WILLOWS,LOGS,BRAMBLES,ROCKS,REEDS),
         (ROCKS,CRAGS,SNAGS,STONES,BRAMBLES),
         (BEECH,COPSE,BRAMBLES,BRAMBLES,MARSH),
         (WILLOWS,WILLOWS,SNAGS,LOGS,REEDS,MARSH),
         (CRAGS,ROCKS,STONES,COPSE,MARSH)]


def banks():
    # Follow broken reaches of the three pools rather than putting a ring
    # of evenly spaced trees around each crossing.
    rng = np.random.default_rng(7412)
    reaches = ((-83,-53,-18,19,66,116,163,207),
               (-91,-61,-37,-9,13,78,112,154,194),
               (-80,-49,-12,8,65,98,137,173,214))
    for (x,z,w,h),angles in zip(POOLS,reaches,strict=True):
        for k,angle in enumerate(angles):
            trees = (WILLOWS,ROCKS,LOGS,WILLOWS,SNAGS,COPSE,CRAGS,WILLOWS)
            for j,choices in enumerate((trees[k%8],BRAMBLES,REEDS,MARSH,STONES,BRAMBLES)):
                r = (3.8,2.41,.12,.33,.24,2.3)[j]+rng.uniform(-.61,.84)
                t = radians(angle+(1,-5,1,-3,7,6)[j]+rng.uniform(-2.3,2.3))
                a,b = round(x+(w+r)*cos(t),2),round(z+(h+r)*sin(t),2)
                if distance(a,b,LAMP)<5.5:
                    continue
                size = rng.uniform(.96,1.62)
                if choices is CRAGS:
                    size *= 1.54
                yield str(rng.choice(tuple(choices))),a,b,round(90-angle),round(float(size),3)


def village():
    yield from [
        ("pool-willow",25.9,48.3,111,1.1),("storm-bole",25.8,52.8,57,.82),
        ("market-load",28.6,47.7,42,1.16),("fuel-stack",33.8,54.1,35,1.02),
        ("dyers-stack",34.5,51.2,34,.86),("night-roost",38.3,56.2,208,1.28),
        ("provision-stack",41.7,51.2,21,1.06),("forkfall",45.9,54.1,32,.89),
        ("pool-willow",44.3,47.3,130,1.14),("market-load",37.6,52.3,23,.93),
        ("windthrow",51.6,65.7,74,.95),("split-brow",54.6,68.1,21,1.85),
        ("flood-comb",49.7,64.8,124,1.16),("storm-willow",63.6,52,79,1.57),
        ("cold-flake",65,56,31,1.35),("fuel-stack",62.8,55.5,42,1.21),
        ("heather-slab",49.7,141.7,74,1.66),("dyers-stack",48.6,144.9,74,.87),
        ("punt-shade",51.6,147.7,23,1.4),("broken-limb",50.5,152.5,179,.96),
        ("hollow-stub",40.4,150.7,18,1.41),("flood-comb",39.8,145.4,62,1.19),
        ("fuel-stack",42.2,147.6,21,1.22),("lichen-table",45.5,155,163,1.37),
        ("flood-comb",209.1,174.2,119,1.31),("dyers-stack",210.6,176.4,76,1.12),
        ("market-load",215.6,180.4,12,1.12),("granite-knee",213.5,184.1,117,1.17),
        ("provision-stack",210.7,184.7,52,1.26),("river-braid",214,186.5,49,1.47),
        ("pool-willow",222.7,184,12,1.38),("cairn-back",220,178,1,1.62),
    ]
    rng = np.random.default_rng(7142)
    for x,z in ((27,49),(33,51),(37,54),(44,48),(51,65),(64,55),
                (49,143),(44,149),(51,153),(207,176),(212,185),(217,177)):
        for j in range(10):
            a,b = rng.normal([x,z],[1.92,1.64])
            if min(distance(a,b,LAMP),distance(a,b,DRY))<1.58:
                continue
            family = (BRAMBLES,MARSH,STONES)[j%3]
            yield str(rng.choice(tuple(family))),round(float(a),2),round(float(b),2),j*67,1.07


def dress(lines,walk):
    objects = tomllib.loads("\n".join(lines))["objects"]
    # Leave the ford, the curing yard and both surveyed roads alone.
    field = islands("fen",objects,FIELD,7421,124,[(497,869,940,944)])
    scatter(lines,walk,(*field,*banks(),*village()))


def windbreaks(lines,walk):
    """Set willow and alder on the open shoulders above the Inkfen towpath."""
    objects = tomllib.loads("\n".join(lines))["objects"]
    sites = [(WILLOWS,LOGS,BRAMBLES,MARSH),(BEECH,COPSE,SNAGS,BRAMBLES),
             (CRAGS,WILLOWS,BRAMBLES,ROCKS),(SNAGS,COPSE,REEDS,MARSH)]
    scatter(lines,walk,islands("fen",objects,sites,19831,62))


def scatter(lines,walk,sites):
    occupied = ~walk.copy()
    z,x = np.mgrid[.5:256,.5:256]
    for road in (LAMP,DRY):
        occupied[:256,:256] |= distance(x,z,road)<2.4
    for l,t,r,b in restrictions("fen"):
        occupied[t:b+1,l:r+1] = True
    for name,a,b,angle,scale in sites:
        group = next(folder for folder,names in FAMILIES.items() if name in names)
        if group.startswith("blocking"):
            path = f"obj/{group}/{name}.glb"
            if not reserve(walk,occupied,path,a,b,angle,scale):
                continue
        place(lines,ground,group,name,a,b,angle,scale)
