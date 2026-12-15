"""Banded ore cuttings, green mineral seams and fallen spalls at the works."""
from math import radians, sin, cos, pi

import numpy as np
from PIL import Image

from sluices import P, ground
from escarpment import Bedding
from banks import small_shape
from verges import place

RUST, SAND, ORE, SAGE = range(4)
SEED = 2634
ATLAS = "obj/decor/oxides/veins.ktx2"


def paint():
    rng = np.random.default_rng(SEED)
    atlas = Image.new("RGB",(1024,1024))
    v,u = np.mgrid[0:1:512j,0:1:512j]

    def noise(w,h):
        source = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(source.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,tone in enumerate(((149,81,49),(181,132,90),(83,69,64),(118,125,63))):
        grain = 17*noise(347,371)+11*noise(111,107)+21*noise(13,9)+19*noise(5,6)
        y = v+.27*u+.041*np.sin(7*u+v*6)+.011*noise(14,17)+.004*noise(47,59)
        if i==SAGE:
            grain += 32*noise(192,61)+21*noise(27,9)
            rgb = tone+grain[...,None]
        else:
            grain += 19*noise(9,112)+8*noise(11,261)
            for j,level in enumerate(rng.uniform(0,1.27,32)):
                d = (y-level)*rng.uniform(47,197)
                extent = np.clip(.43+.76*np.cos(j+10*u+2*v),0,1)
                grain += extent*(28*np.exp(-(d+1)**2)-65*np.exp(-d*d))
            for j in range(16):
                crack = u+rng.uniform(-.39,.43)*v+.016*np.sin(v*14+j)+.007*noise(21,24)
                d = (crack-rng.uniform(-.14,1.13))*147
                grain -= np.exp(-d*d)*np.clip(1.6-abs(v-rng.random())*4,0,1)*73
            rgb = tone+grain[...,None]
            # Water runs down fissures and stains the more porous ledges.
            runs = noise(41,7)+.41*noise(139,12)+.13*noise(256,131)
            rgb += np.clip(runs-.46,0,1)[...,None]*[-69,-48,-33]
            stain = noise(16,11)+.5*noise(76,34)+.35*noise(209,168)
            seam = np.clip(stain+.41*np.cos(44*y)-(.24 if i==ORE else 1.05),0,1)
            rgb += seam[...,None]*[-44,74,55]
        atlas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(512*(i%2),512*(i//2)))
    atlas.save(P/"obj/decor/oxides/veins.png")


def faces():
    for side,label in enumerate(("kiln","smoke","anvil","bloom")):
        for i in range(25):
            s = 32+40*i
            x,z = ((s,13),(1011,s),(1024-s,1011),(13,1024-s))[side]
            yield f"{label}-{i:02}",x,z,-90*side


def beds(m,rng,x,z,yaw):
    a = radians(yaw)
    stations = np.arange(-25,26)
    level = ground(x,z)

    def survey(depth):
        u = x+stations*cos(a)+(depth-13)*sin(a)
        v = z-stations*sin(a)+(depth-13)*cos(a)
        return ground(u,v)-level

    start = survey(18)
    end = np.maximum(start+3,survey(8)+1.63+.94*np.cos(.67*stations+x+z))

    def elevation(s,f):
        return np.interp(s,stations,start+(end-start)*f)

    def front(f):
        return 4.39-2.49*f-3.06*f*f

    # Recessed shadow faces behind the projecting rock. Stay within the
    # closed strip even at the widest part of a projecting slab.
    for left in range(-22,22,4):
        for j in range(-1,7):
            m.facet([(s,elevation(s,f),min(4.96,front(f)-.58+max(0,1-6*f)))
                     for s,f in ((left,j/7),(left+4,j/7),(left+4,(j+1)/7),(left,(j+1)/7))],
                    ORE,rng.random(2))

    # The softer iron beds thin out at the shoulders of a fold. Let the
    # main seam drift between adjacent sections using distance along the bank.
    along = (x,z,1024-x,1024-z)[-yaw//90]
    def fold(t):
        s = along+t
        return .102*sin(.094*s)+.064*cos(.178*s+.8)+.027*sin(.41*s)

    widths = np.exp(rng.uniform(-.52,.53,9))
    joints = -21.76+43.52*np.r_[0,np.cumsum(widths)/sum(widths)]
    for left,right in zip(joints,joints[1:]):
        mid = (left+right)*.5
        lean = rng.uniform(-1.54,1.45)
        phase = rng.uniform(0,2*pi)
        dip = fold(mid)
        layers = np.array([0,.135,.245,.434,.56,.67,.82,.935,1])
        layers[1:-1] += rng.uniform(-.028,.028,7)
        layers += dip*np.sin(pi*layers)
        # Break up the bands with occasional exposed seams, pockets of
        # sandstone and banks of crumbling, soil-capped stone.
        seam = 3 if sin(.138*(along+mid)+1.3)>.44 else 4
        shelf = 6 if cos(.11*(along+mid))>.17 else 5
        layers[seam+1] = .41*layers[seam]+.59*layers[seam+1]
        for j,(lo,hi) in enumerate(zip(layers,layers[1:])):
            slot = RUST
            if (j==seam and rng.random()<.76) or (j==1 and rng.random()<.28):
                slot = ORE
            elif (j==shelf and rng.random()<.72) or (j==2 and rng.random()<.33):
                slot = SAND
            cap = SAGE if j==7 or rng.random()<.09 else slot
            lip = rng.uniform(.22,1.29)
            jut = rng.uniform(-.26,.60)
            uv = rng.random(2)
            def edge(f,back):
                line = []
                for k,r in enumerate((0,.12,.49,.89,1)):
                    t = left-.37+r*(right-left+.74)+f*lean+.18*sin(phase+3*f+2*k)
                    offset = .36*sin(t*.33+phase)+.61*cos(phase)*(r-.5)
                    d = front(f)+jut-back+(-1.12,.16,.28,.03,-1.32)[k]
                    height = f+.58*(fold(t)-dip)*sin(pi*f)
                    line.append((t,elevation(t,height)+offset,min(4.94,d)))
                return line

            foot = edge(lo-(.23 if j==0 else .016),lip)
            ledge = edge(hi-min(.016,(hi-lo)*.32),0)
            top = edge(hi,lip)
            for k in range(4):
                m.facet([foot[k],foot[k+1],ledge[k+1],ledge[k]],slot,uv)
                m.facet([ledge[k],ledge[k+1],top[k+1],top[k]],cap,uv)
            m.facet(top,cap,uv)
    yield

    for j in range(23):
        t = rng.uniform(-20,20)
        r = rng.uniform(.66,2.17)
        base = elevation(t,0)
        h = r*rng.uniform(.65,2.25)
        if j%6==0:
            # Tall detached teeth of darker ore.
            h *= 1.74
        def loop(f,w):
            return [(t+r*w*cos(v)+.41*f,base+f*h+.25*cos(v+j),3.71+1.21*w*sin(v))
                    for v in np.arange(6)*pi/3]
        toe,hip,lip,top = loop(-.95,.9),loop(.59,1),loop(.86,.84),loop(1,.61)
        uv = rng.random(2)
        for lower,upper,mat in ((toe,hip,ORE if j%6==0 else RUST),(hip,lip,j%3),(lip,top,SAND)):
            for k in range(6):
                m.facet([lower[k],lower[k-1],upper[k-1],upper[k]],mat,uv)
        m.facet(top[::-1],SAGE if j%5==0 else SAND,uv)
    yield


def dress(lines):
    for name,x,z,yaw in faces():
        place(lines,ground,"decor/oxides",name,x,z,yaw)


if __name__=="__main__":
    paint()
    rng = np.random.default_rng(SEED)
    for name,x,z,yaw in faces():
        mesh = Bedding()
        small_shape(name,mesh,beds(mesh,rng,x,z,yaw),ATLAS,"oxides")
        assert max(p[2] for p in mesh.positions)<5
