"""Silver birches on peat ridges and coppiced stems on the dry islands."""
from math import cos, sin, pi
from pathlib import Path
import tomllib
import numpy as np
from PIL import Image, ImageDraw

from mire import P, ground, distance, LAMP, DRY
from canopy import Tree, tree, FRESH
from forest import crown
from shapes import LEAF, BARK, NEEDLE, export

SEED = 21181
ATLAS = "obj/blocking/fenwood/silver.ktx2"
# Upper forks of a stool, in metres. Each bends from the same root ball.
BIRCH = {
    "double-candle": [(-.94,.4,7.8,1.44),(.96,-.2,6.1,1.24)],
    "water-bow": [(-1.32,-.4,5.87,1.66),(-2.35,1.04,4.21,1.13),(.46,-.73,4.71,1.12)],
    "white-mast": [(-.42,.46,9.5,1.69),(.75,-.1,6.6,1.47),(-1.11,-.5,5.4,1.34)],
    "storm-stool": [(-1.61,.24,3.9,1.34),(-.43,-1.4,4.6,1.01),(.91,.28,3.74,1.3)],
    "cloud-fork": [(-.62,.18,5.14,1.46),(1.,1.,6.5,1.41),(2.32,-.45,7.9,1.58)],
    "low-silver": [(-.71,.65,4.05,1.35),(.6,-.41,3.65,1.14)],
    "clear-stem": [(-.24,.61,8.52,1.36),(-1.63,-.75,6.21,1.52)],
    "catkin-bower": [(-1.03,.37,4.85,1.61),(.82,1.57,5.35,1.48),(1.27,-.69,4.26,1.36)],
}


