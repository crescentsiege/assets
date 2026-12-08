"""The survey equipment, float moorings and warning frame of the old outlet."""
from banks import ROOT,P
import sys,math
import numpy as np
from PIL import Image
sys.path.insert(0,str(ROOT/'src/sedge'))
from fittings import Shipyard,export,atlas,spar,OAK,IRON,ROPE,BRONZE,PAINT,SLATE
SIZES={'sounding-tent':(5.7,4.5,4.8),'datum-pair':(2.4,2.85,1.2),'float-cradle':(2.3,1.75,1.25),
       'wire-mast':(2.4,4.55,1.25),'proof-anvil':(2.0,1.2,1.3),'warning-frame':(4.9,5.1,1.55)}
def parts(m,k):
    if k=='sounding-tent':
        w=2.68;z=2.36
        for side in (-1,1):
            a=side*w
            cloth=[(a,1.87,-z),(a,1.87,z),(0,4.04,z),(0,4.04,-z)]
            if side>0:cloth.reverse()
            m.simple_face(cloth,PAINT)
            m.simple_face([(x,y-.025,zz) for x,y,zz in reversed(cloth)],PAINT)
            m.box(a,0,0,.12,1.9,2*z,ROPE)
        m.box(0,0,-z,2*w,1.9,.12,ROPE);yield
        for zz in (-z,z):
            for xx in (-w,w):spar(m,(xx,1.87,zz),(0,4.07,zz),.085,OAK,6)
            m.box(0,-.18,zz,.15,4.43,.15,OAK)
        yield
    elif k=='datum-pair':
        for x,h in ((-.68,2.06),(.66,2.65)):
            m.loft([(-.25,x,0,.53,.53),(.34,x,0,.47,.47),(h,x,0,.27,.27),(h+.13,x,0,.21,.21)],8,SLATE)
            m.box(x,h*.5,.24,.37,h*.46,.085,PAINT)
        yield
        for i in range(7):
            for x in (-.68,.66):m.box(x,.76+i*.16,.34,.22 if i%3 else .37,.042,.06,BRONZE)
        yield
    elif k=='float-cradle':
        for x in (-.85,.85):m.box(x,-.25,0,.18,1.63,1.20,OAK)
        m.box(0,.45,0,2.22,.17,1.05,OAK)
        m.loft([(.66,0,0,.29,.30),(.82,0,0,.47,.48),(1.15,0,0,.44,.46),(1.40,0,0,.17,.18)],12,PAINT);yield
        for y in (.84,1.09):m.loft([(y,0,0,.47,.49),(y+.07,0,0,.46,.48)],12,BRONZE)
        m.box(0,1.4,0,.060,.44,.06,IRON);yield
    elif k=='wire-mast':
        m.loft([(-.28,0,0,.54,.53),(.46,0,0,.49,.45),(.57,0,0,.29,.29)],8,SLATE)
        m.box(0,.45,0,.25,3.76,.26,OAK);m.box(0,3.91,0,2.17,.19,.23,OAK);yield
        for x in (-.86,.86):
            spar(m,(x,3.92,0),(x*.35,.54,0),.034,BRONZE,5)
            m.loft([(3.97,x,0,.12,.12),(4.22,x,0,.14,.14),(4.38,x,0,.065,.065)],8,PAINT)
        yield
    elif k=='proof-anvil':
        m.loft([(-.25,0,0,.85,.64),(.52,0,0,.71,.57),(.63,0,0,.55,.48)],8,SLATE)
        m.box(0,.66,0,1.06,.34,.62,IRON);m.loft([(1.0,0,0,1.0,.49),(1.17,0,0,1.05,.48)],6,IRON);yield
        for x in (-.42,.42):m.box(x,.50,0,.14,.19,1.04,BRONZE)
        yield
    else:
        for x in (-1.96,1.96):
            m.loft([(-.40,x,0,.62,.67),(.52,x,0,.56,.60),(.68,x,0,.34,.38)],8,SLATE)
            m.box(x,.62,0,.38,3.87,.4,OAK)
        m.box(0,4.24,0,4.78,.43,.55,OAK)
        m.loft([(1.91,0,0,.91,.91),(2.05,0,0,.97,.97),(2.32,0,0,.68,.68),(3.22,0,0,.49,.49),(3.47,0,0,.19,.19)],16,BRONZE);yield
        spar(m,(0,3.44,0),(0,4.44,0),.095,IRON)
        for x in (-1.93,1.93):spar(m,(x,3.05,0),(x*.46,4.24,0),.13,OAK,6)
        m.loft([(1.74,0,0,.18,.18),(2.13,0,0,.10,.10)],8,IRON);yield
def build():
    d=P/'obj/blocking/terrace';d.mkdir(exist_ok=True,parents=True);tex=d/'camp.png';atlas(tex)
    im=Image.open(tex);y,x=np.mgrid[:256,:171]
    for k,col in ((SLATE,[114,124,128]),(PAINT,[160,176,164]),(BRONZE,[170,128,73])):
        v=.96+.08*np.cos(x/17+y/45)+.04*np.cos(y/8)
        if k==PAINT:v+=.024*np.sin(x*.9)+.018*np.cos(y*1.3)-.12*((x%53)<2)
        im.paste(Image.fromarray(np.uint8(v[...,None]*col)),(k%3*171,k//3*256))
    im.save(tex)
    for k,(w,h,l) in SIZES.items():export('terrace',k,lambda m:parts(m,k),lambda m:m.box(0,-.25,0,w,h+.25,l,0),'obj/blocking/terrace/camp.ktx2',Shipyard(),always_lods=True)
if __name__=='__main__':build()
