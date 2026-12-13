"""Short, spreading pines and dead standards on the dry mine terraces."""
from math import cos, sin, pi
from pathlib import Path
import tomllib
import numpy as np
from PIL import Image, ImageDraw

from sluices import P, ground, ROUTES, distance, pan_edge
from canopy import Tree, tree, FRESH
from forest import crown
from shapes import LEAF, BARK, NEEDLE, export

SEED = 2876
ATLAS = "obj/blocking/pinon/sage.ktx2"

# Fork, bend, then the lateral extent and elevation of each live bough.
STANDS = {
    "table-pine": (3.8,.53,[(-1.56,.06,5.1,1.89),(.37,-1.1,5.84,2.1),(2.13,.31,5.44,1.61),(.85,1.5,4.94,1.42)]),
    "hook-pine": (2.31,-.73,[(-2.61,-.51,3.2,1.38),(-1.27,.44,4.11,1.62),(.82,.01,3.12,1.1)]),
    "sail-pine": (4.48,.97,[(1.43,-.56,7.33,1.62),(3.14,.14,6.92,1.6),(2.,1.4,5.81,1.51),(-.49,-.53,5.35,1.54)]),
    "ash-fan": (2.86,.81,[(2.58,.56,4.29,1.7),(.69,-1.37,5.26,2.),(-1.36,.31,3.46,1.56)]),
    "pitch-tower": (4.25,-.5,[(-1.26,0,7.63,1.72),(.64,.41,6.21,1.41),(-1.73,-.41,5.47,1.49)]),
    "split-fan": (3.1,-.32,[(-1.54,.72,5.57,1.58),(1.29,-.2,4.47,1.77),(-1.49,-.67,4.1,1.44)]),
    "tuft-pine": (1.82,.38,[(-.97,.41,2.48,1.16),(.14,-.86,3.31,1.63),(1.46,.74,2.83,1.35)]),
    "raking-limb": (2.44,.23,[(-.55,.21,4.82,1.24),(1.76,.66,4.64,1.92),(3.24,-.32,3.3,1.49)]),
}


