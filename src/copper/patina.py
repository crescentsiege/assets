"""Salt bloom, old copper sheet and the occupied buildings along the low road."""
from math import cos, sin, pi
import numpy as np
from PIL import Image

from fittings import OAK, BRONZE, IRON, PAINT, SLATE, spar


def age(base):
    image = base.resize((1024,1024),Image.Resampling.BICUBIC)
    rng = np.random.default_rng(863)
    v,u = np.mgrid[0:1:512j,0:1:342j]
    x,y = u*341,v*511

    def noise(w,h):
        tex = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(tex.resize((342,512),Image.Resampling.BICUBIC))/127.5-1

    for mat in (OAK,BRONZE,IRON,PAINT,SLATE):
        left,top = mat%3*341,mat//3*512
        flecks = noise(211,263)*11+noise(37,32)*12+noise(7,8)*14
        water = noise(46,8)+.52*noise(99,16)+.19*noise(168,124)
        drip = np.clip(.27*water+1.04-3.63*v,0,1)
        dirt = np.clip(.39*noise(18,5)+.19*water+2.7*v-1.99,0,1)
        if mat==OAK:
            grain = noise(144,10)*17+noise(29,5)*21+13*np.sin(91*u+3*np.sin(v*5))
            groove = x%53
            grain += -52*(groove<3)+19*(groove==4)
            rgb = [123,78,48]+(flecks+grain)[...,None]
        elif mat==SLATE:
            grain = noise(19,97)*16+noise(122,148)*10
            rgb = [133,116,96]+(grain+flecks-28*(v>.84)+32*(v<.093))[...,None]
            bloom = np.clip(.59*noise(29,11)+.29*noise(198,146)+v-.87,0,1)
            rgb += bloom[...,None]*[92,79,64]
        else:
            pigment = {BRONZE:[175,94,48],IRON:[71,75,77],PAINT:[69,136,120]}[mat]
            a,b = x%83,y%126
            seam = (b<6)|(a<4)
            bolt = (a-14)**2+(b-17)**2
            sheen = .37*np.cos(5*u)+.69*noise(14,37)
            value = flecks+14*sheen-51*seam+32*((b>=6)&(b<10))-62*(bolt<64)+107*(bolt<29)
            rgb = pigment+value[...,None]
            oxidation = .54*water+.71*noise(7,12)+.41*noise(28,57)+.17*noise(182,192)
            rust = np.clip(oxidation-.39+.38*(v>.69)+.42*seam,0,1)
            patina = [76,2,-38] if mat==IRON else [-108,43,63] if mat==BRONZE else [93,-53,-68]
            rgb += rust[...,None]*patina
        rgb -= drip[...,None]*[45,39,32]+dirt[...,None]*[69,56,43]
        image.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(left,top))
    return image


def course(m,x,z,w,d):
    for j in range(2):
        y = -.71+.59*j
        width,depth = w-.23*j,d-.17*j
        n = int(w/.92)+j
        for i in range(n):
            m.box(x+width*((i+.5)/n-.5),y,z,width/n-.019,.584,depth,SLATE)


def shed(m):
    course(m,0,0,5.72,4.69)
    for side in (-1,1):
        for x in (-2.56,.13,2.56):
            m.box(x,.34,side*2.12,.17,2.51,.21,OAK)
            spar(m,(x,1.97,side*2.22),(x,2.68,side*2.77),.087,OAK,5)
        m.box(0,2.39,side*2.18,5.42,.22,.21,IRON)
        m.box(0,2.62,side*2.74,6.51,.19,.16,PAINT)
        for i in range(11):
            def corner(j,k):
                return ((i-5+j)*.59,4.31-k*1.58,k*side*2.77)
            face = [corner(-.5,0),corner(.5,0),corner(.5,1),corner(-.5,1)]
            for f in (face,face[::-1]):
                m.simple_face(f,BRONZE if i%3 else PAINT)
        m.simple_face([(side*2.63,2.72,side*2.64),(side*2.63,2.72,-side*2.64),
                       (side*2.63,4.31,0)],OAK)
        for i in range(5):
            m.box(side*2.68,2.83+.19*i,0,.14,.1,1.8-.28*i,IRON)
    m.box(0,4.27,0,6.82,.16,.29,IRON)
    yield
    # A high square ventilator and a tapered stack above the water wheel.
    m.box(.71,3.71,0,1.83,1.38,1.22,OAK)
    for j in range(4):
        m.box(.71,4.34+j*.18,0,1.91,.08,1.29,IRON)
    m.loft([(5.11,.71,0,1.62,1.18),(5.76,.71,0,.24,.25)],8,PAINT)
    m.loft([(3.19,-1.95,-1.1,.49,.49),(6.21,-1.95,-1.1,.29,.29)],10,SLATE)
    for y,r in ((4.02,.52),(5.18,.46),(5.88,.41),(6.16,.47)):
        m.loft([(y,-1.95,-1.1,r,r),(y+.13,-1.95,-1.1,r,r)],10,BRONZE)
    for j in range(3):
        m.box(-.8,-.26,2.37+.25*j,1.62,.83-.18*j,.28,SLATE)
    for x in (.39,1,1.61):
        m.box(x,.93,2.28,.09,1.11,.12,OAK)
    for h in (.89,1.44,1.98):
        m.box(1,h,2.28,1.37,.087,.11,OAK)
    for j in range(4):
        x = 1.44+j*.36
        for k in range(4-j):
            spar(m,(x+.14*k,.13+.27*k,2.16),(x+.14*k,.13+.27*k,2.72),.158,OAK,7)
    yield


def support(m,key):
    if key=="splitter-gate":
        for x in (-2.8,0,2.8):
            course(m,x,0,1.07,2.12)
            for y in (.68,1.67,3.8):
                m.box(x,y,0,.62,.17,1.89,IRON)
        for x in (-1.4,1.4):
            for j in range(5):
                m.box(x-.92+j*.46,.28,.27,.09,1.88 if x<0 else 3.27,.07,PAINT)
        yield
    elif key=="ore-hopper":
        for side in (-1,1):
            course(m,side*.91,0,.94,2.24)
            for z in (-.97,.97):
                m.box(side*.97,2.32,z,.29,.22,.28,PAINT)
        for j in range(8):
            a = j*pi/4
            spar(m,(.37*cos(a),.69,.37*sin(a)),(1.21*cos(a),2.27,1.21*sin(a)),.051,IRON,5)
        m.box(0,.16,0,.57,.54,.56,PAINT)
        yield
    elif key=="pump-wheel":
        course(m,0,0,1.83,1.36)
        for z in (-.55,.55):
            for x in (-.86,.86):
                spar(m,(x,.35,z),(0,1.91,z),.095,OAK,5)
        yield
    elif key=="sample-bench":
        for x in (-.91,.91):
            m.box(x,-.28,0,.44,.62,.98,SLATE)
            m.box(x,.32,0,.36,.12,.87,IRON)
        for j in range(4):
            x = -.39+j*.27
            m.loft([(.04,x,0,.101,.11),(.52,x,0,.102,.11),(.61,x,0,.055,.051)],7,PAINT)
        yield
    elif key=="haul-beacon":
        course(m,0,0,1.59,1.61)
        for y,r in ((.45,.71),(1.96,.53),(3.41,.49)):
            m.loft([(y,0,0,r,r),(y+.13,0,0,r,r)],6,PAINT)
        yield
