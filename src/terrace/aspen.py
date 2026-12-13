"""Aspen groves in the lee of the ash banks, with exposed white bark and hanging leaves."""
from math import cos, sin, pi
from pathlib import Path
import sys
import tomllib

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from terrace.banks import P, ground, WEST, EAST, shore, distance
from canopy import Tree, tree, FRESH, SNAGS
from forest import crown
from shapes import LEAF, BARK, NEEDLE, export

SEED = 9361
ATLAS = "obj/blocking/aspen/leaves.ktx2"

# Fork, displacement and lean of the leader. Each branch has a position,
# crown width and terminal height. Crowns taper toward the tallest spire.
GROVE = {
    "spire": (2.81,.29,.12,[(-.21,.03,7.61,1.08,4),(-.95,.27,5.27,1.04,3.54),(.91,-.37,5.37,.91,3.07)]),
    "wind-flag": (3.32,-.53,-.17,[(-1.22,0,6.03,1.6,3.67),(.82,.16,4.6,.94,2.47)]),
    "candle-pair": (1.3,-.06,.02,[(-1.08,-.31,6.71,1.13,4.26),(.97,.31,5.47,.94,3.5)]),
    "amber-stool": (1.44,.19,.21,[(-1.45,-.3,3.46,1.67,2.18),(.63,.59,4.29,1.63,2.92),(1.11,-.78,3.36,.88,2.39)]),
    "lantern": (3.85,.1,-.08,[(-.78,.39,5.34,1.33,2.37),(.09,-.19,7.19,1.77,3.48),(1.37,.21,5.59,1.13,3)]),
    "lost-leader": (2.26,-.43,-.11,[(-2.19,0,4.98,1.21,3.5),(.78,.78,5.14,1.19,2.86),(.36,-.74,4.42,1.14,1.98)]),
    "fan-stool": (1.59,-.16,.09,[(-1.95,0,4,1.22,2.6),(-.34,.73,5.76,1.31,3.69),(1.49,-.16,4.54,1.17,2.77)]),
    "sickle": (2.12,.81,.21,[(1.56,.39,6.2,1.21,4.33),(2.29,-.47,4.08,1.24,2.48)]),
}


