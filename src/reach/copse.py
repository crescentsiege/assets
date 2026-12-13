"""Mossy fieldstone, bramble skirts, fallen timber and dry stores for Bellwater."""
from math import pi, sin, cos, atan2

import numpy as np
from PIL import Image, ImageDraw

from shapes import Surface, PACKAGE, export, WOOD, BARK, STONE
from banks import small_shape
from roadwork import cargo

DEST = PACKAGE/"obj/blocking/copse"
TEXTURE = "obj/blocking/copse/lichen.ktx2"
ROCK, RIND, HEART, FOLIAGE = range(4)


class Grove(Surface):
    @staticmethod
    def map_uv(mat,u,v):
        return ((mat%2+.015+.97*u)/2,(mat//2+.015+.97*v)/2)


def paint():
    """Layered slate, scored bark, growth rings and light-catching leaf pairs."""
    rng = np.random.default_rng(8419)
    y,x = np.mgrid[0:1:512j,0:1:512j]
    atlas = Image.new("RGB",(1024,1024))

    def grain(columns,rows):
        pigment = Image.fromarray(rng.uniform(0,255,(rows,columns)).astype('uint8'))
        return np.asarray(pigment.resize((512,512),Image.Resampling.BICUBIC))/128-1

    def put(col,row,a):
        atlas.paste(Image.fromarray(np.uint8(np.clip(a,0,255))),(512*col,512*row))

    grainy = grain(106,80)*9+grain(240,192)*6+grain(25,21)*12
    slab = y+.031*np.sin(9*x+y*2)+.028*grain(7,9)+.004*grain(39,9)
    value = grainy+grain(13,7)*18+grain(7,4)*12
    for line in (.13,.26,.33,.56,.61,.85,.91):
        value -= 31*np.exp(-((slab-line)/.009)**2)
        value += 16*np.exp(-((slab-line-.013)/.009)**2)
    rock = np.array([129,129,121])+value[:,:,None]-y[:,:,None]*55
    moss = np.clip((.31-y+.23*grain(11,9)+.14*grain(57,31)) * 6,0,1)[:,:,None]
    put(0,0,rock*(1-moss)+moss*(np.array([99,114,58])+grainy[:,:,None]))
    bark = grain(33,4)*26+grain(120,7)*13+grain(8,11)*14+grainy*.62
    bark += 12*np.sin((x+.023*grain(7,6))*173)
    put(1,0,np.array([98,76,57])+bark[:,:,None])
    radius = np.hypot(x-.48,y-.54)+grain(9,9)*.011
    put(0,1,np.array([188,142,90])+(grainy+16*np.sin(201*radius)-48*(radius>.41))[:,:,None])
    leaves = np.array([42,66,28])+(grain(10,9)*27+grain(41,42)*19+grainy*.62)[:,:,None]
    put(1,1,leaves)
    draw = ImageDraw.Draw(atlas)
    for _ in range(3050):
        u,v = rng.integers(526,1010,2)
        lum = int(rng.uniform(-23,63)+28*sin(.061*u)*cos(.038*v)-(v-750)*.086)
        for side in (1,-1):
            width = int(rng.integers(7,21))*side
            h = int(rng.integers(7,21))
            colour = tuple(max(0,c+lum) for c in (52,81,28))
            draw.polygon([(u,v),(u+width,v-3),(u+width,v-h),(u,v-4)],fill=colour)
            draw.line((u,v-2,u+width,v-h),fill=tuple(c+35 for c in colour))
    # Sprays sample from the dark attachment point to a sunlit margin.
    leaf = np.asarray(atlas.crop((512,512,1024,1024)),float)
    vein = 23*np.exp(-((x-.5)/.022)**2)
    tip = (1-y)**1.6
    tint = tip[...,None]*[59,69,15]+(1-tip[...,None])*[6,16,4]
    leaf = .61*leaf+tint+vein[...,None]
    put(1,1,leaf)
    atlas.save(DEST/"lichen.png")


# Main block footprint and slope; smaller stones key its foot into the ground.
ROCKS = {
    "granite-knee": (1.54,1.2,1.83, .27,7,[(-1.25,.6,.69),(.94,.86,.62),(.2,-1.01,.51)]),
    "lichen-table": (2.16,1.24,1.21,-.39,6,[(-1.52,-.8,.67),(1.66,.32,.61)]),
    "fox-stoop": (1.31,1.05,1.52,-.13,5,[(1.12,.18,1.02),(-.37,-.97,.52),(1.7,-.23,.52)]),
    "tooth-and-root": (1.16,1.02,2.15,.36,6,[(-1.04,.27,1.2),(-1.47,-.35,.76),(.31,.9,.64)]),
    "split-brow": (1.61,1.36,2.36,-.37,8,[(1.29,.04,1.41),(1.87,.75,.73),(-1.1,-.97,.88)]),
    "cold-flake": (1.85,.83,1.52,.48,5,[(-1.1,.73,.78),(-1.74,.18,.63),(.87,-.58,.58)]),
    "heather-slab": (1.29,1.18,.89,-.21,7,[(1.18,.24,.55),(-.65,.69,.54)]),
    "cairn-back": (1.26,1.19,1.73,.08,8,[(.04,1.28,.81),(-1.17,.16,.71),(1.04,-.29,.72)]),
}


def block(m,x,z,w,d,h,lean,n,phase):
    start = len(m.positions)
    m.loft([(-.74,x,z,.8*w,.75*d),(.05,x,z,w,d),
            (.38*h,x+.5*lean,z,.94*w,.97*d),(.71*h,x+.78*lean,z,.88*w,.8*d),
            (.94*h,x+lean,z-.1*d,.68*w,.68*d),(h,x+lean,z,.39*w,.4*d)],n,ROCK)
    for k in range(start,len(m.positions)):
        a,b,c = m.positions[k]
        t = atan2(a-x,c-z)
        m.positions[k] = (a+.09*w*cos(2*t+phase),b+.09*h*sin(3*t-phase),c+.097*d*sin(2*t+phase))
        if k>=len(m.positions)-n-2:
            m.uv[k] = m.map_uv(ROCK,.5+.29*(a-x)/w,.14+.16*(c-z)/d)


def crag(m,design):
    w,d,h,lean,n,feet = design
    block(m,0,0,w,d,h,lean,n,.4)
    yield
    for i,(x,z,r) in enumerate(feet):
        block(m,x,z,r,.84*r,r*1.18,lean*.6,6+i,i+.4)
    yield


# The log axis runs along X. Retain the dark ring of bark around each cut end.
def wood(m,x,y,z,length,r,tilt=0):
    def point(u,a,size):
        return (x+u*length,y+tilt*u+r*size*cos(a),z+r*size*sin(a))
    for i in range(9):
        a,b = i*2*pi/9,(i+1)*2*pi/9
        m.simple_face([point(-.5,a,1),point(-.5,b,1),point(.5,b,1),point(.5,a,1)],RIND,
                      [(i/9,1),((i+1)/9,1),((i+1)/9,0),(i/9,0)])
        for end in (-.5,.5):
            start,stop = (a,b) if end>0 else (b,a)
            m.simple_face([point(end,start,1),point(end,stop,1),point(end,0,0)],HEART,
                          [(.5+.48*cos(t),.5+.48*sin(t)) for t in (start,stop)]+[(.5,.5)])


LOGS = {
    "broken-limb": (3.6,.32,.21,[(-.7,.47,.6),(.98,.32,-.49)]),
    "forkfall": (4.65,.36,-.33,[(-1.56,.97,.42),(-1.31,.57,-.63),(.49,.46,.44)]),
    "storm-bole": (4.22,.51,.24,[(-1.17,.37,.22),(.97,.52,-.53)]),
    "windthrow": (3.54,.44,.36,[(-.92,.31,.39),(.84,.51,-.28),(1.35,.85,.22)]),
}


def down(m,design):
    length,r,tilt,arms = design
    wood(m,0,r-.11,0,length,r,tilt)
    yield
    for x,h,z in arms:
        m.loft([(r-.21,x,0,.16,.14),(r+h,x+.32,z,.078,.069)],6,RIND)
    yield


BRAMBLES = {
    "billows": [(-1.04,0,.51,.91),(.09,0,.77,1.19),(1.18,-.06,.54,.86)],
    "bank-hedge": [(-1.32,.2,.41,.67),(-.57,0,.68,.79),(.32,.1,.64,.92),(1.24,0,.72,.76)],
    "gorse-arch": [(-.68,0,.41,.89),(0,.1,.74,.8),(.64,-.24,.53,.73)],
    "brier": [(-.45,.2,.56,.62),(.28,.03,.8,.81),(.99,-.21,.39,.64)],
    "broom": [(-.87,0,.34,.67),(-.18,.13,.48,.83),(.53,.1,.68,.62)],
    "ground-rose": [(-.37,.38,.37,.75),(.17,-.4,.52,.89),(.69,.47,.31,.56)],
    "berry-mound": [(-.87,.33,.4,.71),(0,-.03,.71,1.18),(.79,-.16,.53,.83)],
    "brook-hedge": [(-.94,0,.65,.91),(0,.1,.54,.94),(1.08,.05,.73,.89)],
}


def leaf_pair(m,origin,angle,reach,rise,half,bright):
    # A folded spray with a narrow pointed tip and a deep centre vein.
    # Even the longest is under 80 cm, with individual leaves on both faces.
    x,y,z = origin
    dx,dz = cos(angle),sin(angle)
    def point(t,side,lift):
        return (x+t*reach*dx-side*half*dz,y+rise*t+lift,z+t*reach*dz+side*half*dx)
    root,mid,tip = origin,point(.54,0,.079),point(1,0,.012)
    assert max(reach*reach+(rise+.012)**2,4*half*half)<.8**2
    for side in (-1,1):
        flank = point(.52,side,.041)
        uv = [(.5,.99),(.5,.59),(.5+side*.46,.59),(.5,bright)]
        for indices in ((0,1,2),(1,3,2)):
            pts = [(root,mid,flank,tip)[i] for i in indices]
            tex = [uv[i] for i in indices]
            m.simple_face(pts,FOLIAGE,tex)
            m.simple_face(pts[::-1],FOLIAGE,tex[::-1])


def brambles(m,group):
    for i,(x,z,y,r) in enumerate(group):
        # Three branches support crossed rosettes at different heights.
        for k in range(3):
            a = i*.79+2.4*k
            u,v = x+cos(a)*r*.31,z+sin(a)*r*.31
            h = y*.61+.091*k
            m.loft([(-.31,x,z,.07,.066),(h,u,v,.031,.028)],5,RIND)
            for j in range(7):
                t = j*2.4+a
                leaf_pair(m,(u,h-.09,v),t,.27+.095*r+.095*sin(3*t),
                          .24+.14*cos(t*2+k),.101+.021*sin(j),.22+.13*cos(k))
    yield
    for i,(x,z,y,r) in enumerate(group):
        for k in range(7):
            a = i+2.4*k
            u,v = x+.49*r*cos(a),z+.49*r*sin(a)
            h = .07+y*(.27+.27*cos(k*3.9))
            for j in range(6):
                t = a+j*2.4
                leaf_pair(m,(u,h-.09,v),t,.32+.074*cos(t*3),.27+.15*sin(a+t),
                          .095+.018*sin(t),.13+.11*cos(a))
    yield


STORES = {
    "market-load": [(-.54,0,0,"slatted-case"),(.54,0,0,"linen-bales"),(-.54,.73,0,"folded-bolts")],
    "dyers-stack": [(-.54,0,0,"slatted-case"),(.54,0,0,"slatted-case"),(.27,.71,0,"dyers-jars")],
    "provision-stack": [(-.54,0,0,"slatted-case"),(.54,0,0,"slatted-case"),(0,.74,0,"slatted-case"),(0,1.48,0,"twine-tubs")],
    "fuel-stack": [(-.56,0,0,"stake-bundle"),(.56,0,0,"tile-hod")],
}


def stores(m,group):
    for x,y,z,load in group:
        start = len(m.positions)
        list(cargo(m,load))
        m.positions[start:] = [(a+x,b+y,c+z) for a,b,c in m.positions[start:]]
    yield
    for x in (-.6,.6):
        m.box(x,-.23,0,.14,.21,.73,WOOD)
    yield


def build():
    paint()
    for name,profile in ROCKS.items():
        w,d,h = profile[:3]
        def hull(m):
            m.loft([(-.64,0,0,w*.88,d*.9),(.68*h,0,0,w*.81,d*.72),
                    (.92*h,profile[3],0,w*.47,d*.53)],7,STONE)
        export("copse",name,lambda m: crag(m,profile),hull,TEXTURE,Grove())
    for name,profile in LOGS.items():
        length,r = profile[:2]
        export("copse",name,lambda m: down(m,profile),
               lambda m: m.box(0,-.15,0,length,r*1.94,r*1.9,BARK),TEXTURE,Grove())
    for name,profile in STORES.items():
        height = max(y for _,y,_,_ in profile)+.64
        export("copse",name,lambda m: stores(m,profile),
               lambda m: m.box(0,-.18,0,2.1,height+.18,.61,WOOD))
    for name,group in BRAMBLES.items():
        m = Grove()
        small_shape(name,m,brambles(m,group),TEXTURE,"thickets")


if __name__ == "__main__":
    build()
