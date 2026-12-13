"""Waxed posts, copper wick cages and split-reed shelters for the three pools."""
import math,sys
from mire import P,ROOT
sys.path.insert(0,str(ROOT/'src/sedge'))
from fittings import Shipyard,export,atlas,spar,OAK,IRON,ROPE,BRONZE,PAINT,SLATE
from PIL import Image, ImageDraw
import boarding, footings
import numpy as np
SIZES={'reedwright-house':(6,5,5),'leaning-lamphouse':(4.6,9,4.4),'lamp-post':(1.4,4,1.2),
       'boardwalk':(3.2,.93,5),'wick-frame':(2,1.8,.8),'medicine-rack':(2.3,1.6,1.2),
       'shade-cradle':(1.7,1.7,1.3),'island-waymark':(1.2,2.2,.65)}
def lantern(m,x,y,z,r):
    m.loft([(y,x,z,r*.68,r*.68),(y+.12,x,z,r,r),(y+r*1.38,x,z,r*.87,r*.87),(y+r*1.7,x,z,r*.47,r*.47)],8,BRONZE)
    m.loft([(y+r*.24,x,z,r*1.018,r*1.018),(y+r*1.17,x,z,r*.93,r*.93)],8,PAINT)
    for s in (-1,1):m.box(x+s*r*.69,y,z+r*.70,.06,r*1.5,.06,IRON)
def lamp_house(m):
    sides=12
    def rim(y,r,h,mat):
        m.loft([(y,.52,0,r,r),(y+h,.52,0,r,r)],sides,mat)
    def tower_point(y,r,angle):
        return (.10*min(5.2,y)+r*math.cos(angle),y,r*math.sin(angle))
    # Give each bay its own UV rectangle. The woven courses and tracery keep
    # their scale on every side of the tower.
    for i in range(8):
        a,b=2*math.pi*i/8,2*math.pi*(i+1)/8
        for lo,hi,r0,r1 in ((-.25,2.85,2.2,1.85),(2.85,5.28,1.85,1.54)):
            m.simple_face([tower_point(lo,r0,b),tower_point(lo,r0,a),
                           tower_point(hi,r1,a),tower_point(hi,r1,b)],ROPE)
        m.simple_face([tower_point(5.72,1.21,b),tower_point(5.72,1.21,a),
                       tower_point(7.24,1.21,a),tower_point(7.24,1.21,b)],PAINT)
    # Broad flared reed eaves below the round lantern, then a hammered dome.
    m.loft([(5.20,.52,0,2.38,2.38),(5.38,.52,0,2.31,2.31),(5.78,.52,0,1.23,1.23)],sides,SLATE)
    m.loft([(7.23,.52,0,1.48,1.48),(7.40,.52,0,1.42,1.42),
            (7.62,.52,0,1.24,1.24),(7.88,.52,0,.91,.91),
            (8.09,.52,0,.49,.49),(8.23,.52,0,.11,.11)],16,BRONZE)
    rim(5.66,1.29,.14,OAK);rim(7.20,1.45,.12,BRONZE)
    yield
    for i in range(8):
        a=2*math.pi*i/8
        spar(m,tower_point(-.16,2.23,a),tower_point(5.3,1.60,a),.12,OAK,6)
        spar(m,tower_point(5.7,1.22,a),tower_point(7.28,1.22,a),.065,BRONZE,6)
    for y,r in ((.43,2.15),(2.85,1.93),(5.08,1.64)):
        m.loft([(y,.10*y,0,r,r),(y+.12,.10*y,0,r,r)],8,OAK)
    m.loft([(8.16,.52,0,.10,.10),(8.32,.52,0,.19,.19),(8.48,.52,0,.10,.10),
            (8.95,.52,0,.018,.018)],10,BRONZE)
    yield

