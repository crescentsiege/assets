"""Pale volcanic benches, fluted gullies and broken caps on the outer terrace."""
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from terrace.banks import P, ground
from banks import small_shape
from escarpment import Bedding
from verges import place

SEED = 3042
ASH, LAPILLI, CINDER, MOSS = range(4)
ATLAS = "obj/decor/tuff/fall.ktx2"


def paint():
    rng = np.random.default_rng(SEED)
    canvas = Image.new("RGB",(1024,1024))
    v,u = np.mgrid[0:1:512j,0:1:512j]

    def cloud(w,h):
        im = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(im.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,tone in enumerate(((156,150,138),(135,120,105),(91,94,98),(105,119,76))):
        grit = 19*cloud(462,422)+9*cloud(131,128)+15*cloud(22,21)+18*cloud(7,7)
        warp = .011*cloud(10,10)+.004*cloud(19,29)
        h = v+.22*u+.039*np.cos(5*u+4*v)+warp
        if i==MOSS:
            grit += 29*cloud(157,57)+18*cloud(47,21)
            rgb = tone+grit[...,None]
        else:
            grit += 16*cloud(17,131)+10*cloud(11,67)
            for j in range(34):
                d = (h-rng.uniform(0,1.27))*rng.uniform(62,211)
                fade = np.clip(.5+.8*np.cos(u*8-j),0,1)
                grit += fade*(22*np.exp(-(d+1)**2)-49*np.exp(-d*d))
            for j in range(14):
                joint = u+warp+.047*np.sin(v*4+j)-rng.uniform(.04,.96)
                end = np.clip(1.4-abs(v-rng.random())*4,0,1)
                grit -= np.exp(-(joint*175)**2)*end*64
            # Dark vesicles, pale rims, and green stains beneath the turf.
            grain = cloud(95,141)+.6*cloud(191,201)
            grit -= 67*np.clip((grain-.76)*2,0,1)
            grit += 31*np.clip((-grain-.87)*2,0,1)
            seeps = cloud(28,7)+.36*cloud(58,37)+.29*cloud(89,123)
            rgb = tone+grit[...,None]+np.clip(seeps-.44,0,1)[...,None]*[-42,-19,-54]
        canvas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(512*(i%2),512*(i//2)))
    canvas.save(P/"obj/decor/tuff/fall.png")


def sections():
    for side,label in enumerate(("flute","rim","fall","rain")):
        for j in range(28):
            s = 36+40*j
            x,z = ((s,10),(1142,s),(1152-s,1142),(10,1152-s))[side]
            yield f"{label}-{j:02}",x,z,-90*side


def ledges(m,rng,x,z,yaw):
    a = radians(yaw)
    t = np.arange(-25,26)
    origin = ground(x,z)

    def profile(d):
        return ground(x+t*cos(a)+(d-10)*sin(a),z-t*sin(a)+(d-10)*cos(a))-origin

    foot = profile(15)
    crest = np.maximum(foot+3,profile(6)+1.8+1.41*np.sin(.48*t+x-z))
    def level(s,f):
        return np.interp(s,t,foot+(crest-foot)*f)

    def depth(f):
        return 4.31-2.11*f-3.57*f*f

    # The back wall shows through the clefts between column groups.
    for s in range(-22,22,4):
        for j in range(-1,7):
            m.facet([(u,level(u,f),depth(max(f,0))-.48) for u,f in
                     ((s,j/7),(s+4,j/7),(s+4,(j+1)/7),(s,(j+1)/7))],CINDER,rng.random(2))

    # Erosion leaves narrow fluted aprons under a resistant projecting cap.
    joints = np.linspace(-21.67,21.67,int(rng.integers(8,12)))
    joints[1:-1] += rng.uniform(-.93,.93,len(joints)-2)
    for left,right in zip(joints,joints[1:]):
        lean = rng.uniform(-1.28,1.28)
        twist = rng.uniform(0,2*pi)
        cut = rng.uniform(.46,.81)
        band = rng.uniform(.16,.29)
        tip = rng.uniform(.91,1.061)
        levels = [0,band,band+.061,cut-.04,cut,tip-.053,tip]
        course = rng.choice((LAPILLI,ASH,ASH))
        for j,(lo,hi) in enumerate(zip(levels,levels[1:])):
            blade = rng.uniform(.34,.81)
            reach = rng.uniform(-.06,.36)
            slot = (LAPILLI,CINDER,course,LAPILLI,ASH,course)[j]
            uv = rng.random(2)

            def rim(f,r):
                row = []
                for k,w in enumerate((0,.12,.32,.47,.55,.77,.92,1)):
                    s = left-.22+w*(right-left+.44)+lean*f+.18*sin(5*f+twist+k)
                    dip = .55*sin(.57*s+twist)-.45*w
                    d = depth(max(0,f))+reach-r+(-1.62,-.18,.14,-.14,-.48,.07,-.19,-1.67)[k]
                    row.append((s,level(s,f)+dip,min(4.91,d)))
                return row

            base = rim(lo-(.25 if j==0 else .029),blade)
            front = rim(hi-.014,0)
            top = rim(hi,blade+(2.18 if j==5 else 0))
            for k in range(7):
                m.facet((base[k],base[k+1],front[k+1],front[k]),slot,uv)
                m.facet((front[k],front[k+1],top[k+1],top[k]),MOSS if j==5 else ASH,uv)
    # Where erosion has undercut the vertical beds, a low skirt of
    # slumped ash reaches forward and covers the exposed grassy strip.
    # Keep its near face inside the fifteen metre closed walk band.
    apron = np.random.default_rng(SEED+1152*x+z)
    breaks = np.linspace(-21.7,21.7,25)
    breaks[1:-1] += apron.uniform(-.54,.54,23)
    last = None
    for j,s in enumerate(breaks):
        y = level(s,0)
        h = max(1.5,min(.31*(level(s,1)-y),4.37+1.62*sin(.52*s+y)+apron.uniform(-.86,1.13)))
        y1 = y+.64*h
        face = apron.uniform(4.67,4.99)
        rim = [(s,y-2.71,face),(s,y1-.32,face-.19),
               (s,y1,face-.38),(s,y1+.12,face-.74),
               (s,y+h,3.42),(s,y+h+.36,2.27)]
        if last:
            for k,col in enumerate((LAPILLI,CINDER,MOSS if j%4 else ASH,LAPILLI,ASH)):
                m.facet((last[k],rim[k],rim[k+1],last[k+1]),col,apron.random(2))
        last = rim
    yield
    # Trailing turf fingers and pockets of broken stone reach the walk edge.
    for j in range(26):
        s = rng.uniform(-21.6,21.6)
        spread = rng.uniform(.39,1.63)
        h = rng.uniform(.48,2.11)
        uv = rng.random(2)
        low = level(s,0)
        def ring(y,r):
            return [(s+spread*r*cos(k*pi/3),low+y*h,4.11+.84*r*sin(k*pi/3)) for k in range(6)]
        footring,ridge,cap = ring(-1,.87),ring(.46,1),ring(1,.54)
        for lower,upper in ((footring,ridge),(ridge,cap)):
            for k in range(6):
                m.facet((lower[k],lower[k-1],upper[k-1],upper[k]),j%3,uv)
        m.facet(cap[::-1],MOSS if j%3==0 else ASH,uv)
    yield


def dress(lines):
    for name,x,z,yaw in sections():
        place(lines,ground,"decor/tuff",name,x,z,yaw)


if __name__ == "__main__":
    paint()
    rng = np.random.default_rng(SEED)
    for name,x,z,yaw in sections():
        mesh = Bedding()
        small_shape(name,mesh,ledges(mesh,rng,x,z,yaw),ATLAS,"tuff")
        assert max(p[2] for p in mesh.positions)<5
