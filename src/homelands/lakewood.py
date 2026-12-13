"""Blue cypresses and white flowering pears on the sheltered lakeside."""
from math import sin, cos, pi
import numpy as np
from PIL import Image, ImageDraw

from land import P
from canopy import FRESH, Tree, tree
from forest import crown
from shapes import BARK, LEAF, NEEDLE, export

SEED=2943
ATLAS="obj/blocking/lakewood/sapwood.ktx2"

# Individual spears share a root collar. Terminal height, offset, spread,
# width and the point at which the dense skirt begins.
CYPRESS={
    "dark-lance":[(11.3,-.25,.12,1.2,1.8)],
    "sky-needle":[(13.2,.29,-.14,.97,2.65),(6.9,-1.11,.21,.67,1.27)],
    "chapel-pair":[(9.5,-1.03,.31,1.03,1.32),(11.1,.89,-.51,1.12,2.45)],
    "pilgrim":[(7.1,1.18,.05,.96,1.96),(9,-.38,.09,1.18,1.48),(4,-.84,1.2,.85,.64)],
    "dipped-tip":[(8.92,-1.21,.12,1.49,2.91),(4.63,.81,.43,.81,2.15)],
    "cloister":[(10.6,.22,-.7,1.74,2.63),(7.8,1.45,.58,1,2.62),(8,-1.36,.18,.92,2.19)],
    "quay-spire":[(8.89,.07,.11,1.56,1.11)],
}
# Fork, prevailing wind and sprays of blossom, from the waterside up.
PEARS={
    "arched-bough":(2.21,-.41,[(-2,.7,4.1,1.64),(-.76,-1.31,5.07,1.97),(1.61,.3,3.77,1.33)]),
    "foam-tree":(2.62,.23,[(-1.74,.1,4.7,1.52),(.56,1.12,5.1,1.85),(1.02,-.91,5.33,1.56),(.13,.14,7.1,1.71)]),
    "fan-pear":(2.72,-.19,[(-2.16,.66,4.2,1.59),(.23,-.7,5.46,1.57),(2.19,.3,4.36,1.7)]),
    "late-bloom":(3.62,.54,[(-1.36,-.51,6.04,1.54),(2.13,.52,5.42,1.81),(.46,.14,7.56,1.84)]),
    "lantern-pear":(2.43,.07,[(-.83,-.51,4.21,1.81),(.84,.36,4.47,1.51),(.14,.04,5.36,1.25)]),
    "white-crook":(2.56,-.72,[(-2.24,.73,5.19,1.57),(-1.71,-.91,4.4,1.76),(.93,.58,3.42,1.15)]),
    "snow-flower":(2.13,.36,[(-1.33,-.44,3.24,1.16),(.83,-1.1,4.07,1.42),(1.84,.91,4.41,1.41),(.16,.51,5.74,1.37)]),
}


