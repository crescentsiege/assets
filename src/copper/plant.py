"""Raised ore launders, pump machinery and the two-way splitter."""
from sluices import ROOT,P
import math,sys
sys.path.insert(0,str(ROOT/'src/sedge'))
from fittings import Shipyard,export,atlas,spar,OAK,IRON,ROPE,BRONZE,PAINT,SLATE
from PIL import Image
import numpy as np
SIZES={'ore-platform':(5,.65,3.2),'ore-hopper':(2.2,3.1,2.2),'launder':(1.75,2.25,5.6),'pan-wall':(5.2,.91,.59),
       'pump-shed':(5.4,4.5,4.4),'pump-wheel':(3.1,3.7,1.1),'delivery-pipe':(.95,1.55,5.0),
       'splitter-gate':(6.5,5.6,2.2),'sample-bench':(2.2,1.42,.9),'haul-beacon':(1.5,4.45,1.5)}
def pieces(m,key):
    if key=='pump-shed':
        m.box(0,0,0,5.3,2.75,4.2,OAK)
        m.loft([(2.68,0,0,3.9,3.4),(4.02,0,0,2.9,.3)],4,SLATE);yield
        m.box(-.8,0,2.14,1.3,2.25,.15,IRON);m.box(1,.95,2.16,1.22,1.05,.19,PAINT)
        m.loft([(1.95,-1.95,-1.1,.39,.39),(4.8,-1.95,-1.1,.32,.32)],10,BRONZE);yield
    elif key=='splitter-gate':
        for x in (-2.8,0,2.8):m.box(x,-.38,0,.51,5.08,1.75,SLATE)
        for x,h in ((-1.4,1.9),(1.4,3.27)):
            m.box(x,.28,0,2.28,h,.43,BRONZE)
            m.box(x,h,0,.15,4.9-h,.16,IRON)
        m.box(0,4.55,0,6.28,.5,1.55,OAK);yield
        for x in (-1.45,1.45):m.loft([(4.95,x,0,.46,.46),(5.25,x,0,.45,.45)],12,BRONZE)
        for x in (-2.7,2.7):spar(m,(x,.3,.91),(0,4.55,.87),.095,IRON);yield
    elif key in ('launder','ore-platform','pan-wall','sample-bench'):
        if key=='pan-wall':
            m.box(0,-.42,0,5.18,1.22,.59,SLATE);yield
            m.box(0,.73,0,5.27,.14,.69,IRON)
            for x in (-2.1,0,2.1):m.box(x,-.33,0,.17,1.20,.70,BRONZE)
            yield
        else:
            w,h,l=SIZES[key];height=(1.40 if key=='launder' else .54 if key=='ore-platform' else .93)
            for x in (-w*.40,w*.40):
                for z in (-l*.38,l*.38):m.box(x,-.40,z,.19,height+.40,.2,OAK)
            m.box(0,height,0,w,.18,l,OAK);yield
            if key=='launder':
                for x in (-.79,.79):m.box(x,height+.14,0,.15,.45,l,BRONZE)
                m.box(0,height+.178,0,1.42,.035,l,PAINT)
            if key=='ore-platform':
                for z in (-1.12,-.35,.42,1.20):m.box(0,height+.18,z,w,.035,.055,IRON)
            if key=='sample-bench':
                for x in (-.59,0,.59):m.loft([(1.12,x,0,.24,.22),(1.38,x,0,.31,.29)],8,BRONZE)
            yield
    elif key=='pump-wheel':
        m.box(0,0,0,1.25,.65,1.02,SLATE)
        for z in (-.43,.43):spar(m,(0,.25,z),(0,1.95,z),.13,IRON)
        def point(i,r):return (r*math.cos(i*math.pi/8),1.96+r*math.sin(i*math.pi/8),0)
        for i in range(16):spar(m,point(i,1.48),point(i+1,1.48),.10,BRONZE,6)
        yield
        for i in range(8):spar(m,point(0,0),point(2*i,1.46),.055,IRON,5)
        yield
    elif key=='ore-hopper':
        m.loft([(.7,0,0,.34,.34),(2.25,0,0,1.17,1.17),(2.83,0,0,1.20,1.20)],8,BRONZE)
        for x in (-.71,.71):m.box(x,-.22,0,.21,2.45,.24,IRON)
        yield
        m.loft([(2.78,0,0,1.23,1.23),(2.93,0,0,1.23,1.23)],8,IRON);yield
    elif key=='delivery-pipe':
        spar(m,(0,1, -2.5),(0,1,2.5),.38,BRONZE,12)
        for z in (-1.55,1.55):m.box(0,-.24,z,.9,1,.47,SLATE)
        yield
        for z in (-2.35,0,2.35):spar(m,(0,1,z-.07),(0,1,z+.07),.46,IRON,12)
        yield
    else:
        m.loft([(-.28,0,0,.68,.68),(.64,0,0,.60,.60),(3.6,0,0,.27,.27)],6,SLATE)
        m.loft([(3.5,0,0,.68,.68),(4.13,0,0,.39,.39),(4.45,0,0,.12,.12)],8,BRONZE);yield
        m.box(0,2.38,0,1.4,.35,.28,PAINT);yield
def build():
    folder=P/'obj/blocking/copper';folder.mkdir(exist_ok=True,parents=True);tex=folder/'oreworks.png';atlas(tex)
    im=Image.open(tex);y,x=np.mgrid[:256,:171]
    for k,col in ((BRONZE,[169,99,61]),(PAINT,[102,143,133]),(SLATE,[115,102,86])):
        shade=.98+.063*np.cos(x/14+y/28)+.045*np.cos(x/36-y/13)-.18*((y%63)<3)
        if k==BRONZE:shade+=.12*((y%63)==4)-.19*(((x%38-7)**2+(y%63-9)**2)<10)
        im.paste(Image.fromarray(np.uint8(shade[...,None]*col)),(k%3*171,k//3*256))
    im.save(tex)
    for k,(w,h,d) in SIZES.items():
        export('copper',k,lambda m:pieces(m,k),lambda m:m.box(0,-.2,0,w,h+.2,d,0),'obj/blocking/copper/oreworks.ktx2',Shipyard(),always_lods=True)
if __name__=='__main__':build()
