"""Low islands of willow, bank debris and scrub around the two ferry approaches."""
from math import cos, sin, ceil, radians
from pathlib import Path
import tomllib

import numpy as np
from check_reach import collision_mesh
from copse import ROCKS, LOGS, BRAMBLES, STORES
from canopy import SNAGS
from sheds import yards
from yards import DESIGNS
from woodlot import BEECH, FIR, COPSE
from strand import WILLOWS, CRAGS
from land import ground, bank, south, tow
from verges import place
from zones.hunting import FIELDS, track_distance

ROOT = Path(__file__).resolve().parents[2]
REEDS = ("round-rush","wet-dock","fan-sedge","water-flags","ochre-panicle")
GRAVEL = ("split-flake","ferry-shingle","twin-caps","vein-chips")
BLOOM = ("white-spray","bee-balm","brook-aster","sun-cups","crown-fern")


def islands(objects):
    region = FIELDS["sedge"]
    server = tomllib.loads((ROOT/"src/zones/sedge.cszsrv").read_text())
    avoid = [r["confine"] for r in server["spawn"] if "confine" in r]
    for r in server["spawn"]:
        if "position" in r:
            x,_,z = r["position"]
            avoid.append((x-4,z-4,x+4,z+4))
    avoid.append((916,714,972,772))
    rng = np.random.default_rng(50721)
    sample = rng.uniform(22,1002,(21500,2))
    x,z = sample.T
    good = ((x>148)|(z>148)) & (track_distance(region,x,z)>21)
    for l,t,r,b in avoid:
        good &= (x<l-16)|(x>r+16)|(z<t-16)|(z>b+16)
    candidates = sample[good]
    nearest = np.full(len(candidates),np.inf)

    def occupy(a,b):
        d = (candidates[:,0]-a)**2+(candidates[:,1]-b)**2
        np.minimum(nearest,d,out=nearest)

    for obj in objects:
        u,_,v = obj["position"]
        occupy(u,v)
    # Coppice spreads behind the fallen wood. Scoured terraces alternate
    # between a row of standing fins and the scattered lower boulders.
    motifs = [(WILLOWS,LOGS,COPSE,BRAMBLES,REEDS),
              (ROCKS,CRAGS,BRAMBLES,GRAVEL),
              (BEECH,WILLOWS,COPSE,BRAMBLES,BLOOM,REEDS),
              (FIR,LOGS,ROCKS,COPSE,BLOOM),
              (WILLOWS,WILLOWS,LOGS,REEDS,REEDS)]
    for i in range(126):
        index = rng.choice(np.argpartition(nearest,-17)[-17:])
        a,b = candidates[index]
        axis = .5*sin(b*.02)+rng.uniform(-.8,.8)
        for k,choices in enumerate(motifs[i%len(motifs)]):
            along = (0,5,-4,8,-7,10)[k]*rng.uniform(.85,1.21)
            across = rng.uniform(-3.7,3.7)
            u = round(float(a+along*cos(axis)-across*sin(axis)),2)
            v = round(float(b+along*sin(axis)+across*cos(axis)),2)
            if track_distance(region,u,v)<9 or any(l-5<u<r+5 and t-5<v<s+5 for l,t,r,s in avoid):
                continue
            name = str(rng.choice(tuple(choices)))
            size = round(float(rng.uniform(.84,1.29)),2)
            yaw = round(float(-np.degrees(axis)+rng.uniform(-20,20))) if choices is LOGS else int(rng.integers(360))
            yield name,u,v,yaw,size
            occupy(u,v)