def house_atlas(base,path):
    canvas=base.copy()
    y,x=np.mgrid[:256,:171];rng=np.random.default_rng(6150)
    def tile(k,rgb):
        canvas.paste(Image.fromarray(np.uint8(np.clip(rgb,0,255))),(k%3*171,k//3*256))
    row=y//7;warp=(x+3*np.sin(y/65))%23
    cane=np.cos((y%7)/7*2*np.pi)
    light=.84+.23*cane-.18*(warp<3)+.08*np.sin(x/51)+rng.normal(0,.022,x.shape)
    over=(warp<4)&((row+(x//23))%2==0)
    light=np.where(over,1.08-.17*(warp/4),light)
    tile(ROPE,np.array([146,102,57])*light[...,None])
    u=x/170;v=y/255
    seams=np.minimum(x%42,42-x%42)
    copper=np.array([165,93,54])*(1+.10*np.cos(x/31)-.24*(seams<2)+.18*(seams<1))[...,None]
    patina=np.clip((np.sin(x/19+y/39)+np.cos(y/35)-.9)*.36,0,.55)[...,None]
    tile(BRONZE,copper*(1-patina)+np.array([81,120,107])*patina)
    glass=(.84+.24*np.exp(-((u-.5)/.34)**2-((v-.62)/.40)**2))[...,None]*np.array([255,195,87])
    diamond=np.minimum(abs((u*2.6+v*2.1)%1-.5),abs((u*2.6-v*2.1)%1-.5))
    lead=(diamond<.065)|(u<.065)|(u>.935)|(v<.045)|(v>.96)
    tile(PAINT,np.where(lead[...,None],np.array([105,64,33])*(.8+.2*np.cos(x/5))[...,None],glass))
    footings.age(canvas,house=True).save(path)

def pieces(m,k):
    if k=='reedwright-house':
        m.box(0,0,0,5.6,2.5,4.5,ROPE)
        yield from footings.cottage(m)
        for x in (-2.8,0,2.8):m.box(x,0,2.27,.18,2.6,.17,OAK)
        m.box(-.75,0,2.32,1.15,2.08,.14,OAK);m.box(1.53,1.1,2.34,.87,.78,.12,PAINT)
        m.box(-.75,2.09,2.75,1.62,.12,1.12,SLATE);yield
    elif k=='leaning-lamphouse':
        yield from lamp_house(m)
    elif k=='boardwalk':
        for x in (-1.18,1.18):m.box(x,-.67,0,.19,.58,5,OAK)
        boarding.boards(m,OAK,SLATE)
        yield
        for z in (-2.1,2.1):m.box(-1.49,-1.2,z,.17,2.12,.18,OAK)
        spar(m,(-1.49,.75,-2.2),(-1.49,.75,2.2),.042,ROPE);yield
    elif k in ('lamp-post','island-waymark'):
        h=2.08 if k=='island-waymark' else 3.75
        m.loft([(-.3,0,0,.26,.23),(.5,0,0,.20,.19),(h,.12,0,.11,.13)],8,OAK)
        if k=='lamp-post':m.box(.46,h-.08,0,1.14,.13,.15,OAK);lantern(m,.85,h-.93,0,.39)
        else:m.box(0,h-.54,0,1.14,.32,.13,PAINT)
        yield
        for y in (.7,.8,1.35):m.loft([(y,.04,0,.22,.22),(y+.05,.04,0,.22,.22)],8,BRONZE)
        yield
    else:
        w,h,d=SIZES[k]
        for x in (-w*.40,w*.40):
            for z in (-d*.34,d*.34):m.box(x,-.18,z,.14,h,.14,OAK)
        m.box(0,.70,0,w,.15,d,OAK);yield
        if k=='wick-frame':
            m.box(0,1.65,0,w,.13,.23,OAK)
            for x in (-.65,-.37,0,.35,.63):spar(m,(x,.78,0),(x+.07,1.65,0),.038,ROPE)
        elif k=='shade-cradle':lantern(m,0,.84,0,.46)
        else:
            for x in (-.66,0,.68):m.loft([(.85,x,0,.20,.19),(1.22,x,0,.17,.18),(1.39,x,0,.10,.08)],8,SLATE)
        yield
def fitted(m,k):
    from wickwork import station
    yield from pieces(m,k)
    yield from station(m,k,lantern)
    if k=="leaning-lamphouse":
        yield from footings.keeper(m)


def build():
    folder=P/'obj/blocking/fen';folder.mkdir(exist_ok=True,parents=True);tex=folder/'reedwork.png';atlas(tex)
    im=Image.open(tex);pen=ImageDraw.Draw(im);rng=np.random.default_rng(990)
    for y in range(256,512):
        g=1-.48*abs((y-360)/160);pen.line((171,y,340,y),fill=(int(243*g),int(190*g),int(93*g)))
        pen.line((342,y,511,y),fill=(96+(y%19)//2,94+(y%17)//2,65))
    for i in range(340,512,3):
        for j in (0,1):pen.line((i,256+j*127,min(511,i+int(rng.integers(1,9))),381+j*127),fill=(132,127,85))
    # Lengthwise board grain and fine split cane stay quiet across repeated modules.
    for k,base in ((OAK,(97,82,63)),(ROPE,(128,119,77))):
        y,x=np.mgrid[:256,:171];fibre=.024*np.cos(x*.49+.5*np.sin(y/40))+.024*np.cos(x*.13)
        value=.98+fibre-.12*np.exp(-((x-4)/2.2)**2)+rng.normal(0,.015,x.shape)
        patch=Image.fromarray(np.uint8((np.array(base)*value[...,None]).clip(0,255)))
        strokes=ImageDraw.Draw(patch)
        for j in range(80):
            cx,cy=rng.integers([0,0],[171,256]);length=int(rng.integers(3,34))
            strokes.line((cx,cy,cx+1,cy+length),fill=tuple(np.uint8(np.array(base)*rng.uniform(.82,1.15))))
        im.paste(patch,(k%3*171,k//3*256))
    im.save(tex)
    footings.age(im).save(folder/'thatch.png')
    boarding.paint(im,folder/'deck.png')
    house_atlas(im,folder/'lamp-house.png')
    for k,(w,h,d) in SIZES.items():
        export('fen',k,lambda m:fitted(m,k),lambda m:m.box(0,-.17 if k!='boardwalk' else -.10,0,w,h+.17 if k!='boardwalk' else .13,d,0),'obj/blocking/fen/'+{'boardwalk':'deck','leaning-lamphouse':'lamp-house','reedwright-house':'thatch'}.get(k,'reedwork')+'.ktx2',Shipyard(),always_lods=True)
if __name__=='__main__':build()
