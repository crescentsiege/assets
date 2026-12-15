"""Grove islands and close roadside groups from the green to the ferry pass."""
from math import hypot, radians, sin, cos
from pathlib import Path
import tomllib

import numpy as np

from copse import ROCKS, LOGS, STORES, BRAMBLES
from landscape import ROAD, TRAIL, distance, ground
from verges import place
from woodlot import BEECH, FIR, COPSE
from roadwork import BORDERS
from zones.hunting import FIELDS, track_distance


def clump(rows, name, x, z, turn, scale=1):
    if name in ROCKS or name in LOGS or name in STORES:
        group = "blocking/copse"
    elif name in BRAMBLES:
        group = "decor/thickets"
    elif name in BEECH or name in FIR or name in COPSE:
        group = "blocking/woodlot"
    elif name in BORDERS:
        group = "decor/hurdles"
    else:
        group = "decor/banks"
    place(rows,ground,group,name,x,z,turn,scale)


def field(rows, *, seed=40319, count=146):
    """Pick new grove centres in open ground. Branch out along a local axis
    with one canopy or boulder, a secondary stem, then lower cover and litter.
    """
    server = tomllib.loads((Path(__file__).resolve().parents[1]/"zones/reach.cszsrv").read_text())
    keep = [s["confine"] for s in server["spawn"] if "confine" in s]
    for s in server["spawn"]:
        if "position" in s:
            x,_,z = s["position"]
            keep.append((x-5,z-5,x+5,z+5))
    keep.append((949,804,987,843))
    region = FIELDS["reach"]
    rng = np.random.default_rng(seed)
    sample = rng.uniform(32,992,(24000,2))
    x,z = sample.T
    free = ((x>148)|(z>148)) & (track_distance(region,x,z)>20)
    for left,top,right,bottom in keep:
        free &= (x<left-18)|(x>right+18)|(z<top-18)|(z>bottom+18)
    eligible = sample[free]
    gaps = np.full(len(eligible),np.inf)

    def occupy(a,b):
        np.minimum(gaps,(eligible[:,0]-a)**2+(eligible[:,1]-b)**2,out=gaps)

    for obj in tomllib.loads("\n".join(rows))["objects"]:
        a,_,b = obj["position"]
        occupy(a,b)

    # Sample from the roomiest pockets, keeping local gathering organic.
    groupings = (
        (BEECH, COPSE, LOGS, BRAMBLES, ("crown-fern","ditch-fern")),
        (ROCKS, ROCKS, COPSE, BRAMBLES, ("split-flake","ferry-shingle","vein-chips")),
        (FIR, FIR, BEECH, COPSE, BRAMBLES, ("broom-grass","white-spray")),
        (BEECH, ROCKS, LOGS, COPSE, BRAMBLES, ("bee-balm","brook-aster")),
        (ROCKS, LOGS, BRAMBLES, ("broom-grass","field-oats")),
    )
    for i in range(count):
        a,b = eligible[int(rng.choice(np.argpartition(gaps,-23)[-23:]))]
        heading = rng.uniform(-np.pi,np.pi)
        groups = groupings[i%len(groupings)]
        for k,source in enumerate(groups):
            t = heading + (k%2)*np.pi + rng.uniform(-.44,.44)
            shift = (0,5.5,6.3,9.3,10.4,14)[k]*rng.uniform(.88,1.11)
            u = round(float(a+shift*cos(t)),2)
            v = round(float(b+shift*sin(t)),2)
            if track_distance(region,u,v)<8 or any(l-5<u<r+5 and p-5<v<q+5 for l,p,r,q in keep):
                continue
            name = str(rng.choice(list(source)))
            scale = round(float(rng.uniform(.84,1.36)),2)
            clump(rows,name,u,v,int(rng.integers(0,360)),scale)
            occupy(u,v)


