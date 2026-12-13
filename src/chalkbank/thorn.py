"""Windswept thorn hedges, flowering standards and old pasture trees."""
from math import pi, cos, sin
from pathlib import Path
import tomllib

import numpy as np
from PIL import Image, ImageDraw

from basin import P, ground
from canopy import Tree, tree, FRESH
from forest import crown
from shapes import LEAF, BARK, NEEDLE, export

ATLAS = "obj/blocking/downwood/bloom.ktx2"
SEED = 90711
# Fork height, exposed side of the trunk, then x,z,level,width,depth of the sprays.
THORNS = {
    "sea-comb": (2.35,.33, [(-.52,.1,3.25,1.29,1.38),(1.26,-.8,3.77,1.73,1.43),
                             (2.92,.33,3.36,1.49,1.37),(.9,1.02,3.08,1.32,1.56)]),
    "arch-thorn": (3.1,.26, [(-1.45,-.1,4.48,1.47,1.96),(.1,1.1,4.99,1.38,2.12),
                              (1.46,-.13,5.12,1.71,1.69),(2.47,.32,3.85,1.12,1.37)]),
    "lemon-spire": (3.79,-.18, [(-.93,.22,5.12,1.41,2.71),(.17,-.54,7.02,1.34,2.55),
                                (.94,.86,4.58,1.23,2.18)]),
    "bent-spur": (2.12,.51, [(.04,-.86,2.85,1.22,1.21),(1.73,.96,3.21,1.34,1.91),
                             (2.48,-.67,4.11,1.51,1.39),(3.61,.11,3.97,1.03,1.21)]),
    "broom-bower": (2.92,-.07, [(-1.9,-.23,3.14,1.26,1.97),(-.56,.57,4.27,1.74,2.08),
                               (.74,-1.1,4.45,1.69,2.4),(1.58,.89,3.1,1.51,2.6)]),
    "old-drover": (4.86,.4, [(-1.63,-.4,5.81,2.12,2.38),(.37,1.2,6.61,1.86,1.62),
                             (2.61,.36,6.75,1.91,1.96),(1.57,-1.39,5.43,1.44,2.36)]),
}