def margins():
    # Bank groups sit on dry ground, behind the first line of rushes.
    # Leave the cutter's camp and the approach to the ford open.
    for i,x in enumerate((15,19,23,26,31,35,40,55,58,60,66,71,76,81,85,92,95,99)):
        z = round(float(south(x))-1.3-.8*sin(x*.8),2)
        yield tuple(WILLOWS)[(3*i+i//3)%6],x,z,31*i,1.08+.13*(i%4)
        if x==55:
            yield tuple(ROCKS)[i%8],x-2.4,z+.16,19*i,1.21
        if x in (23,35,60,92):
            yield tuple(LOGS)[i%4],x+.15,z+1.56,174,.86
    for name,x,z,yaw,size in (
        ("gate-pollard",14.2,46.2,72,1.3),("dyers-stack",18.2,45.1,73,1.11),
        ("market-load",29.5,42.1,11,.94),("provision-stack",31.2,43.23,179,1.16),
        ("pool-willow",32.4,41.1,56,1.11),
        ("storm-willow",50.2,43.2,27,1.14),("fox-stoop",55.1,40.43,6,.92),
        ("storm-hook",56.7,42.1,8,1.42),("river-braid",66.8,37.9,11,1.18),
        ("forkfall",69.98,38.42,15,1.1),("brook-bow",70.6,45.8,49,1.31),
        ("market-load",84.74,32.78,17,1.03),("cold-flake",81.3,34.8,25,1.19),
        ("punt-shade",83.64,34.25,32,1.1),("night-roost",100.1,38.4,16,1.25),
        ("windthrow",103.2,40,104,.87),("granite-knee",104.6,37.4,129,1.31),
        ("pool-willow",105.6,35.8,190,1.21),("tooth-and-root",114.4,34.6,24,1.35),
        ("saw-ridge",115.2,32.1,17,1.88),("split-brow",113.6,27.6,31,1.21),
        ("storm-willow",114.1,24,21,1.28),("high-edge",116.4,29,147,2.11),
        ("fuel-stack",84.1,53.5,24,1.26),("market-load",87.9,59.82,17,.78),
        ("provision-stack",100.29,57.16,-21,1.04),("lyre-beech",101,59,11,1.14),
        ("storm-hook",91,63.9,82,1.37),("gale-table",83,60.6,118,.9),
        ("split-brow",44.26,65.36,54,1.11),("broken-limb",46.5,67.3,95,1.1),
        ("forkfall",61.8,59.2,157,.83),("cold-flake",63.2,62.1,143,1.15),
        ("lyre-beech",66,60.3,67,1.27),("hearth-crook",64.7,70.6,5,1.09),
        ("granite-knee",60.9,75.1,19,1.04),("gate-pollard",63.14,73.71,84,1.35),
        ("storm-bole",51.6,87.74,108,1.04),("tooth-and-root",51.1,91.2,117,.94),
        ("cold-flake",56.4,96.8,171,1.37),("slender-peak",58.6,99.1,33,1.18),
        ("forkfall",57.2,104.45,112,.89),("heather-slab",55.4,99.6,67,1.03),
    ):
        yield name,x,z,yaw,size

    # The river has left broken stumps and snapped limbs on the gravel.
    yield from [
        ("bare-crook",18.1,16.2,112,1.23),("wind-shear",32.1,15.7,53,1.34),
        ("split-snag",51,16.2,172,1.37),
        ("hollow-stub",74.5,13.48,9,.91),("bare-crook",89.3,13.85,62,1.11),
        ("wind-shear",98.3,36.8,127,1.12),("split-snag",107.9,31.9,136,1.13),
        ("hollow-stub",79,34.32,41,1.17),("bare-crook",62.4,38.6,75,1.13),
        ("hollow-stub",47.8,40.5,38,.93),("wind-shear",33.2,40.37,165,.97),
        ("split-snag",47.68,66.5,88,1.16),("white-limb",64.9,75.3,31,1.34),
        ("bare-crook",55.7,92.2,68,1.28),("wind-shear",49.8,89.2,21,1.32),
    ]

    edges = [(13,41,19,43),(27,42,35,42),(39,41,47,41),(49,42,58,40),
             (47,52,57,50),(60,42,68,40),(78,34,87,35),(94,36,105,40),
             (112,36,114,23),(105,34,104,27),(83,53,91,56),(96,55,102,57),
             (46,60,51,65),(58,63,65,65),(56,73,67,75),(48,68,53,67),
             (49,88,53,94),(56.9,91.1,60,97),(47,97,55,102)]
    rng = np.random.default_rng(8176)
    for i,(x,z,u,v) in enumerate(edges):
        count = max(3,round(np.hypot(x-u,z-v)/1.86))
        for j in range(count):
            t = (j+.42)/count
            a = round(x+t*(u-x)+.26*cos(i+j*1.9),2)
            b = round(z+t*(v-z)+.36*sin(i+j*3.1),2)
            if abs(b-tow(a))<1.88 or (48<a<59 and 61<b<74):
                continue
            yield tuple(BRAMBLES)[(i*3+j)%8],a,b,round(float(np.degrees(np.arctan2(z-v,u-x)))),1.03
            source = REEDS if b<43 else BLOOM
            yield str(rng.choice(source)),a-.47,b+.6,49*j,1.25


def dress(zone,walk):
    # Reserve the scaled hulls in the final walk grid, including the groves
    # outside the 128-metre inset. Decorative plants remain passable.
    cache = {}
    objects = tomllib.loads("\n".join(zone))["objects"]
    for name,x,z,yaw,scale in (*islands(objects),*margins(),*yards()):
        if name in LOGS or name in ROCKS or name in STORES:
            group = "blocking/copse"
        elif name in BRAMBLES:
            group = "decor/thickets"
        elif name in DESIGNS:
            group = "blocking/yards"
        elif name in SNAGS or name in BEECH or name in FIR or name in COPSE:
            group = "blocking/woodlot"
        elif name in WILLOWS or name in CRAGS:
            group = "blocking/strand"
        else:
            group = "decor/banks"
        place(zone,ground,group,name,x,z,yaw,scale)
        if not group.startswith("blocking/"):
            continue
        path = ROOT/f"package/obj/{group}/{name}.glb"
        if path not in cache:
            cache[path] = collision_mesh(path).reshape(-1,3)
        vertices = cache[path]*scale
        radius = ceil(np.linalg.norm(vertices[:,[0,2]],axis=1).max()+1)
        rows,cols = np.mgrid[int(z)-radius:int(z)+radius+1,int(x)-radius:int(x)+radius+1]
        c,s = cos(radians(yaw)),sin(radians(yaw))
        u = (cols+.5-x)*c-(rows+.5-z)*s
        v = (cols+.5-x)*s+(rows+.5-z)*c
        lo,hi = vertices.min(0)-.35,vertices.max(0)+.35
        occupied = (u>=lo[0])&(u<=hi[0])&(v>=lo[2])&(v<=hi[2])
        walk[rows[occupied],cols[occupied]] = False

    # Leave the reserved horizontal footprint unchanged. Scatter young, tall
    # and mature specimens along the floodplain independently of yaw.
    counts = {}
    for i,line in enumerate(zone):
        if not line.startswith("shape"):
            continue
        name = Path(tomllib.loads(line)["shape"]).stem
        # The old skyline was sunk into a coarse slope. The marl now
        # stands in front of it. Plant on the closed crest behind the
        # stone, keeping stray crowns out of the middle of the face.
        shape = tomllib.loads(line)["shape"]
        if ("/forest/" in shape or "/woodlot/" in shape or name in WILLOWS):
            u,_,v = tomllib.loads(zone[i+1])["position"]
            if min(u,v)<7:
                a,b = min(u,2.65) if u<7 else u,min(v,2.65) if v<7 else v
                zone[i+1] = f"position = [{a}, {ground(a,b)-.37:.5f}, {b}]"
        if name not in WILLOWS and name not in BEECH and name not in FIR:
            continue
        n = counts.get(name,0)
        counts[name] = n+1
        x,y,z = tomllib.loads(zone[i+3])["scale"]
        height = round(y*(.8,1.26,1.03)[n%3],4)
        zone[i+3] = f"scale = [{x},{height},{z}]"

    from zones.roadside import plant
    plant("sedge",zone,walk,ground,{
        "goods":("blocking/copse",tuple(STORES)),
        "spoil":("blocking/copse",tuple(ROCKS)),
        "tree":("blocking/strand",tuple(WILLOWS)),
        "log":("blocking/copse",tuple(LOGS)),
        "brush":("decor/thickets",tuple(BRAMBLES)),
        "herbs":("decor/banks",BLOOM+("field-oats","broom-grass")),
        "chips":("decor/banks",GRAVEL),
    })
    outlying_copse(zone,walk)


def outlying_copse(rows,walk):
    """Find room for smaller windbreaks between the lamp road and the water."""
    from zones.groves import islands as survey, reserve, restrictions
    field=FIELDS["sedge"]
    scene=tomllib.loads("\n".join(rows))["objects"]
    avoid=[(916,714,972,772)]
    groups=[
        (WILLOWS,LOGS,BRAMBLES,BLOOM),
        (CRAGS,COPSE,BRAMBLES,REEDS),
        (FIR,SNAGS,LOGS,BRAMBLES),
        (ROCKS,BEECH,WILLOWS,BLOOM),
    ]
    families={"blocking/strand":(*WILLOWS,*CRAGS),
              "blocking/copse":(*LOGS,*ROCKS),
              "blocking/woodlot":(*FIR,*BEECH,*SNAGS,*COPSE),
              "decor/thickets":BRAMBLES,
              "decor/banks":(*BLOOM,*REEDS)}
    blocked=~walk.copy()
    for l,t,r,b in [*restrictions("sedge"),*avoid]:
        blocked[t:b+1,l:r+1]=True
    for name,x,z,turn,size in survey("sedge",scene,groups,14705,86,avoid,field=field):
        group=next(k for k,names in families.items() if name in names)
        if group.startswith("blocking/") and not reserve(
                walk,blocked,f"obj/{group}/{name}.glb",x,z,turn,size):
            continue
        place(rows,ground,group,name,x,z,turn,size)
