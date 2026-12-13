"""Beech and fir foliage, stripped snags and layered root fans."""
from math import sin,cos,pi
import tomllib

import numpy as np
from PIL import Image, ImageDraw

from shapes import PACKAGE, BARK, LEAF, NEEDLE
from meadow_plants import Plants

ATLAS = "obj/blocking/woodlot/branches.ktx2"
SEED = 22713
FRESH = 9
SLOTS = {BARK:0,LEAF:1,NEEDLE:2,FRESH:3}


class Tree(Plants):
    def loft(self,rows,sides,mat):
        first = len(self.positions)
        super().loft(rows,sides,mat)
        if mat==LEAF:
            # Sample every other vertex along three rings, staggered so the
            # little side branches pick out the actual uneven crown edge.
            if not hasattr(self,"shoots"):
                self.shoots = []
            for j in (1,2,3):
                _,a,b,_,_ = rows[j]
                for k in range(j%2,sides,2):
                    self.shoots.append((first+j*(sides+1)+k,a,b,j))
        elif mat==NEEDLE and len(rows)==4:
            # Drooping outer branches interrupt the straight fir skirts.
            for k in range(sides+1):
                v = first+sides+1+k
                x,y,z = self.positions[v]
                d = .5+.5*cos(2*pi*(k%2)+y*1.8)+.24*sin(k*6*pi/sides)
                self.positions[v] = (x,y-.23*d,z)
        # Use the crown's horizontal projection on both fans. Copy the rim
        # vertices so the cap and the sides can have independent UVs.
        if mat not in (LEAF,NEEDLE):
            return
        end = len(self.indices)
        for offset in (0,1):
            y,x,z,w,d = rows[-1 if offset else 0]
            cap = end-(2-offset)*3*sides
            copies = {}
            for k in range(cap,cap+3*sides):
                index = self.indices[k]
                if index not in copies:
                    a,b,c = self.positions[index]
                    uv = self.map_uv(mat,.5+.24*(a-x)/w,.5+.24*(c-z)/d)
                    copies[index] = self.vertex((a,b,c),(0,2*offset-1,0),uv)
                self.indices[k] = copies[index]

    @staticmethod
    def map_uv(mat,u,v):
        slot = SLOTS[mat]
        return ((slot%2+.02+.96*u)/2,(slot//2+.02+.96*v)/2)


def pigments():
    """Sapwood, scaly bark, leafy sprays and paired fir needles."""
    rng = np.random.default_rng(SEED)
    atlas = Image.new("RGB",(1024,1024))
    v,u = np.mgrid[0:1:512j,0:1:512j]

    def grain(w,h):
        a = rng.integers(0,256,(h,w),dtype=np.uint8)
        return np.asarray(Image.fromarray(a).resize((512,512),Image.Resampling.BICUBIC))/127.5-1
    for i,base in enumerate(((104,81,63),(60,87,36),(46,74,53),(100,123,47))):
        fine = grain(135,201)*10+grain(240,240)*6
        if i==0:
            warp = u+.013*grain(11,6)+.006*grain(33,21)
            tone = fine+grain(59,12)*22+grain(11,7)*21-37*v**3
            for q in rng.uniform(0,1,38):
                a = (warp-q)*193
                tone += (16*np.exp(-(a-1)**2)-34*np.exp(-a*a))*(.44+.45*np.cos(17*v+29*q))
            rgb = base+tone[...,None]
            rgb += np.clip((v+grain(13,13)*.18-.76)*5,0,1)[...,None]*[-8,15,-17]
        else:
            tone = fine+grain(23,19)*28+grain(9,8)*36+61*(.47-v)
            rgb = base+tone[...,None]
        image = Image.fromarray(np.uint8(np.clip(rgb,0,255)))
        if i:
            brush = ImageDraw.Draw(image)
            for _ in range(1320):
                x,y = rng.uniform(0,512,2)
                angle = rng.uniform(-pi,pi)
                value = int(rng.uniform(-24,34)+.09*(248-y)+.68*tone[int(y),int(x)])
                for k in range(3):
                    a = angle+k*2.4
                    length = rng.uniform(10,22)
                    dx,dz = cos(a)*length,sin(a)*length
                    width = .12 if i==2 else .37
                    lit = value+int(rng.uniform(-16,19))
                    colour = tuple(max(0,b+lit) for b in base)
                    brush.polygon([(x,y),(x+.57*dx-width*dz,y+.57*dz+width*dx),
                                   (x+dx,y+dz),(x+.43*dx+width*dz,y+.43*dz-width*dx)],fill=colour)
                    brush.line((x,y,x+dx,y+dz),fill=tuple(b+22 for b in colour))
        atlas.paste(image,(512*(i%2),512*(i//2)))
    atlas.save(PACKAGE/"obj/blocking/woodlot/branches.png")


SNAGS = {
    "hollow-stub": (1.18,-.26,.41,[(.59,.43,.17,.28)]),
    "bare-crook": (4.6,.86,.29,[(1.8,-.82,.16,1.22),(2.5,.71,.12,.81),(3.2,-.33,.49,.39)]),
    "split-snag": (3.11,-.57,.38,[(1.4,-.83,-.16,.75),(1.7,.74,.11,1.95)]),
    "white-limb": (5.95,-.81,.25,[(2.5,.92,.25,1.1),(3.3,-.99,.23,1.23),(4.1,.21,-.84,.74)]),
    "wind-shear": (2.07,1.01,.35,[(.81,-.51,.43,.39),(1.37,.47,-.47,.51)]),
}


def dead(m,design):
    h,lean,r,arms = design
    m.loft([(-.4,0,0,1.43*r,1.21*r),(.33,0,0,r,r),
            (.64*h,lean*.64,0,r*.85,r*.8),(h,lean,0,r*.52,r*.46)],8,BARK)
    for y,x,z,rise in arms:
        b = y*lean/h
        m.loft([(y,b,0,r*.61,r*.55),(y+.42*rise,b+.72*x,.66*z,.41*r,.42*r),
                (y+rise,b+x,z,.073,.06)],6,BARK)
    yield
    for a in np.arange(5)*2*pi/5:
        x,z = lean+r*.31*cos(a),r*.29*sin(a)
        m.loft([(h-.18,x,z,.079,.074),(h+.16+.14*sin(a),x+.06,z,.012,.009)],5,BARK)
    yield


def skirts(m,seed):
    """Undercut buttresses with thin curved roots, leafy rosettes and runners."""
    rng = np.random.default_rng(seed)
    for j in range(6):
        a = j*2.4+rng.uniform(-.3,.3)
        radius = rng.uniform(.81,1.48)
        x,z = cos(a),sin(a)
        m.loft([(-.31,x*radius,z*radius,.113,.121),
                (.09,x*radius*.72,z*radius*.72,.166,.145),
                (.3,.47*x,.47*z,.21,.166),
                (rng.uniform(.61,1.23),.19*x,.19*z,.11,.12)],6,BARK)
    for j in range(6):
        a = j*2.4
        r = rng.uniform(.58,1.48)
        x,z = r*cos(a),r*sin(a)
        for k in range(9):
            m.leaf(x,-.066,z,k*2.4+a,rng.uniform(.17,.53),rng.uniform(.027,.084),
                   rng.uniform(.21,.68),FRESH if k%3 else LEAF)
        for k in range(2):
            angle = a+k*1.51
            x1,z1 = .56*cos(angle),.56*sin(angle)
            m.leaf(x,-.04,z,angle,.56,.016,.44,LEAF)
            for i in range(2,6):
                f = i*.16
                for side in (1,-1):
                    m.leaf(x+x1*f,.403*f,z+z1*f,angle+side*1.12,.21-.019*i,.041,.081,FRESH)


def sprays(m,seed):
    """Groups of new leaves over the last season's darker canopy."""
    rng = np.random.default_rng(seed+371)
    for vertex,a,b,j in getattr(m,"shoots",()):
        x,y,z = m.positions[vertex]
        axis = np.arctan2(z-b,x-a)
        for k in (-1,0,1):
            rise = (j-2)*.213+rng.uniform(-.16,.16)
            angle = axis+k*.68+rng.uniform(-.24,.24)
            colour = FRESH if rng.random()<(.17*j) else LEAF
            m.leaf(.955*x+.045*a,y,.955*z+.045*b,angle,
                   rng.uniform(.29,.51),rng.uniform(.084,.156),rise,colour)


def tree(m,paint,design,seed,lean):
    for _ in paint(m,design):
        yield
    sprays(m,seed)
    skirts(m,seed)
    # Lean starts above the root fan. It is strongest above head height.
    for i,(x,y,z) in enumerate(m.positions):
        m.positions[i] = (x+lean*max(0,y-.52),y,z)
    yield


def dress(rows):
    from landscape import ground
    from verges import place
    from woodlot import BEECH, FIR
    for name,x,z,angle,scale in [
        ("hollow-stub",27.7,61.8,34,1.1),("bare-crook",36.1,71,44,1.41),
        ("white-limb",42.6,76.4,147,1.14),("split-snag",48,79.8,44,1.12),
        ("wind-shear",47.7,68.7,135,1.05),("bare-crook",85.7,86.8,80,1.06),
        ("hollow-stub",83.3,76,31,.84),("white-limb",100.7,29.4,71,1.29),
        ("split-snag",75.8,35.3,25,1.18),("wind-shear",64.4,35.4,192,1.04),
        ("hollow-stub",41,30,45,.91),("bare-crook",45,50.7,129,.94),
        ("split-snag",23.1,48.4,147,1.19),("hollow-stub",19.6,27.7,10,.76),
    ]:
        place(rows,ground,"blocking/woodlot",name,x,z,angle,scale)

    # Give each species short, mature and tall specimens without widening
    # existing trunk footprints on the path.
    counts = {}
    for i in reversed(range(len(rows))):
        line = rows[i]
        if not line.startswith("shape") or "/woodlot/" not in line:
            continue
        name = tomllib.loads(line)["shape"].split("/")[-1][:-4]
        if name in BEECH or name in FIR:
            n = counts.get(name,0)
            counts[name] = n+1
            if i+3>=len(rows) or not rows[i+3].startswith("scale"):
                rows.insert(i+3,"scale = [1,1,1]")
            sx,sy,sz = tomllib.loads(rows[i+3])["scale"]
            height = round(sy*(.76,1.27,1.02)[n%3],3)
            if name=="split-hedge":
                # Arch the low spreading branches above the trail shoulder.
                x,_,z = tomllib.loads(rows[i+1])["position"]
                if 36<x<42 and 64<z<70:
                    height = 1.63
            rows[i+3] = f"scale = [{sx},{height},{sz}]"
