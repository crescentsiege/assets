"""Broken gorse, white knuckles of rock and spoil banks along the two climbs."""
from functools import cache
from math import radians, cos, sin, ceil
from pathlib import Path
import tomllib

import numpy as np

from basin import P, ROOT, ROUTES, distance, ground
from talus import HERBS, OUTCROPS, CHIPS
from copse import ROCKS, LOGS, STORES, BRAMBLES
from woodlot import BEECH, COPSE, FIR
from canopy import SNAGS
import thorn
import yard
from verges import place
from zones.hunting import FIELDS, track_distance
from check_reach import collision_mesh


def group(name):
    if name in yard.STOCK:
        return "blocking/weighhouse"
    if name in thorn.THORNS:
        return "blocking/downwood"
    if name in BRAMBLES:
        return "decor/thickets"
    if name in HERBS or name in CHIPS:
        return "decor/downland"
    if name in ROCKS or name in LOGS or name in STORES:
        return "blocking/copse"
    if name in OUTCROPS:
        return "blocking/talus"
    if name in BEECH or name in FIR or name in COPSE or name in SNAGS:
        return "blocking/woodlot"
    raise KeyError(name)


@cache
def footprint(shape):
    vertices = collision_mesh(P/shape).reshape(-1,3)[:,[0,2]]
    return vertices.min(0),vertices.max(0)


def field(rows):
    # Pick the widest gaps first. Each island has a windward shoulder of
    # stone with a different sequence of shelter plants on the lee side.
    rng = np.random.default_rng(7205)
    region = FIELDS["chalkbank"]
    camps = tomllib.loads((ROOT/"src/zones/chalkbank.cszsrv").read_text())["spawn"]
    avoid = []
    for camp in camps:
        if "confine" in camp:
            avoid.append(camp["confine"])
        if "position" in camp:
            x,_,z = camp["position"]
            avoid.append((x-4,z-4,x+4,z+4))
    samples = rng.uniform(39,985,(22700,2))
    x,z = samples.T
    clear = ((x>276)|(z>276)) & (track_distance(region,x,z)>22)
    for a,b,c,d in avoid:
        clear &= (x<a-17)|(x>c+17)|(z<b-17)|(z>d+17)
    samples = samples[clear]
    dist = np.full(len(samples),np.inf)

    def reserve(u,v):
        np.minimum(dist,(samples[:,0]-u)**2+(samples[:,1]-v)**2,out=dist)

    for obj in rows:
        x,_,z = obj["position"]
        reserve(x,z)
    types = [
        (OUTCROPS,BEECH,BRAMBLES,CHIPS,HERBS),
        (FIR,LOGS,COPSE,BRAMBLES,BRAMBLES,HERBS),
        (ROCKS,OUTCROPS,SNAGS,HERBS,CHIPS),
        (LOGS,BEECH,BRAMBLES,COPSE,HERBS),
        (OUTCROPS,OUTCROPS,CHIPS,BRAMBLES,HERBS,HERBS),
    ]
    for k in range(132):
        near = np.argpartition(dist,-11)[-11:]
        x,z = samples[rng.choice(near)]
        bearing = rng.uniform(-.8,.54)+.47*sin(x/41+z/75)
        for i,family in enumerate(types[k%len(types)]):
            run = (0,6,-4,10,-8,12)[i]+rng.uniform(-.64,.64)
            offset = rng.uniform(-3,3)
            u = round(x+run*cos(bearing)-offset*sin(bearing),3)
            v = round(z+run*sin(bearing)+offset*cos(bearing),3)
            if track_distance(region,u,v)<8:
                continue
            yaw = round(-np.degrees(bearing)+rng.uniform(-29,29))
            if family in (BEECH,FIR,COPSE,SNAGS):
                yaw = int(rng.integers(360))
            size = rng.uniform(.83,1.39)
            if family in (ROCKS,OUTCROPS) and i==0:
                size *= 1.64
            yield str(rng.choice(tuple(family))),u,v,yaw,round(float(size),3)
            reserve(u,v)


