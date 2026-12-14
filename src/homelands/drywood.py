"""Umbrella thorns, wind-bent palms and broken dry spines at Embercut."""
from math import sin, cos, pi

import numpy as np
from PIL import Image, ImageDraw

from land import P, terrain_sampler, distance, ROUTES
from country import trail_distance
from canopy import Tree, tree, FRESH, SNAGS
from forest import crown
from shapes import BARK, LEAF, NEEDLE, export
from verges import place
from zones.groves import reserve, restrictions
from badlands import FANS, GRASSES, DRY

SEED=1032
ATLAS="obj/blocking/drywood/leaflets.ktx2"
# Fork, lean and the disc-like crowns of mature trees on the wash.
THORNS={
    "long-shadow":(3.11,.17,[(-2.13,0,5.74,2.36),(.51,-1.21,6.43,2.61),(1.84,.71,5.89,2.07)]),
    "furnace-fork":(2.61,-.23,[(-1.51,-.22,6.21,2.28),(1.4,.38,4.3,1.77)]),
    "ochre-tree":(2.76,.08,[(-1.64,1.17,4.29,1.96),(.43,-.57,4.66,2.28),(2.32,.46,4.15,1.71)]),
    "ridge-shade":(4.26,-.07,[(-1.83,-.31,7.1,2.51),(1.42,.11,7.63,2.78)]),
    "caravan-thorn":(3.41,.11,[(-2.01,.46,5.63,1.61),(0,-1.61,6.43,2.21),(1.74,.44,6.17,2.36)]),
    "dust-fan":(2.43,-.19,[(-1.83,-.26,4.06,1.64),(.33,.33,4.23,1.88)]),
    "yelping-tree":(2.61,.21,[(-1.23,.76,4.39,1.63),(-.28,-1.52,6.66,1.94),(1.56,.84,6.05,2.29)]),
}
# Trunk height, bow of the stem, frond length, number of mature fronds.
PALMS={
    "dune-plume":(7.41,-.13,3.13,13),
    "date-frond":(8.76,.09,2.81,14),
    "powder-palm":(6.32,.17,2.92,11),
    "court-spear":(9.14,-.04,2.42,13),
    "well-fringe":(4.72,-.19,2.12,9),
    "gate-palm":(6.85,.04,2.69,14),
    "long-bow":(5.27,.32,2.71,11),
}