def pigments():
    rng = np.random.default_rng(SEED)
    atlas = Image.new("RGB",(1024,1024))
    v,u = np.mgrid[0:1:512j,0:1:512j]

    def grain(w,h):
        a = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(a.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,tone in enumerate(((172,165,141),(135,141,57),(147,87,33),(209,164,58))):
        light = 17*grain(214,347)+19*grain(34,28)+24*grain(8,6)+(.51-v)*55
        if not i:
            light += 24*grain(53,9)+16*grain(22,135)
            marks = grain(7,137)+.45*grain(28,119)
            light -= 96*np.clip(4*marks-2.62,0,1)+67*v**5
        else:
            light += 22*grain(72,59)
        patch = Image.fromarray(np.uint8(np.clip(tone+light[...,None],0,255)))
        pen = ImageDraw.Draw(patch)
        if i:
            for x,y in rng.integers(0,512,(4831,2)):
                r = int(rng.integers(3,7))
                fill = tuple(int(np.clip(c+light[y,x]+rng.uniform(-21,19),0,255)) for c in tone)
                pen.polygon([(x,y-r),(x+r,y),(x,y+r+2),(x-r,y+1)],fill=fill)
        atlas.paste(patch,(i%2*512,i//2*512))
    atlas.save(P/"obj/blocking/aspen/leaves.png")


def branches(m,design):
    fork,bend,_,arms = design
    m.loft([(-.48,0,0,.41,.4),(.31,0,0,.28,.24),
            (fork*.63,bend*.31,0,.21,.17),(fork,bend,0,.14,.12)],8,BARK)
    for i,(x,z,y,w,h) in enumerate(arms):
        m.loft([(fork*.64,bend*.32,0,.13,.12),(fork,bend,0,.12,.11),
                (fork+.31*(y-fork),.76*x,.61*z,.088,.093),(y,x,z,.045,.05)],6,BARK)
        crown(m,x,y,z,w,h,.88*w,LEAF,i*2.34)
    yield
    for i,(x,z,y,w,h) in enumerate(arms):
        for j in range(12):
            angle = j*2.4+1.13*i
            u,v = x+.81*w*cos(angle),z+.73*w*sin(angle)
            for k in range(3):
                m.leaf(u,y+h*(.11*sin(1.73*j)-.081*k),v,angle+.51*k,.35,.14,
                       -.36+.14*cos(angle),NEEDLE if (j+k)%5==0 else FRESH)
    yield


def build():
    pigments()
    for i,(name,design) in enumerate(GROVE.items()):
        fork,bend,lean,_ = design
        def trunk(m):
            m.loft([(-.41,0,0,.42,.42),(fork,bend+lean*(fork-.52),0,.18,.18)],8,BARK)
        export("aspen",name,lambda m: tree(m,branches,design,SEED+i,lean),trunk,ATLAS,Tree())
    from banks import STONES, small_shape
    from wayside import cobble
    from tuff import ATLAS as FALL, Bedding, CINDER, ASH, LAPILLI
    rng = np.random.default_rng(SEED)
    for name,profile in STONES.items():
        m = Bedding()
        def grit():
            for j,(x,z,w,d,h,n) in enumerate(profile):
                cobble(m,rng,x,z,w,d,.71*h,n,(CINDER,LAPILLI,ASH)[j%3])
            yield
            for x,z,w,d,h,n in profile:
                cobble(m,rng,x+.47*w,z+.83*d,.51*w,.48*d,.47*h,n,CINDER)
            yield
        small_shape(name,m,grit(),FALL,"ashbed")


def thin(rows):
    from banks import STONES
    from woodlot import FIR, BEECH
    count = {}
    for i in reversed(range(len(rows))):
        if not rows[i].startswith("shape"):
            continue
        path = Path(tomllib.loads(rows[i])["shape"])
        group = path.parent.name
        if group=="banks" and path.stem in STONES:
            rows[i] = rows[i].replace("/banks/","/ashbed/")
        if group in ("thickets","seedheads"):
            x,_,z = tomllib.loads(rows[i+1])["position"]
            trim = min((x-a)**2+(z-b)**2 for a,b in ((59,84),(24,35),(46,45),(67,62)))
            if trim>27:
                continue
            factor = .37 if trim<12 else .63
        elif group=="woodlot" and (path.stem in FIR or path.stem in BEECH):
            n = count.get(path.stem,0)
            count[path.stem] = n+1
            factor = (.79,1.21,.98)[n%3]
        else:
            continue
        if not rows[i+3].startswith("scale"):
            rows.insert(i+3,"scale = [1,1,1]")
        a,b,c = tomllib.loads(rows[i+3])["scale"]
        rows[i+3] = f"scale = [{a},{round(b*factor,4)},{c}]"


def dress(rows,walk):
    from verges import place
    from zones.groves import reserve, restrictions
    from zones.hunting import FIELDS, track_distance
    from zones.waygates import gates
    thin(rows)
    blocked = ~walk.copy()
    for _,x,z,_ in gates("terrace"):
        blocked[int(z)-4:int(z)+5,int(x)-4:int(x)+5] = True
    z,x = np.mgrid[.5:192,.5:192]
    for road in (WEST,EAST):
        blocked[:192,:192] |= distance(x,z,road)<5
    z,x = np.mgrid[761.5:1011,565.5:887]
    blocked[761:1011,565:887] |= track_distance(FIELDS["terrace"],x,z)<5
    for l,t,r,b in restrictions("terrace"):
        blocked[t:b+1,l:r+1] = True

    sites = [(17.5,31),(17,43),(24,52),(30,50),(38,35),(38,54),(42,63),
             (51,58),(54,74),(62,68),(76,54),(85,60),(94,70),(92,90),(70,94),
             (74,104),(93,111),(109,109),(122,116),(133,108),(133,127),(150,133),
             (155,124),(161,132),(178,134),(172,149),(184,169),(171,174),
             (838,787),(835,807),(823,798),(811,810),(789,823),(752,875),
             (725,901),(708,888),(697,892),(686,902),(667,940),(592,982)]
    rng = np.random.default_rng(SEED)
    for i,(x,z) in enumerate(sites):
        for j in range(5):
            u,v = (x,z) if not j else rng.normal((x,z),(4.51,3.74))
            u,v = round(float(u),2),round(float(v),2)
            if min(u,v)<16 or shore(u,v)<3.25:
                continue
            family,name = "aspen",tuple(GROVE)[(3*i+j)%len(GROVE)]
            if j==4:
                family,name = "woodlot",tuple(SNAGS)[i%len(SNAGS)]
            yaw = int(rng.integers(360))
            scale = round(float(rng.uniform(.76,1.36)),3)
            # Keep a gap through each grove. A pair of windfalls can pinch
            # off a small pocket of walkable cells against the existing stores.
            patch = np.s_[int(v)-6:int(v)+7,int(u)-6:int(u)+7]
            before = walk[patch].copy()
            if reserve(walk,blocked,f"obj/blocking/{family}/{name}.glb",u,v,yaw,scale):
                area = walk[patch]
                exits = area.copy()
                exits[1:-1,1:-1] = False
                while True:
                    n = exits.sum()
                    adjacent = exits[:-2,1:-1]|exits[2:,1:-1]|exits[1:-1,:-2]|exits[1:-1,2:]
                    exits[1:-1,1:-1] |= area[1:-1,1:-1]&adjacent
                    if exits.sum()==n:
                        break
                if (area&~exits).any():
                    blocked[patch][area!=before] = False
                    area[:] = before
                    continue
                place(rows,ground,"blocking/"+family,name,u,v,yaw,scale)


if __name__ == "__main__":
    build()
