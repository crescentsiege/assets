"""Folded beds and water-stained stone enclosing the Lower Spillway."""
from math import cos, sin, radians, pi
import numpy as np

from kit import PACKAGE
from weir.basin import ground
from banks import small_shape
from escarpment import Bedding, SHALE, OCHRE, SHADE, TURF, ATLAS
from verges import place


def sections():
    for side,bank in enumerate(("lock","sunrise","mill","sunset")):
        for j in range(6):
            d=19+18*j
            x,z=((d,7),(121,d),(128-d,121),(7,128-d))[side]
            yield f"{bank}-{j}",x,z,-90*side


def rock(m,rng,x,z,yaw):
    a=radians(yaw)
    u,v=round(cos(a)),round(sin(a))
    y=ground(x,z,True)
    axis=np.arange(-13,14)
    def profile(depth):
        return ground(x+axis*u+v*(depth-7),z-axis*v+u*(depth-7),True)-y

    bottom=profile(10)
    top=profile(4)+1.55+1.11*np.sin(.44*axis+x-z)+.69*np.sin(.87*axis+z)
    def point(t,f,push):
        h=np.interp(t,axis,bottom*(1-f)+top*f)
        retreat=2.52*f+2.39*f**5
        return (t,h,min(2.97,2.26+push-retreat))

    for t in range(-10,10,2):
        for i in range(-1,9):
            m.facet([point(s,f,.16) for s,f in ((t,i/9),(t+2,i/9),(t+2,(i+1)/9),(t,(i+1)/9))],
                    SHADE,rng.random(2))
    cuts=np.linspace(-10.15,10.15,int(rng.integers(6,9)))
    cuts[1:-1]+=rng.uniform(-.66,.66,len(cuts)-2)
    for left,right in zip(cuts,cuts[1:]):
        width=right-left
        tilt=rng.uniform(-1.36,1.36)
        phase=rng.uniform(0,2*pi)
        seams=np.array([-.09,.105,.24,.35,.49,.63,.78,.89,1])
        seams[1:-1]+=rng.uniform(-.039,.039,len(seams)-2)
        for j,(f,g) in enumerate(zip(seams,seams[1:])):
            slot=(SHADE,SHALE,OCHRE,SHALE,SHALE,SHADE,OCHRE,SHALE)[j]
            reach=rng.uniform(.63,1.53)
            offset=rng.random(2)
            def section(h,projection):
                start=left+tilt*h+.19*sin(11*h+phase)
                chain=[(-.063,-1.23),(.07,-.16),(.43,.13),(.87,-.09),(1.07,-1.54)]
                return [point(start+t*width,h+.017*sin(3*t+phase),projection+inset)
                        for t,inset in chain]
            lo=section(f,reach-.25)
            nose=section(g-.023,reach)
            hi=section(g,reach-.49)
            for k in range(4):
                m.facet((lo[k],lo[k+1],nose[k+1],nose[k]),slot,offset)
                m.facet((nose[k],nose[k+1],hi[k+1],hi[k]),TURF if j==7 else SHALE,offset)
            if j==7:
                lip=[(t,h-2.84,-3.36) for t,h,_ in hi]
                for k in range(4):
                    m.facet((hi[k],hi[k+1],lip[k+1],lip[k]),TURF,offset)
    # A continuous plinth under the columns. Pale veins catch the light
    # above a darker, splayed toe where the shingle begins.
    prev=None
    footing=np.random.default_rng(458+x+z)
    for t in np.linspace(-10,10,24):
        base=np.interp(t,axis,bottom)
        ledge=base+footing.uniform(2.7,4.42)
        rim=[(t,base-2.27,2.96),(t,base+.77,2.91),
             (t,ledge-.44,2.68),(t,ledge,2.73),(t,ledge+.28,2.31),
             (t,ledge+1.19,1.82)]
        if prev:
            for j,slot in enumerate((SHADE,SHALE,OCHRE,SHALE,SHADE)):
                m.facet((prev[j],rim[j],rim[j+1],prev[j+1]),slot,footing.random(2))
        prev=rim
    yield
    # Widen the foot to meet the closed band. The sloping corners remain
    # behind the walk boundary even at the narrowest point beside the pool.
    for i in range(15):
        t=rng.uniform(-9.8,9.8)
        b=np.interp(t,axis,bottom)
        h=rng.uniform(.81,3.21)
        width=rng.uniform(.51,1.46)
        def ring(f,w):
            return [(t+w*width*cos(j*pi/3),b+h*f,2.05+.89*w*sin(j*pi/3)) for j in range(6)]
        low,shoulder,head=ring(-2.1,.93),ring(.62,1),ring(1,.54)
        offset=rng.random(2)
        for base,cap in [(low,shoulder),(shoulder,head)]:
            for j in range(6):
                m.facet((base[j],base[j-1],cap[j-1],cap[j]),i%3,offset)
        m.facet(head[::-1],TURF if i%3==0 else SHALE,offset)
    yield


def dress(rows):
    for name,x,z,yaw in sections():
        place(rows,lambda x,z:ground(x,z,True),"decor/sillstone",name,x,z,yaw)


if __name__=="__main__":
    rng=np.random.default_rng(9062)
    for name,x,z,yaw in sections():
        m=Bedding()
        small_shape(name,m,rock(m,rng,x,z,yaw),ATLAS,"sillstone")
        assert max(p[2] for p in m.positions)<3