def pigments():
    rng=np.random.default_rng(SEED)
    atlas=Image.new("RGB",(1024,1024))
    v,u=np.mgrid[0:1:512j,0:1:512j]
    def cloud(w,h):
        a=Image.fromarray(rng.integers(256,size=(h,w),dtype=np.uint8))
        return np.asarray(a.resize((512,512),Image.Resampling.BICUBIC))/127.5-1
    for k,tone in enumerate(((116,76,53),(107,116,46),(57,95,63),(165,151,59))):
        value=15*cloud(201,162)+8*cloud(379,413)+18*cloud(21,17)
        if k==0:
            angle=2*pi*(v*17+.057*cloud(21,51)+.092*np.sin(u*18))
            value+=21*cloud(79,9)+16*np.sin(angle)+9*np.cos(2*angle)-28*v*v
        else:
            value+=29*cloud(7,8)+63*(.42-v)
        patch=Image.fromarray(np.uint8((tone+value[...,None]).clip(0,255)))
        pen=ImageDraw.Draw(patch)
        if k:
            for x,y in rng.integers(0,512,(2403,2)):
                ink=tuple(np.uint8((np.array(patch.getpixel((x,y)))*rng.uniform(.61,1.34)).clip(0,255)))
                if k==2:
                    pen.line((x,y,x+4,y+17),ink,2)
                else:
                    pen.polygon(((x,y),(x+5,y-4),(x+11,y-3),(x+4,y+2)),ink)
        atlas.paste(patch,(512*(k%2),512*(k//2)))
    atlas.save(P/"obj/blocking/drywood/leaflets.png")


def thorn(m,d):
    h,lean,arms=d
    m.loft([(-.52,0,0,.39,.38),(.33,0,0,.32,.31),(h*.81,-.14,0,.19,.21),(h,0,0,.14,.15)],8,BARK)
    for k,(x,z,y,w) in enumerate(arms):
        m.loft([(h*.76,-.14,0,.17,.18),(h,0,0,.14,.13),
                (.59*y+.41*h,.77*x,.73*z,.11,.09),(y,x,z,.06,.04)],6,BARK)
        crown(m,x,y,z,w,.73*w,w*.81,LEAF,k*.83)
    yield
    for k,(x,z,y,w) in enumerate(arms):
        for i in range(5):
            t=i*2.4+k
            a,b=x+.74*w*cos(t),z+.58*w*sin(t)
            m.loft([(y-.74,x,z,.068,.071),(y-.4,a,b,.029,.033)],5,BARK)
            for j in range(5):
                m.leaf(a,y-.39,b,t+j, .39,.14,.29,FRESH if j%2 else LEAF)
    yield


def palm(m,d):
    h,lean,span,n=d
    m.loft([(-.42,0,0,.43,.43),(.34,0,0,.28,.29),(.55*h,.17,0,.20,.21),
            (h-.43,0,0,.23,.22),(h,0,0,.46,.41)],8,BARK)
    def point(t,u,w,lift):
        return (span*u*cos(t)-w*sin(t),h+lift*u-2.96*u*u,span*u*sin(t)+w*cos(t))
    for i in range(n):
        t=i*2.4
        lift=2.68+1.66*sin(t*2.9)
        for j in range(5):
            a,b=j/5,(j+1)/5
            wa,wb=.041+.25*sin(pi*a),.037+.25*sin(pi*b)
            p=[point(t,a,-wa,lift),point(t,b,-wb,lift),point(t,b,wb,lift),point(t,a,wa,lift)]
            for face in (p,p[::-1]):
                m.simple_face(face,NEEDLE if i%4 else LEAF)
    yield
    for i in range(n):
        t=i*2.4
        for j in range(9):
            x,y,z=point(t,.24+.078*j,0,2.68+1.66*sin(t*2.9))
            for side in (-1,1):
                m.leaf(x,y,z,t+side*(1.08-.054*j),.63-.025*j,.093,-.31-.017*j,
                       NEEDLE if (i+j)%4 else LEAF)
    yield


def build():
    pigments()
    for family,fn in ((THORNS,thorn),(PALMS,palm)):
        for i,(name,d) in enumerate(family.items()):
            h,lean=d[:2]
            def trunk(m):
                m.loft([(-.47,0,0,.38,.38),(h,lean*(h-.52),0,.21,.21)],8,BARK)
            export("drywood",name,lambda m:tree(m,fn,d,SEED+i,lean),trunk,ATLAS,Tree())


if __name__=="__main__":
    build()


def shade(rows,walk):
    rng=np.random.default_rng(SEED)
    sample=terrain_sampler("embercut")
    blocked=~walk.copy()
    # Leave both approaches and the full arrival area around the cistern clear.
    blocked[85:100,91:102]=True
    for l,t,r,b in restrictions("embercut"):
        blocked[t:b+1,l:r+1]=True
    groves=[
        (36,45),(50,46),(58,63),(72,52),(83,47),(100,52),(120,54),(126,73),
        (93,76),(69,89),(84,108),(96,89),(103,95),(114,86),(119,101),
        (132,108),(142,126),(145,111),(159,129),(158,141),(159,114),
        (544,430),(556,439),(562,451),(539,443),(576,417),(585,423),
        (881,827),(895,835),(883,844),(910,821),(900,852),(867,829),
    ]
    def plant(name,x,z,yaw,size):
        if min(x,z)<21 or max(x,z)>1130:
            return False
        if max(x,z)<192 and distance(x,z,ROUTES["embercut"])<4.42:
            return False
        if trail_distance("embercut",x,z)<6:
            return False
        group="blocking/woodlot" if name in SNAGS else "blocking/drywood"
        if not reserve(walk,blocked,f"obj/{group}/{name}.glb",x,z,yaw,size):
            return False
        place(rows,sample,group,name,x,z,yaw,size)
        for j,family in enumerate((FANS,DRY,GRASSES)):
            angle=j*2.12+yaw*.021
            u,v=round(x+1.18*cos(angle),2),round(z+1.18*sin(angle),2)
            if abs(sample(x,z)-sample(u,v))<=.46:
                key=str(rng.choice(tuple(family)))
                folder=("rosettes","downland","seedheads")[j]
                place(rows,sample,"decor/"+folder,key,u,v,yaw+j*63,.72*size)
        return True

    for i,(x,z) in enumerate(groves):
        family=PALMS if i<21 or i%3==0 else THORNS
        for j in range(2 if i<21 else 4):
            key=tuple(family)[(i+3*j)%len(family)]
            if (x,z)==(103,95):
                key="well-fringe"
            a,b=x,z
            for attempt in range(12):
                if attempt or j:
                    a,b=np.round(rng.normal((x,z),2.41+1.23*j),2)
                size=(.83,1.04,1.27)[(i+j)%3]
                if plant(key,float(a),float(b),i*49+37*j,size):
                    break

    # Thorn groves follow surviving wet seams in the dry channel. A low
    # density of dead stems breaks the skyline between the active forks.
    for j in range(80):
        x=rng.uniform(214,1110)
        z=.80*x+22+34*sin(x/96)+rng.normal(0,31)
        for k in range(3):
            name=str(rng.choice(tuple(SNAGS if j%6==1 and not k else THORNS)))
            a,b=np.round(rng.normal((x,z),6),2)
            plant(name,float(a),float(b),int(rng.integers(360)),(.74,1.02,1.36)[k])
