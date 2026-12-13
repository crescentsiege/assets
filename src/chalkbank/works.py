"""Wharf tackle, lime-burning furniture and the survey line above the cut."""
from math import pi,sin,cos
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
from basin import ROOT,P
import scarp
sys.path.insert(0,str(ROOT/'src/sedge'))
from fittings import Shipyard,export,spar,atlas,OAK,IRON,ROPE,BRONZE,PAINT,SLATE

SIZES={'wharf-crane':(3.1,5.8,2.5),'weigh-table':(2.6,1.6,1.35),'lime-kiln':(6.7,6.2,6.7),
       'chalk-bench':(33,35,38),'datum-stone':(1.04,2.4,.76),'spoil-sledge':(2.3,1.1,3.35),
       'rake-rack':(2.55,2.2,1.05),'bench-beacon':(1.8,5,1.8)}
def stages(m,name):
    if name=='lime-kiln':
        # Curved courses break around the firing mouth, with a hollow flue above.
        for i in range(14):
            a=2*pi*i/14;b=a+2*pi/14
            low=2 if i in (0,13) else -.45
            def edge(r,y,k):return (r*sin(k),y,r*cos(k))
            m.face([edge(3.4,low,a),edge(3.4,low,b),edge(2,5.5,b),edge(2,5.5,a)],SLATE)
            m.face([edge(2,5.5,a),edge(2,5.5,b),edge(1.5,5.5,b),edge(1.5,5.5,a)],SLATE)
            m.face([edge(1.5,5.5,a),edge(1.5,5.5,b),edge(1.3,2,b),edge(1.3,2,a)],IRON)
        m.box(0,-.3,2,2.8,2.4,.35,IRON);yield
        for x in (-1.35,1.35):m.box(x,-.35,3.04,.64,2.65,.68,SLATE)
        m.box(0,2.12,3.04,3.25,.46,.77,SLATE);yield
        for i in range(11):
            a=i*2*pi/11;m.box(2*sin(a),5.43,2*cos(a),.72,.28+.10*(i%2),.58,SLATE)
        yield
    elif name in ('datum-stone','bench-beacon'):
        w,h,d=SIZES[name];m.box(0,-.35,0,w,.6,d,SLATE)
        m.loft([(.12,0,0,w*.43,d*.42),(h*.76,0,0,w*.30,d*.29),(h,0,0,w*.19,d*.18)],8,OAK if name=='bench-beacon' else SLATE);yield
        m.box(0,h*.28,d*.31,w*.41,h*.59,.08,PAINT)
        for j in range(7):m.box(-.04,h*(.33+j*.073),d*.36,w*(.24 if j%3 else .41),.035,.08,BRONZE)
        yield
        if name=='bench-beacon':
            for s in (-1,1):spar(m,(0,h*.78,0),(s*1.65,h+.55,0),.075,IRON)
            m.box(0,h-.12,0,2.8,.26,.25,PAINT)
        else:m.loft([(h-.09,0,0,w*.26,d*.25),(h+.12,0,0,w*.14,d*.12)],8,BRONZE)
        yield
    elif name=='wharf-crane':
        m.box(0,-.4,0,3.1,.74,2.6,SLATE)
        m.box(0,.33,0,.51,5.35,.54,OAK);spar(m,(0,4,0),(3.2,5.9,0),.18,OAK);yield
        spar(m,(0,2.2,0),(2.65,5.60,0),.13,OAK)
        for side in (-1,1):spar(m,(side*1.34,.32,0),(0,2.8,0),.14,OAK)
        yield
        spar(m,(3.10,5.80,0),(3.10,2.55,0),.046,ROPE)
        m.loft([(2.25,3.1,0,.31,.33),(2.55,3.1,0,.22,.22)],8,BRONZE);yield
    elif name=='spoil-sledge':
        for x in (-.84,.84):m.box(x,-.04,0,.18,.24,3.35,OAK)
        m.box(0,.20,0,2.3,.24,3.1,OAK);yield
        for x in (-1.04,1.04):m.box(x,.41,0,.14,.43,3.1,PAINT)
        yield
        for x,z in ((-.43,-.43),(.32,.35),(0,-.78)):m.loft([(.43,x,z,.50,.55),(.9,x,z,.37,.39),(1.07,x,z,.18,.24)],7,SLATE)
        yield
    else:
        rack=name=='rake-rack';h=1.7 if rack else .89
        for x in (-1.02,1.02):
            for z in (-.46,.46):m.box(x,-.16,z,.16,h+.16,.17,OAK)
        m.box(0,h,0,2.55,.16,.34 if rack else 1.32,OAK);yield
        if rack:
            for x in (-.79,-.19,.47,.88):
                spar(m,(x+.19,.1,-.2),(x,2.22,.17),.038,OAK);m.box(x+.18,.06,-.18,.27,.16,.08,IRON)
        else:
            for x in (-.62,0,.67):m.loft([(1.06,x,0,.23,.22),(1.35,x,0,.24,.23),(1.54,x,0,.12,.12)],8,BRONZE)
        yield
        m.box(0,h*.37,0,2.36,.12,.16,PAINT);yield