def near(rows):
    # From the landing, the high ground across the water should be wooded,
    # with two open reaches between the far banks. Mind the boar run to the west.
    stands = {
        "pool": [
            ("gate-pollard",81.6,17.1,79,.83),("gale-table",93,16.3,127,.92),
            ("orchard-dome",85.4,16,32,1.22),("bell-elm",89.1,15.8,127,1.14),
            ("woodland-stair",97,16.2,119,1.15),("hearth-crook",104,18,39,1.29),
            ("high-parasol",105,16.9,120,.94),
            ("old-court",105,34.7,44,1.08),
            ("lyre-beech",101,35,103,1.04),("storm-hook",96,38,145,1.19),
            ("riverside-fan",88,39,15,1.11),("brook-bow",83,36,195,1.24),
            ("split-hedge",77.9,35.2,135,1.12),("orchard-dome",72.7,35.5,101,.87),
            ("gale-table",66.4,35.3,176,.79),("gate-pollard",61.5,35.1,91,1.14),
            ("hearth-crook",49.8,40.9,42,1.02),("cold-wind",45.3,46.3,17,1.21),
        ],
        "green": [
            ("riverside-fan",37.6,26.1,31,1.23),("hearth-crook",40,24.1,87,1.32),
            ("gate-pollard",44.6,28.8,96,1.02),("orchard-dome",30.4,28.2,63,1.02),
            ("gale-table",24,25.4,110,1.04),("bell-elm",28.1,23.3,55,1.13),
            ("old-court",18.3,27.3,140,1.06),("lyre-beech",16.4,34.7,71,1.41),
            ("brook-bow",23.5,46.4,147,1.16),("hearth-crook",29.3,49.6,10,1.01),
            ("ridge-spire",34.2,51.4,125,1.18),("bell-elm",37.8,48.6,195,1.2),
            ("high-parasol",40.6,51.9,125,1.16),("forked-silver",43.1,54.2,51,1.44),
            ("gate-pollard",47.7,44.8,40,1.19),("gale-table",48.4,39.9,145,1.36),
        ],
        "ring": [
            ("cold-wind",65.8,87.2,95,.95),("gorge-fir",70.6,89.6,14,1.13),
            ("storm-hook",73.8,91.2,119,1.11),("old-court",81.1,94.5,77,1.14),
            ("old-court",92.2,84,12,1.23),("cloud-brush",96.8,82.1,145,1.26),
            ("nest-fork",99,79.6,16,1.21),("windbreak",96.2,76.5,162,1.46),
            ("ridge-spire",86.7,90,125,1.46),("woodland-stair",89.4,92.6,68,1.15),
            ("gale-table",87.4,77.2,168,1.18),("forked-silver",91.5,79.4,51,1.27),
        ],
        "wood": [
            ("high-saddle",46.3,74,89,1.36),("orchard-dome",51.1,77,64,1.29),
            ("lyre-beech",55.3,75.7,171,1.07),("cold-wind",59.2,78.4,281,1.6),
            ("old-court",55.4,84.8,4,1.28),("ridge-spire",52.8,89.5,16,1.29),
            ("gale-table",47.7,85.4,70,1.12),("split-hedge",38.6,67,33,1.15),
            ("gate-pollard",30.8,72,90,1.24),("hearth-crook",27.5,65.2,166,1.24),
        ],
    }
    for group in stands.values():
        for spec in group:
            clump(rows,*spec)

    # Settled heaps on the rough slopes; two open routes through the tower.
    heaps = [
        ("split-brow",103.2,22.6,34,1.38),("cold-flake",103.4,25.2,92,1.21),
        ("granite-knee",101.7,31.8,65,1.31),("lichen-table",98.6,35.6,33,1.14),
        ("fox-stoop",83.9,35.7,77,1.14),("cold-flake",89.6,37.8,21,1.26),
        ("heather-slab",69,35.25,4,.78),("cairn-back",80.9,15.2,16,1.09),
        ("fox-stoop",96,15.2,14,1.01),("granite-knee",41,26.3,24,.84),
        ("granite-knee",82.5,82.2,12,.86),("tooth-and-root",85.8,79.4,98,1.34),
        ("heather-slab",83.2,82.6,74,.92),("cold-flake",72.3,81,57,.97),
        ("fox-stoop",71.2,80.1,110,1.03),("windthrow",75.5,86.5,110,.83),
        ("split-brow",35.8,63.4,145,.94),("heather-slab",34.6,62.3,32,.83),
        ("broken-limb",28.8,63.8,55,1.09),("forkfall",33.5,70.9,134,.91),
        ("fox-stoop",39,68.3,46,1.04),("cold-flake",38.8,75.6,163,.76),
        ("storm-bole",44,71.9,17,1.08),("split-brow",46.6,81.7,31,1.23),
        ("heather-slab",44.4,81,123,1.26),("forkfall",50.1,82.3,25,1.1),
        ("cairn-back",50.4,74.1,70,1.11),("tooth-and-root",49.4,73.4,79,1.16),
    ]
    for spec in heaps:
        clump(rows,*spec)

    # Crates on the short side of the stalls, clear of the dyers and well.
    for name,x,z,yaw,scale in [
        ("dyers-stack",32.3,31.4,37,1.05),("market-load",38.2,32.4,61,1.09),
        ("provision-stack",39.6,31.5,42,1),("market-load",34.1,43.9,153,.98),
        ("provision-stack",40.6,43.8,154,.94),("fuel-stack",42,44.6,141,1),
        ("market-load",23.3,31.1,68,1.04),("fuel-stack",26.2,27.2,39,.97),
        ("provision-stack",21.2,35.2,111,.91),("dyers-stack",25.3,34.1,128,.93),
    ]:
        clump(rows,name,x,z,yaw,scale)

    # Long, broken hedges, flowers and low rails can be crossed by wildlife.
    banks = [
        (67,16.3,78,14.7),(80,15.1,97,15.2),(100.1,17.5,105.2,22.4),
        (104,26,101.3,33.9),(100.4,34.4,90,37.3),(86.1,37,75.4,31.4),
        (68.3,33.7,60.4,34.9),(60.2,32.9,53.3,33.6),(57,34.5,68,34.6),
        (71.7,35.1,75.8,33.9),(43.9,28.3,36.8,25.8),(24,24.4,30.2,29.2),
        (22.8,32,25,34.1),(32,45,36.6,45.2),(39.8,46.7,41,44.7),
        (37.4,34.2,41,34.7),(43.2,33.1,45.5,35.4),(68.1,83.2,71,85.1),
        (82.9,83.9,85.6,85.5),(84,81.2,88.5,77.1),(84.3,85.2,86.4,90.5),
        (66,83.9,71.3,86.2),(27.9,59.2,29.4,65.6),(34.8,62.1,38.7,68.2),
        (31,70.8,34.7,70.1),(39,74.6,45.7,79.2),(41.9,70.1,47,73),
        (47,73,54,75.9),(46,82.3,53.3,83.4),(48.2,85,55,90),
    ]
    for i,(x,z,u,v) in enumerate(banks):
        count = max(2,round(hypot(u-x,v-z)/2.25))
        for k in range(count):
            t = (k+.5)/count
            a = round(x+t*(u-x)+.26*sin(k*3.6),2)
            b = round(z+t*(v-z)+.22*cos(k*2.7),2)
            if min(distance(a,b,ROAD),distance(a,b,TRAIL))<1.73:
                continue
            name = list(BRAMBLES)[(i*5+k)%len(BRAMBLES)]
            clump(rows,name,a,b,round(np.degrees(np.arctan2(z-v,u-x))),round(.97+.23*cos(i+k*2.7),2))
            if (i+k)%3:
                clump(rows,("crown-fern","broom-grass","bee-balm","sun-cups")[(i+k)%4],
                      round(a+.64,2),round(b-.71,2),k*74,1.24)
    for x,z,angle,n in [(51.7,32.9,8,5),(60.4,37.8,17,4),(24.8,23.1,-43,4),
                        (41.7,33.6,-39,3),(40.1,45.4,7,3),(68.7,31.8,8,3)]:
        for k in range(n):
            a = round(x+k*2.29*cos(radians(angle)),2)
            b = round(z-k*2.29*sin(radians(angle)),2)
            clump(rows,("three-rail","flood-hurdle","hazel-bind","split-pale")[k%4],
                  a,b,angle,1.27)


def build(rows):
    field(rows)
    near(rows)
