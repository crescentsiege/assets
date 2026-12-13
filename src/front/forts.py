"""Reusable curtain courses, moving gate leaves and the three works of the upper basin."""
import math
import sys
from front_basin import ROOT, P, np, Image, ImageDraw
sys.path.insert(0,str(ROOT/'src/homelands'))
from masonry import Masonry, col, canopy, arch
sys.path.insert(0,str(ROOT/'src/sedge'))
from fittings import spar
from shapes import export

STONE,BRICK,BRONZE,OAK,REED,IRON,LIME,CAP=range(8)
TEXTURE='obj/blocking/front/works.ktx2'
SIZES={'curtain':(12,5.4,2.1),'levee-wall':(12,3.8,2.1),'bastion':(6,8.4,6),
       'ramp-cheek':(12,3.5,1.2),'gate-leaf':(10,4.3,.52),'lift-arm':(1.5,2,1.2),
       'skiff-cradle':(7,11,4),'gauge-head':(7,12,7),'brick-stack':(7,13,6),
       'seal-socket':(1.25,1.2,.78),'charter-seat':(2.7,1.9,1.8),'siege-stone':(1.5,1.7,.65)}


class Works(Masonry):
    @staticmethod
    def map_uv(mat,u,v):
        return ((mat%4+.012+.976*u)/4,(mat//4+.012+.976*v)/2)


def materials(dest):
    rng=np.random.default_rng(7794)
    atlas=Image.new('RGB',(512,512))
    z,x=np.mgrid[:256,:128]
    for mat,base in enumerate([(148,151,129),(147,81,57),(168,126,67),(93,75,55),
                               (135,135,87),(76,87,85),(214,203,158),(141,137,118)]):
        colour=np.array(base)
        value=.95+.055*np.cos(x/18+z/24)+rng.normal(0,.024,x.shape)
        if mat in (OAK,REED):value+=.12*np.cos(x*(.32 if mat==OAK else 1.03)+.17*np.cos(z/22))
        if mat in (BRONZE,IRON):value+=.14*np.cos(x/27+z/121)+.06*np.exp(-((x-33)/7)**2)
        if mat==LIME:value-=.13*np.exp(-((z-241)/31)**2)
        img=Image.fromarray(np.uint8(np.clip(value[...,None]*colour,0,255)));d=ImageDraw.Draw(img)
        if mat in (STONE,BRICK,CAP):
            w,h=(39,18) if mat==BRICK else (71,38)
            for j in range(-1,256//h+1):
                for i in range(-1,128//w+1):
                    a=i*w+(j%2)*w//2;b=j*h
                    f=rng.uniform(.89,1.08);c=lambda n:tuple(np.uint8(np.clip(colour*f*n,0,255)))
                    d.rounded_rectangle((a,b,a+w-1,b+h-1),3,fill=c(1),outline=c(.72))
                    d.line((a+4,b+2,a+w-7,b+2),fill=c(1.15))
                    for _ in range(17):
                        u=a+rng.integers(3,w-6);v=b+rng.integers(3,h-3)
                        d.line((u,v,u+3,v),fill=c(rng.uniform(.85,1.12)))
        if mat==REED:
            for y in (19,25,110,116,203,209):d.line((0,y,128,y+3),fill=(75,78,54),width=2)
        atlas.paste(img,(mat%4*128,mat//4*256))
    atlas.save(dest/'works.png')


def build_shape(m,k):
    if k in ('curtain','levee-wall'):
        h=4.5 if k=='curtain' else 3
        m.box(0,-1.2,0,12,h+1.2,2,STONE)
        m.box(0,h-.25,0,12,.38,2.34,CAP)
        for x in (-5.1,-1.7,1.7,5.1):
            m.box(x,h,0,1.71,.96,1.75,STONE if k=='curtain' else OAK)
        yield
        for x in (-5.1,-1.7,1.7,5.1):m.box(x,h+.94,0,1.88,.2,1.91,CAP)
        if k=='levee-wall':m.box(0,.8,1.06,12,.80,.14,REED)
    elif k=='bastion':
        m.loft([(-1.3,0,0,3.5,3.5),(.7,0,0,3.3,3.3),(6.4,0,0,2.65,2.65),
                (6.8,0,0,3.15,3.15),(7.25,0,0,3.15,3.15)],8,STONE)
        yield
        for i in range(8):
            a=i*math.pi/4;x,z=2.68*math.sin(a),2.68*math.cos(a)
            m.box(x,7.24,z,1.25,1.1,1.25,CAP)
        for z in (-2.79,2.79):m.box(0,4.1,z,.45,1.45,.11,IRON)
    elif k=='ramp-cheek':
        # Stepped battered side of a permanently open grade.
        for i,h in enumerate((.8,1.4,2.1,2.8,3.5,4.1)):
            m.box(2*i-5,-.8,0,2,h+.8,1.12,BRICK)
        yield
        for i,h in enumerate((.8,1.4,2.1,2.8,3.5,4.1)):
            m.box(2*i-5,h-.15,0,2.07,.27,1.35,CAP)
    elif k=='gate-leaf':
        # The origin is the hinge. The positive local X axis spans the throat.
        for x in np.linspace(.42,9.58,13):
            m.box(x,.12,0,.73,3.15+.42*abs(5-x)/5,.41,OAK)
        m.box(.15,-.15,0,.35,4.42,.62,IRON)
        yield
        for h in (.5,2.53):
            m.box(5,h,0,9.86,.25,.54,IRON)
        for z in (-.25,.25):
            spar(m,(.4,.71,z),(9.45,2.75,z),.13,BRONZE,5)
        for x in (1.1,4.9,8.7):m.box(x,.46,.29,.17,2.45,.14,BRONZE)
    elif k=='lift-arm':
        # Rocking beam rotates about the journal, whose fixed plinth is placed separately.
        spar(m,(0,0,0),(0,1.08,.72),.15,OAK)
        spar(m,(-.60,1.08,.72),(.60,1.08,.72),.13,BRONZE)
        yield
        m.loft([(-.20,0,0,.39,.34),(.02,0,0,.46,.34),(.25,0,0,.28,.26)],10,IRON)
    elif k=='skiff-cradle':
        for x in (-2.75,2.75):
            m.box(x,-.58,0,1.49,.84,1.47,STONE)
            m.box(x,.26,0,1.24,.22,1.21,CAP)
        for x in (-2.75,2.75):
            m.loft([(-.7,x,0,.5,.52),(1.5,x,0,.36,.38),(12,x,0,.20,.20)],8,OAK)
            m.box(x,11.9,0,.67,.29,.67,BRONZE)
        for a,b in [((-2.7,5.4,0),(2.7,7.6,0)),((2.7,5.4,0),(-2.7,7.6,0))]:spar(m,a,b,.2,OAK)
        m.box(0,10.9,0,6.35,.3,.43,OAK)
        yield
        # A punt hangs between the crossed trestles. The gunwales and
        # runners curl up towards both ends, clear of the objective cloth.
        for side in (-1,1):
            for x1,x2,y1,y2 in [(-3.4,-2,3.76,3.24),(-2,2,3.24,3.24),(2,3.4,3.24,3.76)]:
                spar(m,(x1,y1,side*1.03),(x2,y2,side*1.03),.14,BRONZE)
                spar(m,(x1,y1-.29,side*.83),(x2,y2-.29,side*.83),.23,OAK)
            spar(m,(2*side,2.91,-.85),(2*side,10.97,0),.068,REED)
            spar(m,(2*side,2.91,.85),(2*side,10.97,0),.068,REED)
        m.box(0,2.51,0,5.93,.36,1.51,OAK)
        for x in (-2,0,2):
            spar(m,(x,1,-1.9),(x,3.7,1.7),.24,OAK)
            spar(m,(x,1,1.9),(x,3.7,-1.7),.24,OAK)
        for z in (-2,2):m.box(0,.55,z,7,1.10,.8,REED)
    elif k=='gauge-head':
        for y,r in ((-.67,3.91),(.17,3.72),(.51,3.61)):
            m.loft([(y,0,0,r,r),(y+(.88 if y<0 else .37),0,0,r,r)],8,CAP)
        m.loft([(-1,0,0,3.7,3.7),(1.1,0,0,3.4,3.4),(1.5,0,0,2.7,2.7),(7,0,0,2.4,2.4)],8,STONE)
        m.loft([(6.96,0,0,3.17,3.17),(7.52,0,0,3.17,3.17)],8,CAP)
        for x in (-2.0,2.0):
            for z in (-2.0,2.0):col(m,x,z,7.45,3.65,.22,OAK)
        canopy(m,0,11.05,0,7.1,7.1,2.2,IRON)
        col(m,0,0,12.6,6.25,.27,BRONZE)
        for h in (1.4,4.5,6.4):m.loft([(h,0,0,2.81,2.81),(h+.24,0,0,2.81,2.81)],8,CAP)
        yield
        for z in (-2.51,2.51):
            m.box(0,1.45,z,.98,5.30,.33,IRON)
            for j in range(10):m.box(0,1.8+j*.48,z*1.09,.81 if j%2==0 else .43,.09,.16,LIME)
        for side in (-1,1):
            # The east and west dials can be read from the cross street.
            x=2.72*side
            spar(m,(side*2,4.2,0),(x,4.2,0),1.43,BRONZE,16)
            spar(m,(x,4.2,0),(x*1.03,4.2,0),1.17,LIME,16)
            for i in range(12):
                a=i*math.pi/6
                m.box(x*1.04,4.12+.98*math.cos(a),.98*math.sin(a),.13,.16,.13,IRON)
            spar(m,(x*1.06,4.24,0),(x*1.06,4.85,.55),.081,OAK)
        for x in (-1.9,1.9):spar(m,(x,7.7,1.95),(-x,10.65,1.95),.115,OAK)
    elif k=='brick-stack':
        m.box(0,-.7,0,7.92,.88,6.47,STONE)
        m.box(0,.17,0,7.55,.15,6.28,IRON)
        m.box(0,-.8,0,7.3,3.0,5.8,BRICK)
        for x,z,h,r in [(-1.9,0,12.6,1.43),(1.25,.6,8.1,1.68),(1,-1.58,5.7,.85)]:
            m.loft([(1.9,x,z,r*1.23,r*1.23),(3.15,x,z,r,r),(h-.5,x,z,r*.83,r*.83),
                    (h,x,z,r*.92,r*.92)],8,BRICK)
        col(m,0,0,1.9,12.45,.22,IRON)
        yield
        for side in (-1,1):
            for x in (-1.79,1.79):
                m.box(x,.13,side*2.94,1.71,1.54,.13,IRON)
                arch(m,x,1.03,side*3.04-.13,1,.26,.22,CAP)
                for dx in (-1.11,1.11):
                    m.box(x+dx,-.19,side*3.04,.23,1.23,.26,CAP)
                for dx in (-.63,-.21,.21,.63):
                    m.box(x+dx,.14,side*3.06,.11,1.51,.14,BRONZE)
            m.box(0,2.22,side*2.81,7.36,.19,.62,CAP)
        for x,z,h,r in [(-1.9,0,12.6,1.43),(1.25,.6,8.1,1.68)]:
            for j in (0,2,3,5):m.box(x+math.sin(j)*r*.72,h-.02,z+math.cos(j)*r*.72,.52,.51,.52,BRICK)
            for y in (3.8,h-1):m.loft([(y,x,z,r,r),(y+.16,x,z,r,r)],8,IRON)
    elif k=='seal-socket':
        # Project the bracket past the canopy lip to carry the clan cloth.
        m.box(0,.05,0,1.25,.26,.56,IRON)
        col(m,0,0,-.18,1.36,.27,BRONZE)
        for hand in (-1,1):
            spar(m,(hand*.57,.1,0),(0,.85,0),.09,BRONZE)
        yield
        for y in (.12,.68,.97):
            m.loft([(y,0,0,.33,.33),(y+.11,0,0,.33,.33)],10,CAP)
    elif k=='charter-seat':
        m.box(0,-.28,0,2.7,.49,1.8,STONE)
        m.box(0,.2,0,2.13,.52,1.27,STONE)
        m.box(0,.7,0,2.30,.18,1.42,CAP)
        m.box(0,.84,-.53,2.12,1.03,.29,STONE)
        for x in (-1.,1.):m.box(x,.83,0,.25,.38,1.23,CAP)
        yield
        m.box(0,1.1,-.36,.83,.54,.07,BRONZE)
        for x in (-.32,0,.32):m.box(x,1.19,-.31,.045,.31,.04,LIME)
        for x in (-.82,.82):col(m,x,-.54,1.83,.27,.15,BRONZE)
    elif k=='siege-stone':
        m.loft([(-.25,0,0,.78,.38),(.22,0,0,.72,.35),(1.40,0,0,.60,.26),
                (1.66,0,0,.42,.20)],8,STONE)
        m.box(0,1.38,0,1.22,.12,.55,CAP)
        yield
        for side in (-1,1):
            z=side*.285
            m.box(0,.42,z,.68,.81,.09,IRON)
            for hand in (-1,1):
                spar(m,(0,.50,z*1.23),(hand*.28,.87,z*1.23),.038,LIME,4)
                spar(m,(hand*.28,.87,z*1.23),(0,1.16,z*1.23),.038,LIME,4)
    yield


def build():
    dest=P/'obj/blocking/front';dest.mkdir(parents=True,exist_ok=True)
    materials(dest)
    for k,(w,h,d) in SIZES.items():
        def hull(m):
            m.box(5 if k=='gate-leaf' else 0,-.2,0,w,h+.2,d,CAP)
        texture="obj/blocking/bays/works.ktx2" if k in ("brick-stack","skiff-cradle","gauge-head") else TEXTURE
        export('front',k,lambda m:build_shape(m,k),hull,texture,Works(),always_lods=True)


if __name__=='__main__':build()
