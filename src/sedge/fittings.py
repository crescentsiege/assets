"""Build the working ferry kit in progressively removable structural layers."""
from math import sin,cos,pi
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reach'))
from shapes import Surface,export,PACKAGE

OAK,IRON,ROPE,BRONZE,PAINT,SLATE=range(6)
class Shipyard(Surface):
    @staticmethod
    def map_uv(mat,u,v):
        return ((mat%3+.022+.956*u)/3,(mat//3+.018+.964*v)/2)

def atlas(path):
    canvas=Image.new('RGB',(512,512));rng=np.random.default_rng(863)
    for k,base in enumerate(((126,90,57),(77,89,89),(167,143,96),(174,125,62),(53,110,108),(106,108,99))):
        y,x=np.mgrid[:256,:171];u=x/170;v=y/255
        if k==OAK:shade=1+.16*np.cos(24*u+2*np.sin(v*6))+.08*np.cos(85*u+3*np.sin(v*9))-.18*np.exp(-((v-.92)/.085)**2)
        elif k==ROPE:shade=.90+.17*np.cos(37*u+72*v)+.09*np.cos(33*u-11*v)
        elif k in (BRONZE,IRON):shade=.84+.30*np.exp(-((u-.28)/.18)**2)+.14*np.cos(6*u)-.11*v+.15*(v<.038)
        else:shade=.94+.08*np.sin(5*u+4*v)+.06*np.cos(13*v-4*u)
        im=Image.fromarray(np.uint8(np.clip(np.array(base)*(shade+rng.normal(0,.02,u.shape))[...,None],0,255)));d=ImageDraw.Draw(im)
        for _ in range(80):
            a,b=rng.integers([0,0],[171,256]);n=int(rng.integers(2,16))
            d.line((a,b,a+1,b+n),fill=tuple((np.array(base)*rng.uniform(.66,1.19)).astype(int)))
        canvas.paste(im,(k%3*171,k//3*256))
    canvas.save(path)

def spar(m,a,b,r,mat,sides=8):
    a,b=np.array(a),np.array(b);axis=b-a;axis=axis/np.linalg.norm(axis)
    perp=np.cross(axis,[0,1,0] if abs(axis[1])<.8 else [1,0,0]);perp/=np.linalg.norm(perp)
    q=np.cross(axis,perp)
    ring=[r*(perp*cos(2*pi*i/sides)+q*sin(2*pi*i/sides)) for i in range(sides)]
    for i,d in enumerate(ring):
        e=ring[(i+1)%sides]
        m.simple_face([a+d,a+e,b+e,b+d],mat)
    for j in range(1,sides-1):
        m.simple_face([a+ring[0],a+ring[j+1],a+ring[j]],mat)
        m.simple_face([b+ring[0],b+ring[j],b+ring[j+1]],mat)

def hull(m):
    # A flat-bottomed river punt. The cross sections narrow and lift at each end.
    sections=[(-3.4,.29,.39),(-2.6,.99,.15),(-1.4,1.14,.04),(1.4,1.14,.04),(2.6,.99,.15),(3.4,.29,.39)]
    for (a,w,h),(b,v,k) in zip(sections,sections[1:]):
        for side in (-1,1):
            m.face([(side*w*.76,h,a),(side*v*.76,k,b),(side*v,k+.67,b),(side*w,h+.67,a)],OAK)
            m.face([(side*w,h+.67,a),(side*v,k+.67,b),(side*v*.94,k+.67,b),(side*w*.94,h+.67,a)],BRONZE)
        m.face([(-w*.85,h+.17,a),(w*.85,h+.17,a),(v*.85,k+.17,b),(-v*.85,k+.17,b)],OAK)
    for z,w,h in (sections[0],sections[-1]):m.box(0,h,z,2*w,.69,.09,PAINT)
    for z in (-1.9,0,1.9):m.box(0,.50,z,1.98,.12,.32,OAK)
    yield
    for side in (-1,1):
        for (a,w,h),(b,v,k) in zip(sections,sections[1:]):
            spar(m,(side*w,h+.62,a),(side*v,k+.62,b),.065,PAINT)
        for z in (-2,-1,0,1,2):m.box(side*1.05,.17,z,.09,.53,.11,OAK)
    yield
    for z in np.arange(-2.4,2.5,.35):m.box(0,.195,z,1.58,.03,.038,IRON)
    spar(m,(-.85,.75,-1.9),(.8,.86,2.5),.048,OAK)
    m.box(.76,.80,2.40,.18,.09,.64,PAINT)
    yield

def pier(m):
    for x in (-1.22,1.22):
        m.box(x,.65,0,.22,.22,5.15,OAK)
        for z in (-2.15,0,2.15):m.loft([(-1.05,x,z,.14,.14),(1.17,x,z,.18,.18)],8,OAK)
    m.box(0,.87,0,2.65,.12,5.13,OAK)
    yield
    for z in np.linspace(-2.44,2.44,18):m.box(0,.994,z,2.75,.065,.25,OAK)
    for z in (-2.12,0,2.12):m.loft([(1.12,-1.22,z,.165,.165),(1.82,-1.22,z,.15,.15)],8,OAK)
    yield
    spar(m,(-1.22,1.70,-2.15),(-1.22,1.70,2.15),.042,ROPE)
    for x in (-1.12,1.12):
        for z in np.linspace(-2.44,2.44,12):m.box(x,1.06,z,.042,.012,.05,IRON)
    yield

def winch(m):
    m.box(0,0,0,1.5,.24,1.23,SLATE)
    m.loft([(.2,0,0,.43,.43),(.38,0,0,.5,.5),(.49,0,0,.31,.31),(1.12,0,0,.32,.32),(1.25,0,0,.50,.50)],16,OAK)
    yield
    for y in (.44,.52,.61,.70,.79,.88,.97):m.loft([(y,0,0,.35,.35),(y+.055,0,0,.38,.38)],12,ROPE)
    for a in range(3):
        k=pi*a/3;spar(m,(-cos(k),1.16,-sin(k)),(cos(k),1.16,sin(k)),.06,OAK)
    yield
    m.loft([(1.25,0,0,.28,.28),(1.34,0,0,.21,.21)],12,BRONZE)
    yield

def bollard(m):
    for x in (-.30,.30):
        m.loft([(0,x,0,.20,.22),(.7,x,0,.14,.16),(.88,x,0,.22,.23)],10,OAK)
    m.box(0,.59,0,1.18,.15,.22,IRON)
    yield
    for x in (-.3,.3):
        for y in (.31,.38,.45):m.loft([(y,x,0,.18,.18),(y+.05,x,0,.19,.19)],8,ROPE)
    yield
    spar(m,(-.30,.48,.18),(.30,.57,.18),.036,ROPE)
    yield

def gauge(m):
    m.box(0,0,0,.97,.34,.67,SLATE);m.box(0,.25,0,.37,3.1,.28,OAK)
    m.box(0,.49,.15,.30,2.67,.05,PAINT)
    yield
    for i in range(16):m.box(-.045 if i%4 else 0,.63+.155*i,.186,.12 if i%4 else .27,.032,.028,BRONZE)
    m.loft([(3.3,0,0,.27,.20),(3.47,0,0,.12,.09)],8,BRONZE)
    yield
    for y in (.52,1.71,3.13):m.box(0,y,-.018,.41,.07,.34,IRON)
    yield

def bell(m):
    for x in (-.81,.81):
        m.box(x,0,0,.31,.27,.45,SLATE);m.box(x,.2,0,.18,2.7,.24,OAK)
    m.box(0,2.76,0,2.05,.22,.31,OAK)
    m.loft([(1.65,0,0,.40,.40),(1.77,0,0,.36,.36),(2.14,0,0,.23,.23),(2.32,0,0,.12,.12)],16,BRONZE)
    yield
    spar(m,(0,2.3,0),(0,2.77,0),.035,IRON)
    for x in (-.81,.81):spar(m,(x,2.19,0),(x*.40,2.77,0),.063,OAK)
    m.loft([(1.52,0,0,.09,.09),(1.68,0,0,.13,.13)],8,IRON)
    yield
    spar(m,(.32,2.25,0),(.51,.86,.16),.026,ROPE);m.box(.51,.80,.16,.105,.16,.09,OAK)
    yield

KIT={'rope-punt':(hull,(1.98,.70,6.46)),'pile-landing':(pier,(2.63,1.05,5.10)),
     'tow-capstan':(winch,(1.5,1.27,1.23)),'mooring-bitts':(bollard,(1.04,.88,.42)),
     'last-gauge':(gauge,(.54,3.37,.36)),'passage-bell':(bell,(1.95,2.9,.32))}
def build():
    folder=PACKAGE/'obj/blocking/sedge';folder.mkdir(exist_ok=True,parents=True);atlas(folder/'shipwright.png')
    for name,(builder,(w,h,d)) in KIT.items():
        def collide(m):
            if name=='passage-bell':
                for x in (-.81,.81):m.box(x,0,0,.3,2.9,.36,OAK)
                m.box(0,1.5,0,.72,.9,.72,OAK)
            else:m.box(0,0,0,w,h,d,OAK)
        export('sedge',name,builder,collide,texture='obj/blocking/sedge/shipwright.ktx2',mesh=Shipyard(),always_lods=True)
if __name__=='__main__':build()