def pigments():
    rng = np.random.default_rng(SEED)
    v,u = np.mgrid[0:1:512j,0:1:512j]
    atlas = Image.new("RGB",(1024,1024))

    def fleck(w,h):
        image = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(image.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,base in enumerate(((92,76,60),(84,100,34),(224,196,121),(161,155,58))):
        tone = fleck(164,146)*10+fleck(14,19)*27+fleck(7,6)*23+54*(.49-v)
        if not i:
            r = u+.02*np.sin(15*v)+.019*fleck(12,19)
            tone += fleck(121,17)*26+fleck(36,12)*26-18*np.sin(214*r)*np.cos(47*r-7*v)
        im = Image.fromarray(np.uint8(np.clip(base+tone[...,None],0,255)))
        if i:
            pen = ImageDraw.Draw(im)
            for _ in range(1170):
                x,y = rng.uniform(0,512,2)
                a = rng.uniform(0,2*pi)
                f = tone[int(y),int(x)]+rng.uniform(-19,25)
                for j in range(3):
                    b = a+2.4*j
                    colour = tuple(int(np.clip(c+f+j*11-13,0,255)) for c in base)
                    pen.polygon([(x,y),(x+8*cos(b-.63),y+8*sin(b-.63)),
                                 (x+18*cos(b),y+18*sin(b)),(x+8*cos(b+.63),y+8*sin(b+.63))],colour)
                if i!=1 or rng.random()<.13:
                    for j in range(5):
                        b = a+j*2*pi/5
                        dx,dy = 5*cos(b),5*sin(b)
                        pen.ellipse((x+dx-3,y+dy-3,x+dx+3,y+dy+3),fill=(239,222,162))
                    pen.ellipse((x-2,y-2,x+2,y+2),fill=(172,96,45))
        atlas.paste(im,(i%2*512,i//2*512))
    atlas.save(P/"obj/blocking/downwood/bloom.png")


def branches(m,design):
    h,lean,heads = design
    m.loft([(-.63,0,0,.52,.49),(.34,0,0,.35,.33),(.43*h,-.19,.12,.31,.27),
            (.78*h,lean-.28,.06,.26,.21),(h,lean,0,.23,.21)],9,BARK)
    for i,(x,z,y,w,d) in enumerate(heads):
        m.loft([(.78*h,lean-.28,.06,.164,.14),(h,lean,0,.15,.13),
                (h+.35*(y-h),x*.61+.39*lean,z*.43,.083,.09),(y,x,z,.04,.035)],6,BARK)
        crown(m,x,y,z,w,d,w*.78,LEAF,i*1.8)
    yield
    for i,(x,z,y,w,d) in enumerate(heads):
        for k in range(9):
            a = i*.75+k*2.39
            r = w*(.73+.24*sin(2*a))
            px,pz = x+r*cos(a),z+.71*r*sin(a)
            for j in range(3):
                m.leaf(px,y+.19*d+.076*j,pz,a+j*.7,.39,.128,.21+.14*cos(a),NEEDLE if j else FRESH)
    yield


def build():
    pigments()
    for i,(name,design) in enumerate(THORNS.items()):
        lean = (.27,.15,-.09,.32,-.11,.18)[i]
        def hull(m):
            h = design[0]
            m.loft([(-.24,0,0,.37,.37),(h,lean*(h-.52)+design[1],0,.23,.23)],8,BARK)
        def draw(m):
            yield from tree(m,branches,design,SEED+i,lean)
        export("downwood",name,draw,hull,ATLAS,Tree())


def stands():
    # The wind bends the outer limbs inland. Open glades keep the view up
    # both climbs and across the scale table from the landing.
    sites = [
        ("sea-comb",46.2,34.5,127,1.27),("arch-thorn",43.8,40.7,38,.99),
        ("bent-spur",55.7,34.5,214,.96),("lemon-spire",60.6,43.5,37,1.19),
        ("old-drover",52.6,51.6,46,1.13),("broom-bower",70.3,47.1,251,1.04),
        ("arch-thorn",74.5,50.8,191,1.16),("sea-comb",93.6,70.3,95,1.23),
        ("broom-bower",101.1,68.4,145,1.36),("lemon-spire",103.1,71.3,57,.93),
        ("old-drover",78.1,87.5,139,.88),("arch-thorn",80.2,96.4,216,1.21),
        ("bent-spur",77.3,105.4,98,.83),("lemon-spire",90.3,101.9,21,1.14),
        ("sea-comb",73.5,115.3,168,.98),("old-drover",97.7,132.5,111,1.15),
        ("arch-thorn",103.5,135.1,42,.91),("bent-spur",116,132.4,21,1.17),
        ("broom-bower",127.1,157.7,44,1.07),("lemon-spire",137.3,169.2,171,1.17),
        ("old-drover",151.6,171.6,23,1.28),("bent-spur",133.8,174.8,103,.92),
        ("sea-comb",153.3,103.4,72,1.06),("arch-thorn",154.8,108.6,208,1.18),
        ("lemon-spire",173.7,112.9,33,1.14),("bent-spur",174.4,107.8,119,1.17),
        ("old-drover",178.5,103.5,63,1.22),("arch-thorn",161.4,180.1,34,1.21),
        ("sea-comb",168.8,193.8,248,1.03),("bent-spur",179.2,174.7,25,1.34),
        ("old-drover",183.8,178.4,8,.96),("lemon-spire",191.3,181.7,67,1.23),
        ("broom-bower",182.7,187.6,18,1.07),("arch-thorn",205.5,198.8,55,.89),
    ]
    yield from sites
    for j,(x,z) in enumerate(((63,38),(74,93),(107,87),(96,119),(124,171),
                              (163,99),(167,196),(194,171))):
        yield ("split-snag","hollow-stub","wind-shear","white-limb")[j%4],x,z,60*j,1.14


def vary(lines):
    """Vary heights on the old trunk footprints. Remove trees from the
    exposed scarp by moving their root ball onto the closed crest."""
    from woodlot import BEECH,FIR
    rng = np.random.default_rng(5177)
    counts = {}
    for i in reversed(range(len(lines))):
        line = lines[i]
        if not line.startswith("shape") or ("/woodlot/" not in line and "/forest/" not in line):
            continue
        name = Path(tomllib.loads(line)["shape"]).stem
        x,y,z = tomllib.loads(lines[i+1])["position"]
        if min(x,z)<24:
            u = round(float(rng.uniform(6.6,10.05)),2) if x<24 else x
            v = round(float(rng.uniform(6.6,10.05)),2) if z<24 else z
            lines[i+1] = f"position = [{u},{ground(u,v)-.52:.4f},{v}]"
        if name not in BEECH and name not in FIR and name not in ("forked-beech","silver-fir"):
            continue
        count = counts.get(name,0)
        counts[name] = count+1
        if i+3>=len(lines) or not lines[i+3].startswith("scale"):
            lines.insert(i+3,"scale = [1,1,1]")
        sx,sy,sz = tomllib.loads(lines[i+3])["scale"]
        height = round(sy*(.81,1.23,.93)[count%3],4)
        lines[i+3] = f"scale = [{sx},{height},{sz}]"


if __name__=="__main__":
    build()
