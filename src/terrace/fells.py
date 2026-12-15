"""Broken stone, shelter belts and field stores on the outer sounding roads."""
import tomllib

import numpy as np

from terrace.banks import ground, shore, WEST, EAST, distance
from soundings import OATS
from banks import STONES, MEADOW
from copse import LOGS, ROCKS, STORES, BRAMBLES
from woodlot import FIR, COPSE, BEECH
from canopy import SNAGS
from roadwork import LOADS, RUINS
from strand import CRAGS
from verges import place
from zones.groves import islands, reserve, restrictions
from zones.hunting import FIELDS, track_distance

KITS = {
    "blocking/copse": (*LOGS,*ROCKS,*STORES),
    "blocking/roadwork": (*LOADS,*RUINS),
    "blocking/strand": CRAGS,
    "blocking/woodlot": (*COPSE,*BEECH,*FIR,*SNAGS),
    "decor/thickets": BRAMBLES,
    "decor/banks": (*MEADOW,*STONES),
    "decor/seedheads": OATS,
}
DRIFTS = [
    (ROCKS,CRAGS,BRAMBLES,OATS,STONES,COPSE),
    (SNAGS,LOGS,FIR,BRAMBLES,OATS),
    (CRAGS,ROCKS,CRAGS,MEADOW,STONES,OATS),
    (BEECH,COPSE,LOGS,BRAMBLES,MEADOW,FIR),
    (RUINS,ROCKS,BRAMBLES,STONES,COPSE,OATS),
    (COPSE,FIR,ROCKS,OATS,MEADOW,STONES),
]


def stations():
    # A pair of contrasting silhouettes beside the approach to each instrument.
    yield from [
        ("provision-stack",23.8,39.9,132,1.14),("fuel-stack",21.1,43.5,39,1.35),
        ("stake-bundle",18.1,34.8,31,1.18),("slatted-case",17.6,36.1,29,1.25),
        ("lyre-beech",18.4,45.1,50,1.16),("granite-knee",19.7,48.6,112,1.65),
        ("forkfall",26,47.1,28,1.27),("orchard-dome",35,35,23,1.13),
        ("twin-shoulders",41.3,53.1,14,2.24),("cold-flake",43.2,55.9,23,1.79),
        ("fuel-stack",49.4,53.6,94,1.15),("stake-bundle",46.4,52.1,119,1.31),
        ("wind-shear",49.8,58,34,1.32),("pier-foot",46.2,57,6,1.44),
        ("market-load",67.8,60.1,22,1.29),("provision-stack",71.2,60.9,48,1.18),
        ("split-brow",78.1,60.3,44,1.93),("windthrow",84,60.9,178,1.13),
        ("saw-ridge",67,67,72,1.67),("gale-table",90,65,27,1.51),
        ("torn-fin",68.4,89.2,42,2.27),("provision-stack",65,91.2,57,1.23),
        ("granite-knee",67.4,93.5,62,1.63),("split-snag",63.4,70.7,31,1.32),
        ("storm-bole",64.3,68,163,.83),("stake-bundle",65,73,51,1.36),
        ("cormorant",103.2,114,134,2.43),("heather-slab",107,115,8,1.77),
        ("provision-stack",110.2,114.1,14,1.26),("slatted-case",112.2,114.1,14,1.21),
        ("needle-beech",123.1,115.3,68,1.39),("saw-ridge",126.1,112.2,145,2.44),
        ("twin-shoulders",152,137,117,2.37),("fuel-stack",161.8,141.2,22,1.42),
        ("split-snag",161.7,130.4,17,1.16),("cairn-back",153.5,130.7,167,1.74),
        ("stake-bundle",839.1,795.2,55,1.14),("fuel-stack",840.3,796.7,21,1.24),
        ("split-brow",839.6,801,52,2.11),("lyre-beech",833.1,794.6,55,1.33),
        ("wind-shear",700,887,17,1.33),("keel",718,903,127,2.14),
        ("market-load",704.1,895.6,58,1.31),("slatted-case",700.6,898.9,32,1.3),
        ("fox-stoop",704,890,45,2.17),("stake-bundle",716,909,87,1.14),
        ("gate-pollard",723,904,90,1.29),("high-edge",729,897,130,1.83),
    ]
    rng = np.random.default_rng(3085)
    for x,z in ((19,35),(24,39),(22,43),(32,38),(46,51),(49,53),(49,49),(70,65),
                (74,62),(62,82),(63,78),(65,73),(108,116),(113,117),(154,139),
                (161,140),(839,798),(844,797),(704,896),(716,907)):
        for j in range(12):
            a,b = rng.normal([x,z],[2.74,2.21])
            if max(a,b)<192 and (min(a,b)<16 or shore(a,b)<.34):
                continue
            family = (STONES,OATS,BRAMBLES,MEADOW)[j%4]
            yield str(rng.choice(tuple(family))),round(float(a),2),round(float(b),2),j*59,1.22


def dress(lines,walk):
    objects = tomllib.loads("\n".join(lines))["objects"]
    drifts = islands("terrace",objects,DRIFTS,3185,164)
    scatter(lines,walk,(*stations(),*drifts))


def high_ground(lines,walk):
    """Occupy gaps left between the tower road and the established aspen belts."""
    objects = tomllib.loads("\n".join(lines))["objects"]
    scatter(lines,walk,islands("terrace",objects,DRIFTS,3473,106))


def scatter(lines,walk,sites):
    blocked = ~walk.copy()
    z,x = np.mgrid[.5:192,.5:192]
    for road in (WEST,EAST):
        blocked[:192,:192] |= distance(x,z,road)<5
    z,x = np.mgrid[775.5:950,660.5:881]
    blocked[775:950,660:881] |= track_distance(FIELDS["terrace"],x,z)<4
    for l,t,r,b in restrictions("terrace"):
        blocked[t:b+1,l:r+1] = True
    for name,u,v,yaw,size in sites:
        group = next(folder for folder,names in KITS.items() if name in names)
        if group.startswith("blocking"):
            if not reserve(walk,blocked,f"obj/{group}/{name}.glb",u,v,yaw,size):
                continue
        place(lines,ground,group,name,u,v,yaw,size)
