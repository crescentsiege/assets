"""Sedge's pale shell beds, wet seams and undercut ledges above the ferry."""
from math import sin, cos, pi
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from land import ground
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reach"))
from escarpment import Bedding, SHADE, SHALE, OCHRE, TURF
from shapes import PACKAGE
from banks import small_shape
from verges import place

ATLAS = "obj/decor/marl/shells.ktx2"
SEED = 5462


def paint():
    rng=np.random.default_rng(SEED)
    atlas=Image.new("RGB",(1024,1024))
    z,x=np.mgrid[0:1:512j,0:1:512j]
    def grain(w,h):
        a=Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(a.resize((512,512),Image.Resampling.BICUBIC))/127.5-1
    for i,base in enumerate(((138,133,111),(157,133,96),(87,82,68),(84,104,45))):
        stains=grain(25,11)*13+grain(6,8)*18+grain(71,76)*7
        warp=grain(16,11)*.006+grain(55,35)*.002
        y=z+.036*np.sin(x*9+2*z)+.15*x+warp
        value=grain(357,389)*15+grain(193,174)*8+stains
        if i==TURF:
            value+=grain(249,58)*25+grain(18,21)*16
        else:
            value+=grain(7,77)*12+grain(23,222)*9
            for j,offset in enumerate(rng.uniform(-.1,1.2,24)):
                width=rng.uniform(36,132)
                v=(y-offset)*width
                extent=np.clip(.6+.8*np.cos(x*(3+j%6)+2*j),0,1)
                value+=extent*(26*np.exp(-(v+1.3)**2)-63*np.exp(-v*v))
            for j in range(16):
                u=x+z*rng.uniform(-.34,.54)+warp+.017*np.sin(z*18+j)
                r=(u-rng.uniform(-.1,1.15))*155
                value-=np.exp(-r*r)*np.clip(2-6*abs(z-rng.random()),0,1)*58
        rgb=base+value[...,None]
        if i!=TURF:
            seep=np.clip(grain(9,4)*.7+grain(41,13)*.38+grain(112,123)*.24-.09,0,1)
            rgb+=seep[...,None]*[-43,-22,-48]
        atlas.paste(Image.fromarray(np.uint8(np.clip(rgb,0,255))),(512*(i%2),512*(i//2)))
    atlas.save(PACKAGE/"obj/decor/marl/shells.png")


def faces():
    # Orient the raised edge away from the walkable side. Every section
    # has its wall and foot rubble inside the closed strip. Low flakes
    # follow the open bank below the wall.
    for k,label in enumerate(("spring","sunrise","winter","dusk")):
        for i in range(32):
            t=16+32*i
            x,z=((t,5),(1019,t),(1024-t,1019),(5,1024-t))[k]
            yield f"{label}-{i:02}",x,z,-90*k


def ledges(m,x,z,yaw):
    """Low shelves of broken stone across the two steep banks of the landing."""
    # Align the fans with the fall of the hillside. Sample the alternating
    # triangles in the height grid so the chips sit flush even on a fold.
    from zones.waygates import ground as survey

    rng=np.random.default_rng([SEED,x,z])
    a=yaw*pi/180
    origin=ground(x,z)

    def footprint(s,t):
        return x+s*cos(a)+t*sin(a), z-s*sin(a)+t*cos(a)

    def floor(s,t):
        u,v=footprint(s,t)
        return survey("sedge",u,v)-origin

    # Keep the sill clear of the water, planks and the route onto the ford.
    for i in range(16):
        along=-15+(i+.5)*30/16+rng.uniform(-.45,.45)
        deep=rng.uniform(3.15,7.65)
        for j in range(3):
            s=along+rng.uniform(-.83,.83)
            t=deep+.95*j
            u,v=footprint(s,t)
            if min(u,v)<8 or max(u,v)>117 or floor(s,t)+origin<4.65:
                continue
            radius=rng.uniform(1.04,1.95)*(.85**j)
            width=rng.uniform(.41,.89)
            rake=rng.uniform(-.21,.21)
            offsets=[]
            for k in range(6):
                angle=k*pi/3+rng.uniform(-.18,.18)
                ds=radius*cos(angle)*rng.uniform(.78,1.09)
                dt=width*sin(angle)+ds*rake
                offsets.append((ds,dt))
            def ring(scale,rise):
                out=[]
                for ds,dt in offsets:
                    p,q=s+scale*ds,t+scale*dt
                    h=floor(p,q)+rise
                    out.append((p,h,q))
                return out

            toe=ring(1,-.68)
            lip=ring(.86,rng.uniform(.035,.106))
            crown=(s,floor(s,t)+.12,t)
            # Limit relief over the walk surface, including between vertices.
            drop=0.
            for k in range(6):
                for p,q in ((lip[k-1],lip[k]),(crown,lip[k])):
                    u,h,v=((l+r)*.5 for l,r in zip(p,q))
                    drop=max(drop,h-floor(u,v)-.14)
            if drop>.095:
                continue
            lip=[(u,h-drop,v) for u,h,v in lip]
            crown=(s,crown[1]-drop,t)
            mat=rng.choice((SHALE,OCHRE,SHADE,SHALE,TURF))
            uv=rng.random(2)
            for k in range(6):
                m.facet([toe[k],toe[k-1],lip[k-1],lip[k]],SHADE,uv)
                m.facet([crown,lip[k],lip[k-1]],mat,uv)


def beds(m,rng,x,z,yaw):
    t=np.arange(-20,21)
    a=yaw*pi/180
    def profile(edge):
        u=x+t*cos(a)+(edge-5)*sin(a)
        v=z-t*sin(a)+(edge-5)*cos(a)
        return ground(np.clip(u,0,1024),np.clip(v,0,1024))-ground(x,z)
    toe=profile(7)
    crest=np.maximum(toe+2,profile(3)+1.62+.84*np.sin(.31*t+x+z)+.81*np.cos(.7*t))
    def height(s,f):
        return np.interp(s,t,toe*(1-f)+f*crest)

    # Continuous backing. A continuous face also covers the shifts between
    # the broken fins when seen at an angle along the bank.
    for i in range(-18,18,3):
        for j in range(5):
            m.facet([(s,height(s,f),1.21-.91*f)
                     for s,f in ((i,(j-.5)/4.5),(i+3,(j-.5)/4.5),
                                 (i+3,(j+.5)/4.5),(i,(j+.5)/4.5))],SHADE,rng.random(2))
    cuts=np.linspace(-17.6,17.6,9)
    cuts[1:-1]+=rng.uniform(-1.18,1.18,7)
    for left,right in zip(cuts,cuts[1:]):
        lean=rng.uniform(-.82,1.18)
        phase=rng.uniform(0,2*pi)
        steps=[0,.18,.37,.54,.71,.86,1]+rng.uniform(-.035,.035,7)
        for j,(lo,hi) in enumerate(zip(steps,steps[1:])):
            mat=(SHADE,SHALE,OCHRE,SHALE,SHALE,OCHRE)[j]
            cap=TURF if j==5 or rng.random()<.29 else SHALE
            uv=rng.random(2)
            advance=rng.uniform(-.24,.21)
            def course(f,cut):
                row=[]
                for i,frac in enumerate((0,.09,.42,.84,1)):
                    s=left-.24+(right-left+.48)*frac+lean*f+.17*cos(phase+i+f*5)
                    h=height(s,f)+.22*sin(s*.65+phase)+.3*(frac-.5)
                    d=1.73-.93*f+advance-cut+(-1.33,-.18,.2,.05,-1.07)[i]
                    row.append((s,h,min(1.94,d)))
                return row
            bottom=course(lo-(.14 if j==0 else .026),.19)
            lip=course(hi-.024,0)
            top=course(hi,.22)
            for k in range(4):
                m.facet([bottom[k],bottom[k+1],lip[k+1],lip[k]],mat,uv)
                m.facet([lip[k],lip[k+1],top[k+1],top[k]],cap,uv)
            for k in range(1,4):
                m.facet([top[0],top[k],top[k+1]],cap,uv)
    assert max(p[2] for p in m.positions)<2
    if (z==5 and x<128) or (x==5 and z<96):
        ledges(m,x,z,yaw)
    yield
    for i in range(21):
        u=rng.uniform(-16,16)
        w=rng.uniform(.53,1.69)
        h=w*rng.uniform(.61,2.21)
        floor=height(u,0)
        def step(f,r):
            return [(u+r*w*cos(t),floor+f*h+.19*sin(i+2*t),1.28+.623*r*sin(t))
                    for t in np.arange(6)*pi/3]
        bottom,knee,top=step(-1,.81),step(.35,1),step(1,.57)
        uv=rng.random(2)
        for j in range(6):
            for low,high in ((bottom,knee),(knee,top)):
                m.facet([low[j],low[j-1],high[j-1],high[j]],i%3,uv)
        for j in range(1,5):
            m.facet([top[0],top[j+1],top[j]],TURF if i%3==2 else SHALE,uv)
    yield


def build():
    paint()
    rng=np.random.default_rng(SEED)
    for name,x,z,yaw in faces():
        m=Bedding()
        small_shape(name,m,beds(m,rng,x,z,yaw),ATLAS,"marl")
        assert len(m.indices)//3 <= 3000


def dress(rows):
    for name,x,z,yaw in faces():
        place(rows,ground,"decor/marl",name,x,z,yaw)


if __name__=="__main__":
    build()
