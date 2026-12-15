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
        if mat==LEAF and getattr(self, "tree_seed", None) is not None:
            # Preserve open forks below, broaden the shoulder and flatten
            # the small cap by a different amount on each limb.
            rows = list(rows)
            y,x,z,w,d = rows[2]
            sway = sin(self.tree_seed + x*3 + z)
            drop = .17 + .08*sway
            for i,scale in enumerate((.88,.86,.94,1.07,1.80)):
                h,a,b,u,v = rows[i]
                if i>2:
                    h -= drop*(h-y)
                    a += .09*(i-2)*w*sway
                rows[i] = (h,a,b,u*scale,v*scale)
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


def leaf_fans(image, slot):
    """Paint overlapping sprays at the size seen on the sides of a crown."""
    rng = np.random.default_rng(SEED+slot)
    brush = ImageDraw.Draw(image)
    # Dark and light sides on each leaf. Fir needles group into fans
    # against blue-green shadow. Beech tips catch warmer light.
    lo, mid, hi = np.array({
        1: ((18,42,36),(66,96,45),(172,181,74)),
        2: ((13,36,37),(49,80,62),(114,153,107)),
        3: ((38,59,32),(105,129,50),(200,202,82))
    }[slot],float)

    def tint(t):
        c = mid + (mid-lo)*min(t,0.) + (hi-mid)*max(t,0.)
        return tuple(np.uint8(np.clip(c,0,255)))

    # Start at the foot of the tile. Each new tier covers part of
    # the one below. Wrap the horizontal seam of the crown.
    for row in range(13,-2,-1):
        for col in range(12):
            x=(col+.49*(row%2)+rng.uniform(-.24,.24))*512/12
            y=42*row+rng.uniform(-15,15)
            theta=.5*pi+rng.uniform(-.67,.67)
            base=.69-y/379+rng.uniform(-.37,.29)
            scale=rng.uniform(.73,1.26)
            for k in range(-5,6):
                a=theta+k*.277+rng.uniform(-.08,.08)
                span=scale*rng.uniform(33,63)
                dx,dy=cos(a)*span,sin(a)*span
                w=span*(.082 if slot==2 else .214)
                u,v=-sin(a)*w,cos(a)*w
                light=base+rng.uniform(-.26,.14)
                for offset in (-512,0,512):
                    ox=x+offset
                    if ox < -100 or ox > 612:
                        continue
                    start=(ox,y)
                    shoulder=(ox+.42*dx+.85*u,y+.42*dy+.85*v)
                    edge=(ox+.68*dx+.92*u,y+.68*dy+.92*v)
                    tip=(ox+dx,y+dy)
                    opposite=(ox+.57*dx-u,y+.57*dy-v)
                    brush.polygon([start,shoulder,edge,tip,opposite],fill=tint(light-.27))
                    brush.polygon([start,(ox+.6*dx+u,y+.6*dy+v),tip],fill=tint(light+.04))
                    brush.line([opposite,tip],fill=tint(light+.17),width=2)
                    if slot!=2:
                        brush.line([start,tip],fill=tint(light+.31),width=1)
                        brush.line([edge,tip],fill=tint(light+.45),width=2)
    return image


