"""Staging yards at the crossings and windfalls between the flank paths."""
from math import cos, sin
import tomllib
import numpy as np

from front_basin import COURTS, channel, court_edge, heights, road, sample
from banks import MEADOW, STONES
from canopy import SNAGS
from copse import BRAMBLES, LOGS, ROCKS, STORES
from roadwork import LOADS, BORDERS
from verges import place
from woodlot import BEECH, COPSE, FIR
from zones.groves import reserve, restrictions


KITS = {
    "blocking/woodlot": (*BEECH,*COPSE,*FIR,*SNAGS),
    "blocking/copse": (*ROCKS,*LOGS,*STORES),
    "blocking/roadwork": LOADS,
    "decor/thickets": BRAMBLES,
    "decor/banks": MEADOW,
    "decor/ashbed": STONES,
    "decor/hurdles": BORDERS,
}


def pockets(objects):
    """Start in the emptiest breaks. Leave a broad view along each road."""
    rng=np.random.default_rng(35094)
    x,z=rng.uniform(48,464,(2,10400))
    clear=(road(x,z)>19)&(abs(x-channel(z))>24)&(heights(x,z)<18)
    for key in COURTS:
        clear &= court_edge(x,z,key)>14
    x,z=x[clear],z[clear]
    gaps=np.full(x.shape,np.inf)

    def occupy(u,v):
        np.minimum(gaps,(x-u)**2+(z-v)**2,out=gaps)
    for obj in objects:
        u,_,v=obj['position']
        occupy(u,v)
    schemes=[
        (FIR,ROCKS,BRAMBLES,COPSE,STONES),
        (SNAGS,LOGS,BRAMBLES,MEADOW,BRAMBLES),
        (ROCKS,ROCKS,STONES,BEECH,MEADOW),
        (BEECH,BRAMBLES,FIR,LOGS,MEADOW),
    ]
    for i in range(78):
        j=gaps.argmax()
        if gaps[j]<14**2:
            break
        angle=rng.uniform(0,6.28)
        for offset,family in zip((0,-5,3.3,7,-8),schemes[i%4]):
            dx,dz=rng.uniform(-1.9,1.9,2)
            u=round(float(x[j]+cos(angle)*offset+dx),2)
            v=round(float(z[j]+sin(angle)*offset+dz),2)
            name=str(rng.choice(tuple(family)))
            yield name,u,v,int(rng.integers(360)),round(float(rng.uniform(.89,1.54)),2)
            occupy(u,v)


def yards():
    # Stack against the backs of the walls. Keep the lever side, axial
    # street, spawn cells and the view to each objective unobstructed.
    yield from [
        ("market-load",56.4,234.5,21,1.3),("dyers-stack",58.3,233.4,9,1.1),
        ("twine-tubs",57.8,235.2,9,1.05),("slatted-case",55.1,232.8,51,1.2),
        ("provision-stack",60.8,251.8,82,1.13),("stake-bundle",59.8,250.2,37,1.2),
        ("lamp-crate",60.8,260,17,1.4),("market-load",60.6,261.6,4,1.16),
        ("provision-stack",211.3,247.5,74,1.42),("fuel-stack",211,245.4,74,1.24),
        ("stake-bundle",211.3,265.2,71,1.22),("slatted-case",209.9,265,23,1.27),
        ("fuel-stack",246,239.9,73,1.2),("provision-stack",240.4,235.4,34,1.46),
        ("lamp-crate",240,237.1,12,1.34),("twine-tubs",260,247.9,38,1.31),
        ("dyers-stack",258.6,138.7,29,1.26),("twine-tubs",260.1,138.4,31,1.28),
        ("stake-bundle",247.2,136,95,1.43),("provision-stack",247,134.3,102,1.21),
        ("fuel-stack",260,388.4,80,1.32),("tile-hod",259.6,390,70,1.43),
        ("fuel-stack",249,386.3,106,1.33),("provision-stack",248.5,384.1,84,1.26),
        ("tile-hod",250.1,382.5,18,1.09),("stake-bundle",265.5,371.1,14,1.18),
        ("provision-stack",181.3,154.2,45,1.32),("stake-bundle",179.9,155,62,1.21),
        ("granite-knee",176,169,24,1.59),("forkfall",179,166,53,1.29),
        ("orchard-dome",181,169,52,1.55),("split-brow",164,153,33,1.52),
        ("ridge-spire",166,150,95,1.64),("cold-flake",161,155,119,1.34),
        ("windthrow",239,187.4,142,1.22),("rain-cape",239,184.1,75,1.31),
        ("fox-stoop",241.2,201.2,68,1.29),("split-snag",238,202.5,60,1.32),
    ]
    rng=np.random.default_rng(871)
    for x,z,angle in [(55,238,96),(56,261,76),(208,249,40),(210,264,152),
                      (241,236,135),(247,136,84),(250,382,20),(181,155,46),
                      (178,166,43),(163,154,37),(238,187,15),(240,201,118)]:
        yield str(rng.choice(tuple(BORDERS))),x,z,angle,1.4
        for i in range(8):
            u,v=rng.uniform(-2.8,2.8,2)
            family=(STONES,MEADOW,BRAMBLES,MEADOW)[i%4]
            yield str(rng.choice(tuple(family))),round(x+float(u),2),round(z+float(v),2),i*47,1.24


def dress(rows,walk):
    z,x=np.mgrid[.5:512,.5:512]
    blocked=~walk.copy()
    for a,b,c,d in restrictions('weir'):
        blocked[b:d+1,a:c+1]=True
    for u,v in ((64,256),(448,256),(53,249),(53,265),(51,276),(459,265),(459,249)):
        blocked |= (x-u)**2+(z-v)**2<5.3**2
    objects=tomllib.loads("\n".join(rows))["objects"]
    for yard,sites in [(True,yards()),(False,pockets(objects))]:
        if not yard:
            blocked |= (road(x,z)<10)|(abs(x-channel(z))<17)
            for key in COURTS:
                blocked |= court_edge(x,z,key)<7
        for name,u,v,yaw,size in sites:
            if abs(sample(u+1,v)-sample(u-1,v))>.58 or abs(sample(u,v+1)-sample(u,v-1))>.58:
                continue
            group=next(group for group,names in KITS.items() if name in names)
            if group.startswith('blocking'):
                if not reserve(walk,blocked,f"obj/{group}/{name}.glb",u,v,yaw,size):
                    continue
            place(rows,sample,group,name,u,v,yaw,size)