def pigments():
    rng=np.random.default_rng(SEED)
    atlas=Image.new("RGB",(1024,1024))
    u,v=np.mgrid[0:1:512j,0:1:512j][::-1]
    def cloud(w,h):
        im=Image.fromarray(rng.integers(256,size=(h,w),dtype=np.uint8))
        return np.asarray(im.resize((512,512),Image.Resampling.BICUBIC))/127.5-1
    for i,colour in enumerate(((107,81,62),(92,116,55),(34,82,74),(228,193,169))):
        speckle=11*cloud(154,134)+6*cloud(302,303)+13*cloud(25,19)
        if i==0:
            fork=u+.041*cloud(8,5)+.006*cloud(42,17)
            speckle+=18*cloud(62,11)-27*v**2
            for line in rng.random(33):
                d=(fork-line)*182
                speckle+=21*np.exp(-(d-1)**2)-37*np.exp(-d*d)
        else:
            speckle+=57*(.5-v)+23*cloud(14,11)+12*cloud(52,26)
        image=Image.fromarray(np.uint8((colour+speckle[...,None]).clip(0,255)))
        brush=ImageDraw.Draw(image)
        if i:
            for x,z in rng.integers(0,512,(2907,2)):
                base=np.array(image.getpixel((x,z)))
                ink=tuple(np.uint8((base*rng.uniform(.59,1.44)).clip(0,255)))
                if i==2:
                    brush.line((x,z,x+rng.integers(-6,7),z+11),ink,2)
                else:
                    brush.ellipse((x-3,z-1,x+4,z+5),ink)
                    if i==1 and rng.random()<.14:
                        brush.ellipse((x-2,z-2,x+2,z+2),(242,219,198))
        atlas.paste(image,(512*(i%2),512*(i//2)))
    atlas.save(P/"obj/blocking/lakewood/sapwood.png")


def spears(m,design):
    for i,(h,x,z,w,y) in enumerate(design):
        r=.34 if i==0 else .18
        m.loft([(-.46,0,0,r,r),(.58,0,0,r*.81,r*.78),(y+.6,x*.6,z*.6,r*.51,r*.46),
                (h-.84,x,z,.05,.05)],8,BARK)
        def section(t,r):
            return (y+(h-y)*t,x*(.66+.34*t),z*(.66+.34*t),r*w,.88*r*w)
        m.loft([section(t,r) for t,r in ((0,.41),(.09,.87),(.26,1),(.52,.88),(.76,.62),(.91,.37),(1,.04))],10,NEEDLE)
    yield
    for i,(h,x,z,w,y) in enumerate(design):
        count=15 if len(design)==3 else 24
        for k in range(count):
            t=.88*(k+.5)/count
            a=k*2.4+i
            r=w*(.91-.67*t*t)
            u=x*(.66+.34*t)+r*cos(a)
            v=z*(.66+.34*t)+.88*r*sin(a)
            width=.29*r
            b=y+(h-y)*t
            m.loft([(b,u,v,width,width),(b+.55,u+.14*cos(a),v+.14*sin(a),width*.87,width*.78),
                    (b+1.09,u+.32*cos(a),v+.32*sin(a),.019,.019)],5,NEEDLE)
    yield


def blossom(m,design):
    fork,bend,arms=design
    m.loft([(-.4,0,0,.42,.44),(.41,0,0,.32,.34),(fork*.65,.22*bend,0,.24,.21),
            (fork,bend,0,.18,.14)],9,BARK)
    for i,(x,z,y,w) in enumerate(arms):
        m.loft([(fork*.63,bend*.21,0,.18,.15),(fork,bend,0,.14,.11),
                (fork+.47*(y-fork),.81*x,.68*z,.087,.08),(y,x,z,.05,.04)],6,BARK)
        crown(m,x,y,z,w,w*1.61,.87*w,LEAF,1.3*i)
    yield
    for i,(x,z,y,w) in enumerate(arms):
        for k in range(12 if len(arms)==4 else 22):
            a=k*2.4+i
            h=y+w*(.19+.51*sin(k*1.91))
            r=w*(.76+.21*cos(k*1.91))
            for j in range(4):
                m.leaf(x+r*cos(a),h,z+.86*r*sin(a),a+j*1.57,.29,.111,.29-.13*j,FRESH)
    yield


def build():
    pigments()
    for family,paint,h,r in ((CYPRESS,spears,4,.29),(PEARS,blossom,2.31,.33)):
        for i,(name,design) in enumerate(family.items()):
            lean=(.04,-.067,.019,-.031,.062)[i%5]
            def trunk(m):
                offset=0 if family is CYPRESS else design[1]
                m.loft([(-.39,0,0,r,r),(h,offset+lean*(h-.52),0,r*.58,r*.58)],8,BARK)
            export("lakewood",name,lambda m:tree(m,paint,design,SEED+i,lean),trunk,ATLAS,Tree())


if __name__=="__main__":
    build()
