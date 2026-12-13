"""Reed courses, ironstone foundations and the leaning keeper's entry."""
from math import sin, cos, pi
import numpy as np
from PIL import Image

from fittings import OAK, IRON, SLATE, ROPE, PAINT, BRONZE, spar


def age(image,house=False):
    canvas = image.resize((1024,1024),Image.Resampling.BICUBIC)
    rng = np.random.default_rng(990)
    y,x = np.mgrid[:512,:342]
    u,v = x/341,y/511

    def noise(w,h):
        a = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(a.resize((342,512),Image.Resampling.BICUBIC))/127.5-1

    for mat in (OAK,IRON,ROPE,SLATE):
        a,b = mat%3*341,mat//3*512
        patina = .58*noise(14,6)+.28*noise(67,33)+.24*noise(126,144)
        drip = noise(51,4)+noise(94,7)*.66
        grain = 14*noise(208,222)+12*noise(21,18)+9*noise(8,7)
        if mat==OAK:
            grain += 16*noise(84,7)+14*noise(22,9)
            seam = x%54
            grain -= 44*(seam<4)-23*(seam==5)
            rgb = [97,62,43]+grain[...,None]
        elif mat==IRON:
            grain += 21*noise(14,67)+15*noise(47,74)
            grain += 23*(v<.15)-33*(v>.81)
            rgb = [100,97,87]+grain[...,None]
        elif mat==SLATE:
            # Bundled ends cast a short shadow over the next course.
            line = (y+.83*drip+8*patina)%84
            grain += 24*noise(177,8)+18*noise(79,14)+10*noise(52,6)
            grain += 24*np.exp(-((line-72)/7)**2)-56*np.exp(-(line/13)**2)
            rgb = [137,115,68]+grain[...,None]
        elif house:
            rgb = np.array(canvas.crop((a,b,a+342,b+512))).astype(float)
            rgb += (.65*grain)[...,None]
        else:
            cane = np.cos(y*pi/5+noise(4,13))
            grain += 19*cane+9*noise(15,84)+12*noise(77,6)
            grain -= 31*((x+4*np.sin(v*9))%28<4)
            rgb = [169,133,83]+grain[...,None]
        rain = np.clip(.24*drip+.16*patina+1.1-3.4*v,0,1)
        moss = np.clip(.65*patina+.14*drip+2.4*v-1.64,0,1)
        if mat==SLATE:
            moss = np.clip(.81*patina+.21*drip+.02,0,1)
        rgb += moss[...,None]*[-69,-34,-37]-rain[...,None]*[57,51,43]
        canvas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(a,b))
    return canvas


def cottage(m):
    # Reed thatch projects beyond both gables and over the rack of tools.
    for side in (-1,1):
        def corner(x,y,z):
            return (x*side,y,z*side)
        m.simple_face([corner(-3.34,2.42,2.81),corner(3.34,2.42,2.81),
                       corner(2.13,4.38,.14),corner(-2.13,4.38,.14)],SLATE)
        m.simple_face([corner(3.34,2.42,2.81),corner(3.34,2.42,-2.81),
                       corner(2.13,4.38,-.14),corner(2.13,4.38,.14)],SLATE)
        m.box(0,2.28,2.77*side,6.71,.17,.16,OAK)
        m.box(3.26*side,2.28,0,.17,.17,5.41,OAK)
        for x in (-2.74,-1.55,.15,2.73):
            m.box(x,.04,side*2.26,.19,2.41,.2,OAK)
            spar(m,(x,1.72,side*2.26),(x,2.41,side*2.74),.076,OAK,5)
        for i in range(2):
            y = -.42+.53*i
            for j in range(7+i):
                w = (5.97-.19*i)/(7+i)
                m.box((j-3-i*.5)*w,y,side*(2.33-.075*i),w-.02,.526,.31,IRON)
            for j in range(6+i):
                d = (4.39-.1*i)/(6+i)
                m.box(side*(2.84-.082*i),y,(j-2.5-i*.5)*d,.26,.526,d-.02,IRON)
    m.box(0,4.32,0,4.75,.23,.36,OAK)
    m.box(0,2.11,2.33,5.86,.18,.19,OAK)
    for x in (1.05,1.53,2.01):
        m.box(x,1.04,2.41,.069,.92,.12,OAK)
    for y in (1.03,1.47,1.9):
        m.box(1.53,y,2.41,1.09,.067,.13,OAK)
    for j in range(3):
        m.box(-.75,-.34,2.53+.29*j,1.58-.1*j,.95-.21*j,.34,IRON)
    for x in (-1.37,-.12):
        m.box(x,.53,2.43,.13,1.66,.17,OAK)
    for h in (.81,1.83):
        m.box(-.75,h,2.41,1.11,.095,.07,BRONZE)
    # Split reed stacks and bound tubs beside the door.
    for x,z in ((-2.04,2.62),(2.55,2.57)):
        m.loft([(-.22,x,z,.27,.27),(.48,x,z,.36,.36),(.89,x,z,.29,.29)],9,OAK)
        for h in (.14,.67):
            m.loft([(h,x,z,.35,.35),(h+.076,x,z,.35,.35)],9,IRON)
        for j in range(6):
            a = 2*pi*j/6
            spar(m,(x,.78,z),(x+.29*cos(a),1.29+.42*sin(4*a),z+.23*sin(a)),.043,ROPE,4)
    yield


def keeper(m):
    # Two staggered courses around the octagonal woven tower.
    for k in range(2):
        radius = 2.36-.12*k
        for i in range(16):
            a = 2*pi*(i+.5*k)/16
            b = a+pi/8-.012
            y = -.61+.58*k
            def ring(t,r,h):
                return (.1*h+r*cos(t),h,r*sin(t))
            def block(t):
                return [ring(t,radius-.42,y),ring(t,radius,y),
                        ring(t,radius,y+.56),ring(t,radius-.42,y+.56)]
            p,q = block(a),block(b)
            m.simple_face([q[1],p[1],p[2],q[2]],IRON)
            m.simple_face([q[2],p[2],p[3],q[3]],IRON)
            m.simple_face(p[::-1],IRON)
            m.simple_face(q,IRON)
    angle = 7*pi/8
    def point(x,y,d):
        return (d*cos(angle)+x*sin(angle),y,d*sin(angle)-x*cos(angle))
    def beam(x,y,d,w,h,t,mat):
        start = len(m.positions)
        m.box(x,y,d,w,h,t,mat)
        for j in range(start,len(m.positions)):
            m.positions[j] = point(*m.positions[j])
            m.normals[j] = point(*m.normals[j])
    for i in range(3):
        beam(0,-.46,2.37+.24*i,1.66-.13*i,1.05-.22*i,.29,IRON)
    beam(0,.52,2.04,1.25,1.87,.14,OAK)
    for side in (-1,1):
        beam(.68*side,.48,2.12,.16,2.03,.25,OAK)
        spar(m,point(.68*side,1.88,2.13),point(.68*side,2.37,2.61),.082,BRONZE,5)
    for y in (.82,1.91):
        beam(0,y,2.13,1.17,.087,.066,BRONZE)
    beam(-.38,1.27,2.18,.16,.19,.13,BRONZE)
    beam(0,2.33,2.22,1.89,.18,1.04,SLATE)
    beam(0,2.46,2.26,2.01,.091,1.12,BRONZE)
    yield