def shoulders():
    # Leave the ramp between the scales and crane and the two alternate
    # climbs open. Frames can see through the gaps between the timber.
    yield from [
        ("market-load",48.4,42.1,23,1.19),("provision-stack",44.7,38.2,-32,1.18),
        ("gate-pollard",49.2,48.7,42,1.18),("storm-bole",52.4,35.8,13,.96),
        ("fuel-stack",54.3,49.2,171,1.04),("dyers-stack",57.2,43.5,24,.87),
        ("broken-bench",61,43.3,116,1.63),("gale-table",61.7,50.5,51,1.26),
        ("white-hogback",97.8,83.7,68,1.64),("low-hazel",97.4,86.6,51,1.27),
        ("storm-hook",98.6,72.3,6,1.35),("wind-shear",94.7,71.6,41,1.34),
        ("lime-chimneys",79.6,81.9,68,1.5),("split-brow",76.2,78.4,44,1.28),
        ("forkfall",80.4,74.7,9,.91),("slender-peak",77.6,85.1,46,1.42),
        ("mill-face",79.1,98.5,53,1.37),("windthrow",78.3,102.7,119,1.08),
        ("hearth-crook",78.2,108.2,37,.92),("broken-bench",93.1,103.1,20,1.35),
        ("provision-stack",90.8,107.2,17,1.1),("hollow-stub",88.9,104.1,10,1.2),
        ("fault-line",100.7,127.7,60,1.34),("low-hazel",99.1,131.7,124,1.32),
        ("bare-crook",101.3,133.9,145,1.3),("fuel-stack",112.6,133.8,67,1.29),
        ("market-load",113.9,129.7,83,.94),("spoil-foot",114.1,125.1,91,1.16),
        ("book-ends",124.2,155.8,1,1.52),("bare-crook",122.4,159.7,28,.93),
        ("forkfall",130.8,161.6,66,1.22),("slender-peak",131.4,166.3,24,.89),
        ("mill-face",132.8,148.2,22,1.64),("shell-slab",137.7,147.4,5,1.31),
        ("fuel-stack",157.5,108.5,17,1.43),("dyers-stack",162.1,103.7,76,1.03),
        ("hollow-stub",168.8,112.7,11,.97),("forkfall",169.9,106.8,80,1.01),
        ("gale-table",171,103.4,51,1.13),("quarry-tooth",169.8,116.7,25,1.35),
        ("white-limb",168.2,187.9,13,1.11),("eroded-v",172.1,189.9,12,1.39),
        ("gate-pollard",179.2,182.1,21,.92),("spoil-foot",179.2,178,73,1.18),
        ("provision-stack",176.8,180.4,46,.94),("windthrow",181.9,184.2,92,1.14),
    ]
    # Feather small plants into the mixed rubble, leaving open sky above
    # the tops of the survey stones.
    rng = np.random.default_rng(5852)
    for k,(x,z,u,v) in enumerate([
        (44,38,52,35.3),(53,36,61.3,39),(48,47,55,49),(59,45.2,64,46),
        (77,77,80,86),(91,84,96,85),(93,72,103,73),(79,98,81,106),
        (88,101,96,104),(100,125,99,134),(111,123,113,135),(104,134,101,138),
        (120,156,132,160),(127,147,140,148),(154,111,157,102),(160,110,171,116),
        (165,104,172,103),(164,183,172,190),(175,178,183,184),
    ]):
        for j,t in enumerate(np.linspace(0,1,7)):
            a = round(float(x+t*(u-x)+rng.uniform(-.34,.34)),2)
            b = round(float(z+t*(v-z)+rng.uniform(-.49,.49)),2)
            if min(distance(a,b,r) for r in ROUTES)<2.78:
                continue
            family = (BRAMBLES,HERBS,CHIPS)[(k+j)%3]
            yield str(rng.choice(tuple(family))),a,b,j*39+k*81,round(float(rng.uniform(.87,1.34)),3)


def dress(lines,walk):
    """Keep solid groups out of existing walk exclusions and roving areas."""
    objects = tomllib.loads("\n".join(lines))["objects"]
    reserved = ~walk.copy()
    z,x = np.mgrid[.5:256,.5:256]
    for road in ROUTES:
        reserved[:256,:256] |= distance(x,z,road)<2.3
    for camp in tomllib.loads((ROOT/"src/zones/chalkbank.cszsrv").read_text())["spawn"]:
        if "confine" in camp:
            a,b,c,d = camp["confine"]
            reserved[b:d+1,a:c+1] = True
        if "position" in camp:
            x,_,z = map(int,camp["position"])
            reserved[z-1:z+2,x-1:x+2] = True
    for name,x,z,yaw,scale in (*field(objects),*shoulders(),*thorn.stands(),*yard.sites()):
        folder = group(name)
        if folder.startswith("blocking"):
            lo,hi = footprint(f"obj/{folder}/{name}.glb")
            lo,hi = lo*scale-.34,hi*scale+.34
            r = ceil(np.linalg.norm(np.maximum(-lo,hi))+1)
            rows,cols = np.mgrid[int(z)-r:int(z)+r+1,int(x)-r:int(x)+r+1]
            c,s = cos(radians(yaw)),sin(radians(yaw))
            u = (cols+.5-x)*c-(rows+.5-z)*s
            v = (cols+.5-x)*s+(rows+.5-z)*c
            inside = (u>=lo[0])&(u<=hi[0])&(v>=lo[1])&(v<=hi[1])
            mask = rows[inside],cols[inside]
            if reserved[mask].any():
                continue
            reserved[mask] = True
            walk[mask] = False
        place(lines,ground,folder,name,x,z,yaw,scale)
