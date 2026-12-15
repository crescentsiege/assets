"""Ore benches, scattered shale ridges and abandoned loads on the upper haul road."""
import tomllib
import numpy as np

from sluices import ground, ROUTES, pan_edge, distance
from copse import LOGS, ROCKS, STORES, BRAMBLES
from woodlot import COPSE, FIR
from canopy import SNAGS
from banks import STONES
from talus import OUTCROPS, HERBS, CHIPS, YARD
from strand import CRAGS
from roadwork import LOADS
from verges import place
from zones.groves import islands, reserve, restrictions

FAMILIES = {
    "blocking/copse": (*LOGS,*ROCKS,*STORES),
    "blocking/talus": OUTCROPS,
    "blocking/strand": CRAGS,
    "blocking/roadwork": LOADS,
    "blocking/woodlot": (*COPSE,*FIR,*SNAGS),
    "decor/banks": STONES,
    "decor/downland": (*HERBS,*CHIPS,*YARD),
    "decor/thickets": BRAMBLES,
}
GROUPS = [(OUTCROPS,ROCKS,BRAMBLES,CHIPS,HERBS),
          (CRAGS,ROCKS,STONES,HERBS,CHIPS,BRAMBLES),
          (FIR,LOGS,SNAGS,COPSE,BRAMBLES,HERBS),
          (ROCKS,CRAGS,CHIPS,STONES,BRAMBLES),
          (OUTCROPS,CRAGS,SNAGS,HERBS,CHIPS)]


def workyards():
    # Keep the mouth of the quay, the hand-in plinth and the gap between
    # the wheel and the launders open to the low road.
    yield from [
        ("provision-stack",36.4,40.6,18,1.12),("stake-bundle",42.2,40,37,1.19),
        ("slatted-case",42.6,42,9,1.13),("fuel-stack",37.4,50.4,86,1.13),
        ("quarry-tooth",49.1,43.1,121,1.86),("split-snag",54.1,41,58,1.38),
        ("provision-stack",46.7,46.4,34,1.07),("tile-hod",49.5,48.6,98,1.12),
        ("fuel-stack",47.9,51.3,86,1.03),("stake-bundle",51.9,48.3,26,1.28),
        ("hollow-stub",58.6,61.2,6,1.06),("twine-tubs",63.6,67.6,62,1.25),
        ("fuel-stack",66.4,70.5,65,1.17),("provision-stack",69.7,69.4,114,1.15),
        ("wind-shear",72.8,72.9,117,1.24),("cairn-back",74.5,78.2,125,1.82),
        ("quarry-tooth",92.9,79.1,75,1.66),("bare-crook",95.1,82.3,46,1.21),
        ("slatted-case",83.1,79.1,33,1.14),("stake-bundle",88.8,81,24,1.31),
        ("provision-stack",100.5,73.8,97,1.13),("tile-hod",98.7,71.7,17,1.22),
        ("broken-bench",105.5,69.8,124,1.91),("white-limb",111.2,69.5,124,1.4),
        ("torn-fin",114.9,92.4,76,2.33),("split-snag",121.1,91.1,87,1.32),
        ("fault-line",124.1,95.7,42,1.88),("fuel-stack",127.2,96.1,118,1.2),
        ("provision-stack",131.7,94.8,37,1.22),("tile-hod",138.7,97.9,8,1.18),
        ("slatted-case",139.1,100.5,73,1.21),("twine-tubs",144.1,102.4,21,1.12),
        ("market-load",147,100.7,37,1.03),("fuel-stack",154.5,104.1,24,1.01),
        ("fault-line",155.8,97.1,36,2.09),("high-edge",159,99.9,61,2.28),
        ("mill-face",195.7,173.8,43,1.94),("split-snag",194.7,177.5,58,1.55),
        ("fuel-stack",198.2,176,47,1.26),("provision-stack",206.6,171.8,19,1.17),
        ("tile-hod",206.1,173.4,48,1.13),("granite-knee",209.8,170.3,114,1.63),
    ]
    rng = np.random.default_rng(18126)
    for x,z in ((37,41),(42,41),(47,45),(51,47),(51,51),(66,68),(73,79),(84,81),
                (94,79),(99,73),(112,74),(123,96),(130,97),(140,100),(145,101),
                (152,105),(196,174),(199,175),(206,173),(209,172)):
        for j in range(11):
            u,v = rng.normal([x,z],[2.48,2.01])
            if pan_edge(u,v)<1.2 or min(distance(u,v,line) for line in ROUTES)<2.25:
                continue
            family = (CHIPS,HERBS,STONES,BRAMBLES,YARD)[j%5]
            yield str(rng.choice(tuple(family))),round(float(u),2),round(float(v),2),41*j,1.08


def dress(lines,walk):
    objects = tomllib.loads("\n".join(lines))["objects"]
    groups = islands("copper",objects,GROUPS,9814,127,[(519,874,957,948),(529,944,586,982),(651,940,713,981)])
    scatter(lines,walk,(*groups,*workyards()))


def windbreaks(lines,walk):
    """Cluster broken fir and shale on the exposed upper benches."""
    objects = tomllib.loads("\n".join(lines))["objects"]
    sites = [(FIR,OUTCROPS,LOGS,BRAMBLES,HERBS),(COPSE,ROCKS,SNAGS,BRAMBLES),
             (OUTCROPS,CRAGS,BRAMBLES,HERBS),(SNAGS,LOGS,COPSE,FIR,HERBS)]
    scatter(lines,walk,islands("copper",objects,sites,17435,96))


def scatter(lines,walk,sites):
    blocked = ~walk.copy()
    z,x = np.mgrid[.5:256,.5:256]
    for road in ROUTES:
        blocked[:256,:256] |= distance(x,z,road)<5
    for l,t,r,b in restrictions("copper"):
        blocked[t:b+1,l:r+1] = True
    for name,u,v,yaw,size in sites:
        group = next(folder for folder,names in FAMILIES.items() if name in names)
        if group.startswith("blocking"):
            if not reserve(walk,blocked,f"obj/{group}/{name}.glb",u,v,yaw,size):
                continue
        place(lines,ground,group,name,u,v,yaw,size)