def bench(mesh):
    # Three working floors, each cut back far enough to show the top
    # of the shelf. The radial splits carry up through successive lifts.
    rng = np.random.default_rng(5381)
    outline = [(-15,-11),(-12,-17),(-1,-19),(11,-16),(16,-8),
               (15,9),(7,17),(-3,19),(-13,14),(-17,4)]
    rim = np.array(outline)
    points = []
    for i,a in enumerate(rim):
        b = rim[(i+1)%len(rim)]
        for t in (0,.31,.67):
            x,z = a+(b-a)*t
            points.append((x,z,rng.uniform(-.22,.38)))

    def ring(scale,h,offset):
        return [(scale*x+offset*x/17,h+.46*sin(i*.53)+x*.045+dent,scale*z+offset*z/19)
                for i,(x,z,dent) in enumerate(points)]

    previous = ring(1,-4,0)
    for level,(scale,h) in enumerate(((.97,13),(.76,13.15),(.75,24),(.52,24.2),(.50,34))):
        current = ring(scale,h,0)
        for k in range(len(points)):
            j = (k+1)%len(points)
            a,b,c,d = np.array([previous[j],previous[k],current[k],current[j]])
            if level%2:
                mesh.facet([a,b,c,d],scarp.MARL,rng.random(2))
                continue
            outward = ((a+b)*.5)*[1,0,1]
            outward /= np.linalg.norm(outward)
            shift = rng.uniform(-.13,.14)
            # A saw-cut joint between adjacent blocks, with the lower
            # edge of the stone projecting over a dark line of flint.
            for i in range(3):
                f,g = i/3,(i+1)/3
                start,end = a+f*(d-a),b+f*(c-b)
                top,far = a+g*(d-a),b+g*(c-b)
                step = (.27+shift)*outward
                left = start+.12*(end-start)+step
                right = end-.12*(end-start)+step
                lip = top+.08*(far-top)+step*1.8
                tip = far-.08*(far-top)+step*1.8
                uv = rng.random(2)
                mesh.facet([start,left,lip,top],scarp.MARL,uv)
                mesh.facet([left,right,tip,lip],scarp.CHALK,uv)
                mesh.facet([right,end,far,tip],scarp.MARL,uv)
                mesh.facet([lip,tip,far,top],scarp.MARL,uv)
                mesh.facet([start,end,right,left],scarp.SHADE,uv)
        previous = current
    mesh.facet(previous[::-1],scarp.MARL,rng.random(2))
    yield
    for x,z,r,h in ((-10,-18,6,8),(5,-20,5,6),(14,12,6,9)):
        mesh.loft([(-3,x,z,r*1.3,r),(1,x,z,r,r*.83),(h,x+.5,z-.8,r*.10,r*.15)],7,scarp.MARL)
    yield


class Bedding(Shipyard):
    map_uv=staticmethod(lambda material,u,v:(u,v))

def chalk_texture(path):
    y,x=np.mgrid[:256,:256];rng=np.random.default_rng(631);u=x/255;v=y/255
    shift=.014*np.sin(6*u)+.009*np.sin(16*u)
    shade=.95+.046*np.cos(13*v)+rng.normal(0,.035,x.shape)
    for at,width,strength in ((.22,.010,.15),(.51,.005,.26),(.56,.021,.08),(.79,.008,.20)):
        shade-=strength*np.exp(-((v-at-shift)/width)**2)
    im=Image.fromarray(np.uint8(np.clip(shade[...,None]*[192,185,169],0,255)))
    d=ImageDraw.Draw(im)
    for i in range(47):
        xx=int(rng.integers(0,256));yy=int(rng.integers(8,238));length=int(rng.integers(3,12))
        d.line((xx,yy,xx-2,yy+length,xx-1,yy+length+2),fill=(121,118,109))
    im.save(path)

def dressed(m,name):
    from stations import gear
    yield from stages(m,name)
    yield from gear(m,name)


def build():
    folder=P/'obj/blocking/chalkbank';folder.mkdir(parents=True,exist_ok=True)
    tex=folder/'cut-yard.png';atlas(tex)
    im=Image.open(tex);draw=ImageDraw.Draw(im);rng=np.random.default_rng(192)
    draw.rectangle((342,256,511,511),fill='#807967')
    for j in range(11):
        for i in range(-1,5):
            x=342+i*46+(j%2)*22;y=256+j*25
            if x+43<342:continue
            k=int(rng.integers(-14,14));c=tuple(v+k for v in (177,171,148))
            draw.rounded_rectangle((max(342,x+1),y+1,max(343,x+44),y+23),radius=4,fill=c)
            draw.line((max(342,x+4),y+3,max(343,x+38),y+2),fill=tuple(v+15 for v in c),width=2)
    # Iron stains wash down from the upper band. The lower courses
    # darken where water rebounds from the ash and gravel at the door.
    v,u=np.mgrid[0:1:256j,0:1:170j]
    rates=Image.fromarray(rng.integers(0,256,(13,71),dtype=np.uint8))
    rain=np.asarray(rates.resize((170,256),Image.Resampling.BICUBIC))/255
    pool=np.clip(3*(v+.16*rain-.77),0,1)
    soot=np.clip(5*(.31-v+.18*rain),0,1)
    stone=np.asarray(im.crop((342,256,512,512)),dtype=float)
    stone*=1-(.29*pool+.14*rain+.28*soot)[...,None]
    stone+=np.clip(3*(pool+rain-1.51),0,1)[...,None]*[-27,-8,-29]
    stone+=np.clip(2*(rain-.59),0,1)[...,None]*[8,-7,-19]
    im.paste(Image.fromarray(np.uint8(stone.clip(0,255))),(342,256))
    im.save(tex)
    for name,(w,h,d) in SIZES.items():
        if name=='chalk-bench':
            chalk_texture(folder/'bedding.png')
            export('chalkbank',name,bench,lambda m:m.box(0,-2,0,28,36,32,0),
                   scarp.ATLAS,scarp.Bedding(),always_lods=True)
            continue
        export('chalkbank',name,lambda m:dressed(m,name),lambda m:m.box(0,-.3,0,w,h+.3,d,SLATE),
               'obj/blocking/chalkbank/cut-yard.ktx2',Shipyard(),always_lods=True)
if __name__=='__main__':build()