def bark_scales(rgb):
    """Split bark, old branch scars and pale lichens around the root flare."""
    rng = np.random.default_rng(SEED+754)
    v,u = np.mgrid[0:1:512j,0:1:512j]

    def grain(w,h):
        a = rng.integers(0,256,(h,w),dtype=np.uint8)
        image = Image.fromarray(a).resize((512,512),Image.Resampling.BICUBIC)
        return np.asarray(image)/127.5-1

    # Fractures bow out around the old branch sockets. The finer
    # splits stop when they reach another piece of raised bark.
    chips = grain(68,121)*.003+grain(192,210)*.0013
    s = u+.013*grain(10,6)+.008*grain(30,18)+chips
    t = v+.014*grain(9,10)+.006*grain(47,23)+chips
    tone = grain(38,23)*13+grain(58,34)*8
    for x,y,r in [(.26,.42,.062),(.61,.72,.043),(.86,.18,.039)]:
        d = np.hypot(s-x,1.62*(t-y))/r
        s -= (s-x)*.56*np.exp(-.57*d*d)
        tone += -48*np.exp(-d*d*3)+22*np.exp(-((d-.61)*8)**2)
        tone += -39*np.exp(-((d-.85)*6)**2)+18*np.exp(-((d-1.08)*8)**2)
    for i in range(17):
        centre = (i+.5+rng.uniform(-.28,.28))/17
        a = (s-centre)*rng.uniform(78,128)
        mask = np.clip(.71+.61*np.sin(t*rng.uniform(21,49)+i),0,1)
        tone += mask*(32*np.exp(-((a-1.05)**2))-52*np.exp(-(a*a)))
        for level in rng.uniform(.06,.99,6):
            b = (t-level)*185+a*rng.uniform(-1.,1.)
            tone += np.clip(1-a*.23,0,1)*(a>0)*(25*np.exp(-(b+.94)**2)-37*np.exp(-b*b))
    colour = rgb+tone[...,None]+[-6,-2,1]
    rough = grain(13,22)+.64*grain(54,77)+.34*grain(140,160)
    moss = np.clip((v+.21*rough-.65)*3.4,0,1)
    colour += moss[...,None]*.52*(np.array([60,63,36])+tone[...,None]*.43-colour)
    dust = .51*grain(12,17)+.29*rough+.10*grain(210,230)
    fleck = np.clip((dust-.42)*3.7,0,.82)
    colour += fleck[...,None]*(np.array([149,155,113])-colour)
    # Mirror the seam inside both UV guards. The edge samples are at
    # 9.74 and 501.26 texels. Match the 32 outer columns so the join
    # stays closed through four successive 2:1 box reductions.
    for k in range(44):
        weight = min(1,(44-k)/12)
        delta = (colour[:,-1-k]-colour[:,k])*(.5*weight)
        colour[:,k] += delta
        colour[:,-1-k] -= delta
    return colour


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
        if not i:
            rgb = bark_scales(rgb)
        image = Image.fromarray(np.uint8(np.clip(rgb,0,255)))
        if i:
            foliage=leaf_fans(image.copy(),i)
            image=Image.blend(image,foliage,.78)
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


def crown_sprays(m,seed):
    """Alternate fine shoots with rounded clusters at the crown rim."""
    rng = np.random.default_rng(seed+371)
    for vertex,a,b,j in getattr(m,"shoots",()):
        x,y,z = m.positions[vertex]
        axis = np.arctan2(z-b,x-a)
        if rng.random()<.24:
            for k in (-1,0,1):
                rise = (j-2)*.22+rng.uniform(-.17,.17)
                angle = axis+k*.70+rng.uniform(-.24,.24)
                m.leaf(.955*x+.045*a,y,.955*z+.045*b,angle,
                       rng.uniform(.18,.34),rng.uniform(.047,.095),rise*.56,FRESH)
            continue
        axis += rng.uniform(-.48,.48)
        size = rng.uniform(.82,1.18)
        length = rng.uniform(.41,.69)*size
        span = rng.uniform(.36,.66)*size
        u,v = cos(axis),sin(axis)
        # Hang the outer fingers of the lower branches. The upper ones
        # carry more fresh leaves and tilt up towards the light.
        rise = (j-2)*.26+rng.uniform(-.25,.22)
        h = size*rng.uniform(.22,.37)
        mat = FRESH if rng.random()<(.04,.16,.48)[j-1] else LEAF
        # Turn the tip away from the centreline. A wider base
        # tucks into the crown even when the spray tilts outwards.
        twist = .24*sin(3*x+2*z)
        ring = []
        for k in range(6):
            angle = k*pi/3+twist
            reach = length*(.09+.83*cos(angle))
            lateral = span*sin(angle)*rng.uniform(.84,1.13)*(1-.27*cos(angle))
            ring.append((x+u*reach-v*lateral,y+reach*rise,z+v*reach+u*lateral))
        for side in (-1,1):
            d = (.23 if side<0 else .02)*length
            pole = (x+u*d,y+rise*d+side*h,z+v*d)
            t = .47 if side>0 else .61
            uv = [(.5+.26*sin(n*pi/3+twist), t-.27*cos(n*pi/3+twist)) for n in range(6)]
            for k in range(6):
                a0,a1 = (k,(k+1)%6) if side<0 else ((k+1)%6,k)
                m.simple_face((pole,ring[a0],ring[a1]),mat,
                              ((.50,t-.07*side),uv[a0],uv[a1]))


def tree(m,paint,design,seed,lean,*,rounded=False):
    """Keep the broader shoulders and rounded sprays specific to woodlot trees."""
    if rounded:
        m.tree_seed = seed
    for _ in paint(m,design):
        yield
    if rounded:
        crown_sprays(m,seed)
    else:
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