def paint():
    atlas = Image.new("RGB",(1024,1024))
    rng = np.random.default_rng(SEED)
    v,u = np.mgrid[0:1:512j,0:1:512j]

    def grain(w,h):
        patch = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(patch.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,base in enumerate(((201,195,165),(117,144,54),(196,133,47),(180,182,66))):
        light = grain(211,194)*16+grain(8,7)*21+grain(21,17)*23
        if not i:
            light += grain(11,274)*26+grain(12,63)*17
            light -= np.clip((v-.69)*3.8+grain(31,8)*.41,0,1)*98
        else:
            light += (.5-v)*71+grain(59,62)*31
        rgb = np.uint8(np.clip(base+light[...,None],0,255))
        im = Image.fromarray(rgb)
        pen = ImageDraw.Draw(im)
        if i==0:
            for j in range(156):
                x,y = map(int,rng.uniform(0,512,2))
                w,h = int(rng.uniform(12,91)),int(rng.uniform(2,8))
                pen.polygon([(x,y),(x+w*.54,y-h),(x+w,y-1),(x+w*.21,y+h)],fill=(68,62,53))
                pen.line((x,y+h,x+w*.72,y+1),fill=(220,213,193),width=2)
        else:
            for j in range(2730):
                x,y = map(int,rng.uniform(0,512,2))
                a = rng.uniform(0,2*pi)
                dx,dz = 12*cos(a),12*sin(a)
                colour = tuple(map(int,np.clip(rgb[y,x].astype(float)+rng.uniform(-39,44),0,255)))
                pen.polygon([(x-dx,y-dz),(x-.53*dz,y+.53*dx),(x+dx,y+dz),
                             (x+.53*dz,y-.53*dx)],colour)
        atlas.paste(im,(i%2*512,i//2*512))
    atlas.save(P/"obj/blocking/fenwood/silver.png")


def stems(m,design):
    for i,(x,z,h,r) in enumerate(design):
        m.loft([(-.48,.04*x,.04*z,.35,.34),(.43,.09*x,.09*z,.21,.21),
                (.39*h,x*.48+.14,z*.31,.14,.16),(.68*h,.56*x,.76*z,.107,.09),
                (h,x,z,.049,.041)],7,BARK)
        crown(m,x,h,z,r,r*2.09,r*.92,LEAF,i*2.74)
        a = .6+i*2.4
        u,v = .83*x+r*.74*cos(a),.82*z+r*.84*sin(a)
        m.loft([(.55*h,.51*x+.06,.58*z,.085,.074),(.69*h,u*.79,v*.72,.058,.05),
                (.82*h,u,v,.031,.034)],5,BARK)
        crown(m,u,h*.82,v,r*.76,r*1.39,r*.64,LEAF,1.46*i)
    yield
    for i,(x,z,h,r) in enumerate(design):
        for j in range(11):
            a = i+2.4*j
            u,v = x+.85*r*cos(a),z+.76*r*sin(a)
            m.leaf(u,h-.06*r,v,a,.27,.051,-.58,NEEDLE)
            m.leaf(u,h-.13*r,v,a+.96,.41,.116,-.28,FRESH)
    yield


def build():
    paint()
    for i,(name,design) in enumerate(BIRCH.items()):
        lean = (.17,-.08,.09,.06,.14,-.17,.11,-.11)[i]

        def hull(m):
            m.loft([(-.35,0,0,.42,.42),(2.16,1.41*lean,0,.31,.32)],8,BARK)

        def draw(m):
            yield from tree(m,stems,design,SEED+i,lean)

        export("fenwood",name,draw,hull,ATLAS,Tree())


def vary(lines):
    from strand import WILLOWS
    from woodlot import BEECH, FIR
    rng = np.random.default_rng(SEED+1)
    counts = {}
    for i in reversed(range(len(lines))):
        if not lines[i].startswith("shape"):
            continue
        path = Path(tomllib.loads(lines[i])["shape"])
        name = path.stem
        if path.parent.name not in ("forest","woodlot") and name not in WILLOWS:
            continue
        # Plant the old outer trees on the closed crest, behind the new
        # ledges. In the open field change only the height of each tree.
        x,y,z = tomllib.loads(lines[i+1])["position"]
        if min(x,z)<18:
            u = round(float(rng.uniform(7.6,9.24)),2) if x<18 else x
            v = round(float(rng.uniform(7.6,9.24)),2) if z<18 else z
            lines[i+1] = f"position = [{u},{ground(u,v)-.47:.4f},{v}]"
        if name not in WILLOWS and name not in BEECH and name not in FIR and name not in ("forked-beech","silver-fir"):
            continue
        n = counts.get(name,0)
        counts[name] = n+1
        if i+3>=len(lines) or not lines[i+3].startswith("scale"):
            lines.insert(i+3,"scale = [1,1,1]")
        sx,sy,sz = tomllib.loads(lines[i+3])["scale"]
        f = (.81,1.29,1.06)[n%3]
        if name in WILLOWS and min(distance(x,z,LAMP),distance(x,z,DRY))<10:
            f = max(f,1)
        lines[i+3] = f"scale = [{sx},{round(sy*f,4)},{sz}]"


def dress(lines,walk):
    from zones.groves import reserve, restrictions
    from verges import place
    vary(lines)
    blocked = ~walk.copy()
    for l,t,r,b in restrictions("fen"):
        blocked[t:b+1,l:r+1] = True
    z,x = np.mgrid[.5:256,.5:256]
    for road in (LAMP,DRY):
        blocked[:256,:256] |= distance(x,z,road)<2.74
    rng = np.random.default_rng(21310)

    # Keep open windows along the three crossings, and breaks between
    # the groups of birches so the reed beds still catch the light.
    sites = [(22,55),(24,67),(38,79),(44,91),(25,112),(62,131),(66,156),
             (76,166),(95,157),(119,177),(124,188),(156,194),(177,189),
             (218,188),(217,166),(216,151),(205,135),(183,111),(165,115),
             (144,85),(127,78),(96,61),(89,46),(59,43),(53,37)]
    snags = ("bare-crook","split-snag","wind-shear","white-limb")
    for i,(u,v) in enumerate(sites):
        for j in range(4):
            a,b = rng.normal((u,v),(2.86,2.34)) if j else (u,v)
            a,b = round(float(a),2),round(float(b),2)
            if min(a,b)<20 or ground(a,b)<3.64:
                continue
            family,name = "fenwood",tuple(BIRCH)[(i+3*j)%len(BIRCH)]
            if j==3:
                family,name = "woodlot",snags[i%4]
            yaw = int(rng.integers(360))
            size = round(float(rng.uniform(.77,1.42)),3)
            path = f"obj/blocking/{family}/{name}.glb"
            if reserve(walk,blocked,path,a,b,yaw,size):
                place(lines,ground,"blocking/"+family,name,a,b,yaw,size)


if __name__=="__main__":
    build()