def paint():
    rng = np.random.default_rng(SEED)
    atlas = Image.new("RGB",(1024,1024))
    v,u = np.mgrid[0:1:512j,0:1:512j]

    def noise(w,h):
        data = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(data.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,base in enumerate(((108,72,46),(64,94,65),(165,103,52),(113,134,72))):
        light = noise(332,374)*15+noise(8,9)*23+noise(29,21)*17+(.47-v)*59
        if not i:
            bark = u+.04*noise(11,8)+.012*np.sin(v*17)
            light += noise(61,8)*33+noise(186,12)*18-56*np.maximum(0,np.sin(bark*106))**8
        else:
            light += noise(61,73)*22
        patch = Image.fromarray(np.uint8(np.clip(base+light[...,None],0,255)))
        if i:
            pen = ImageDraw.Draw(patch)
            for j in range(3821):
                x,y = map(int,rng.uniform(0,512,2))
                a = rng.uniform(-pi,pi)
                for k in range(4):
                    f = a+.41*k
                    shade = light[y,x]+rng.uniform(-32,39)
                    colour = tuple(int(np.clip(c+shade,0,255)) for c in base)
                    pen.line((x,y,x+(7+k)*cos(f),y+(7+k)*sin(f)),fill=colour,width=2)
        atlas.paste(patch,(i%2*512,i//2*512))
    atlas.save(P/"obj/blocking/pinon/sage.png")


def boughs(m,design):
    fork,bend,arms = design
    m.loft([(-.52,0,0,.53,.44),(.34,0,0,.34,.31),(.45*fork,-.18,.09,.28,.22),
            (.78*fork,.72*bend,-.06,.23,.21),(fork,bend,0,.21,.168)],9,BARK)
    for k,(x,z,y,r) in enumerate(arms):
        m.loft([(.78*fork,.72*bend,-.06,.16,.15),(fork,bend,0,.146,.12),
                (fork+.36*(y-fork),.78*x+.22*bend,.61*z,.091,.078),(y,x,z,.042,.04)],6,BARK)
        crown(m,x,y,z,r,.81*r,.83*r,LEAF,k*1.52)
    yield
    for k,(x,z,y,r) in enumerate(arms):
        for j in range(10):
            a = .53*k+2.4*j
            u,v = x+.86*r*cos(a),z+.73*r*sin(a)
            for d in (-.51,.11,.79):
                m.leaf(u,y+.22*sin(j),v,a+d,.43,.111,.29+.23*cos(a),FRESH)
            if j%3==0:
                m.leaf(u,y,v,a,.22,.091,-.36,NEEDLE)
    yield


def build():
    paint()
    for i,(name,design) in enumerate(STANDS.items()):
        lean = (.12,-.21,.24,.03,-.16,-.13,.17,.21)[i]
        def trunk(m):
            m.loft([(-.42,0,0,.43,.43),(design[0],design[1]+lean*(design[0]-.52),0,.22,.22)],8,BARK)
        def draw(m):
            yield from tree(m,boughs,design,SEED+i,lean)
        export("pinon",name,draw,trunk,ATLAS,Tree())


def vary(lines):
    from woodlot import FIR,BEECH
    rng = np.random.default_rng(SEED+2)
    counts = {}
    for i in reversed(range(len(lines))):
        if not lines[i].startswith("shape"):
            continue
        ref = Path(tomllib.loads(lines[i])["shape"])
        if ref.parent.name not in ("forest","woodlot"):
            continue
        x,_,z = tomllib.loads(lines[i+1])["position"]
        if min(x,z)<18:
            u = round(float(rng.uniform(7.25,9.12)),2) if x<18 else x
            v = round(float(rng.uniform(7.25,9.12)),2) if z<18 else z
            lines[i+1] = f"position = [{u},{ground(u,v)-.41:.4f},{v}]"
        name = ref.stem
        if name not in FIR and name not in BEECH and name not in ("silver-fir","forked-beech"):
            continue
        n = counts.get(name,0)
        counts[name] = n+1
        if i+3>=len(lines) or not lines[i+3].startswith("scale"):
            lines.insert(i+3,"scale = [1,1,1]")
        a,b,c = tomllib.loads(lines[i+3])["scale"]
        height = round(b*(.78,1.24,.96)[n%3],4)
        lines[i+3] = f"scale = [{a},{height},{c}]"


def dress(lines,walk):
    from verges import place
    from zones.groves import reserve,restrictions
    vary(lines)
    blocked = ~walk.copy()
    for l,t,r,b in restrictions("copper"):
        blocked[t:b+1,l:r+1] = True
    z,x = np.mgrid[.5:256,.5:256]
    for path in ROUTES:
        blocked[:256,:256] |= distance(x,z,path)<5
    rng = np.random.default_rng(7718)
    # The drain through the centre of the works stays open. Survivors
    # stand in the lee of the kilns or further up the bank.
    groups = [(26,45),(38,56),(48,38),(62,39),(73,48),(95,53),(110,63),
              (120,74),(136,81),(153,92),(174,105),(180,122),(197,143),
              (201,158),(219,175),(212,199),(176,172),(157,166),(138,158),
              (108,139),(82,113),(60,93),(46,79),(35,122),(67,152)]
    dead = ("split-snag","bare-crook","white-limb","wind-shear")
    for i,(u,v) in enumerate(groups):
        for j in range(4):
            a,b = rng.normal((u,v),(3.1,2.71)) if j else (u,v)
            if j==3:
                a,b = u+1.2*(a-u),v+1.2*(b-v)
            a,b = round(float(a),2),round(float(b),2)
            if min(a,b)<20 or pan_edge(a,b)<5.74:
                continue
            family,name = "pinon",tuple(STANDS)[(i+5*j)%len(STANDS)]
            if j==3:
                family,name = "woodlot",dead[i%4]
            size = round(float(rng.uniform(.84,1.39)),3)
            yaw = int(rng.integers(360))
            path = f"obj/blocking/{family}/{name}.glb"
            if reserve(walk,blocked,path,a,b,yaw,size):
                place(lines,ground,"blocking/"+family,name,a,b,yaw,size)


if __name__=="__main__":
    build()
