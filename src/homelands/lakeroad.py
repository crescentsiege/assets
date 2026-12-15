"""Survey camps, broken outcrops and shelter belts on Stillmere's lake road."""
import tomllib

import numpy as np

from banks import MEADOW, STONES
from canopy import SNAGS
from copse import ROCKS, LOGS, BRAMBLES, STORES
from country import LAKES, ROADS, SIDE, lake_distance, trail_distance
from land import terrain_sampler
from roadwork import LOADS, RUINS
from verges import place
from woodlot import BEECH, FIR, COPSE
from zones.groves import islands, reserve, restrictions

ASPEN = ("spire","fan-stool","wind-flag","sickle","candle-pair","amber-stool","lantern","lost-leader")
BLUFFS = ("torn-fin","whaleback","cormorant","saw-ridge","flat-iron","keel","high-edge","twin-shoulders")
WILLOW = ("punt-shade","pool-willow","river-braid","night-roost","storm-willow")
OATS = ("salt-ears","moth-weed","switch-oats","bare-panicle","blue-spray",
        "wind-tuft","copper-rattle","cut-sedge","frost-grain","straw-tail")
FAMILIES = {
    "blocking/aspen": ASPEN,
    "blocking/copse": (*ROCKS,*LOGS,*STORES),
    "blocking/roadwork": (*LOADS,*RUINS),
    "blocking/strand": (*BLUFFS,*WILLOW),
    "blocking/woodlot": (*BEECH,*FIR,*COPSE,*SNAGS),
    "decor/thickets": BRAMBLES,
    "decor/banks": (*MEADOW,*STONES),
    "decor/seedheads": OATS,
}
GROUPS = [
    (ROCKS,FIR,SNAGS,BRAMBLES,LOGS),
    (FIR,FIR,COPSE,BEECH,MEADOW,OATS),
    (ASPEN,BLUFFS,BRAMBLES,MEADOW,STONES),
    (RUINS,BEECH,BLUFFS,STONES,MEADOW),
    (LOGS,ASPEN,SNAGS,ASPEN,BRAMBLES),
    (BLUFFS,ROCKS,COPSE,STONES),
]


def camps():
    # From east gate to the two sounding piers. The stockpiles sit on the
    # uphill side of each landing, leaving a view of the water from the road.
    yield from [
        ("cold-flake",155,119,17,1.21),("fan-stool",159,122,43,1.11),
        ("fox-stoop",154,132,60,1.45),("storm-bole",158,133,145,1.19),
        ("lichen-table",163,134,13,1.15),("wind-flag",161,116,50,1.24),
        ("pool-willow",500,491,67,1.18),("flat-iron",503,490,24,1.96),
        ("sickle",496,490,84,1.16),("spire",498,487,67,1.11),
        ("provision-stack",506,488,160,1.28),("stake-bundle",508,489,120,1.21),
        ("market-load",511,492,144,1.31),("fuel-stack",513,492,100,1.12),
        ("forkfall",522,501,54,1.28),("punt-shade",520,504,72,1.36),
        ("granite-knee",521,497,42,1.57),("slatted-case",522,475,48,1.17),
        ("dyers-stack",524,477,57,1.2),("saw-ridge",521,481,19,1.53),
        ("fuel-stack",809,701,127,1.18),("twine-tubs",809,702,42,1.24),
        ("river-braid",808,708,133,1.14),("heather-slab",806,706,21,1.61),
        ("spire",819,705,250,1.07),("split-brow",829,695,12,1.22),
        ("broken-limb",823,696,26,1.28),("lost-leader",832,702,4,1.27),
        ("provision-stack",823,704,66,1.23),("linen-bales",822,706,21,1.1),
        ("high-edge",828,717,6,1.86),("windthrow",822,719,7,1.05),
        ("storm-willow",815,724,20,1.17),("cold-flake",817,720,12,1.48),
    ]
    rng=np.random.default_rng(2318)
    for x,z in ((154,118),(155,132),(162,117),(506,488),(501,490),(513,492),
                (522,499),(523,478),(807,705),(829,695),(822,706),(817,720)):
        for j in range(7):
            a,b=rng.normal((x,z),1.96)
            family=(OATS,MEADOW,BRAMBLES,STONES)[j%4]
            yield str(rng.choice(tuple(family))),round(float(a),2),round(float(b),2),47*j,1.18


def dress(rows,walk):
    field=dict(road=ROADS["stillmere"],town=192,side=SIDE,inset=18)
    objects=tomllib.loads("\n".join(rows))["objects"]
    lakes=[(x-rx,z-rz,x+rx,z+rz) for x,z,rx,rz in LAKES]
    # A second sweep fills the open grass between the survey camps.
    # Keep the original order so the established groups stay in place.
    drifts=islands("stillmere",objects,GROUPS,8162,328,lakes,field=field)
    blocked=~walk.copy()
    for l,t,r,b in restrictions("stillmere"):
        blocked[t:b+1,l:r+1]=True
    sample=terrain_sampler("stillmere")
    for name,x,z,yaw,size in (*camps(),*drifts):
        group=next(group for group,names in FAMILIES.items() if name in names)
        if lake_distance(x,z)<2.6 or trail_distance("stillmere",x,z)<3.6:
            continue
        if group.startswith("blocking") and not reserve(walk,blocked,f"obj/{group}/{name}.glb",x,z,yaw,size):
            continue
        place(rows,sample,group,name,x,z,yaw,size)
