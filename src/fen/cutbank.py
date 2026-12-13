"""Slumping peat, exposed roots and bands of bog iron in the Fen cutbanks."""
from math import radians, pi, sin, cos

import numpy as np
from PIL import Image

from mire import P, ground
from escarpment import Bedding
from banks import small_shape
from verges import place

PEAT, IRON, SILT, MOSS = range(4)
SEED = 8472
ATLAS = "obj/decor/cutbank/peat.ktx2"


def paint():
    rng = np.random.default_rng(SEED)
    canvas = Image.new("RGB",(1024,1024))
    v,u = np.mgrid[0:1:512j,0:1:512j]

    def noise(w,h):
        image = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(image.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,base in enumerate(((101,78,59),(161,99,58),(93,86,77),(110,131,57))):
        grain = 15*noise(341,382)+11*noise(107,105)+18*noise(15,11)+15*noise(5,5)
        bend = noise(9,7)*.013+noise(41,37)*.006+noise(117,81)*.002
        y = v+.024*np.sin(13*u+2*v)+.086*u+bend
        if i==MOSS:
            rgb = base+(grain+24*noise(205,71)+15*noise(42,23))[...,None]
            rgb += np.clip(noise(17,21)+noise(84,73)*.45-.22,0,1)[...,None]*[63,-35,-9]
        else:
            grain += 13*noise(9,144)+10*noise(13,289)
            for j,level in enumerate(rng.uniform(-.04,1.15,29)):
                d = (y-level)*rng.uniform(74,245)
                fade = np.clip(.43+.79*np.cos(9*u+j),0,1)
                grain += fade*(31*np.exp(-(d+1)**2)-59*np.exp(-d*d))
            rgb = base+grain[...,None]
            pans = noise(13,6)+noise(97,39)*.4+.4*np.sin(39*y)
            rgb += np.clip(pans-.46,0,1)[...,None]*[52,24,-11]
            # Long root fibres descending through the peat.
            for j in range(26):
                root = u+.031*np.sin(13*v+j)+bend+.17*v*sin(j)
                d = (root-rng.uniform(-.11,1.11))*rng.uniform(96,330)
                fade = np.clip(1.6-6*abs(v-rng.random()),0,1)
                rgb += (fade*(49*np.exp(-d*d)-49*np.exp(-(d-1)**2)))[...,None]
        canvas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(512*(i%2),512*(i//2)))
    canvas.save(P/"obj/decor/cutbank/peat.png")


def sections():
    for side,label in enumerate(("mire","wick","mist","torch")):
        for j in range(25):
            s = 32+40*j
            x,z = ((s,13),(1011,s),(1024-s,1011),(13,1024-s))[side]
            yield f"{label}-{j:02}",x,z,-90*side


def layers(m,rng,x,z,yaw):
    a = radians(yaw)
    t = np.arange(-25,26)
    anchor = ground(x,z)

    def profile(depth):
        u = x+t*cos(a)+(depth-13)*sin(a)
        v = z-t*sin(a)+(depth-13)*cos(a)
        return ground(u,v)-anchor

    foot = profile(18)
    crest = np.maximum(foot+3,profile(8)+1.28+1.04*np.cos(.47*t+x+z))
    def height(s,f):
        return np.interp(s,t,foot+(crest-foot)*f)

    def depth(f):
        return 4.39-2.27*f-3.12*f*f

    # Fill the shadows behind the overhanging mats. Keep every vertex,
    # including the collapsed slabs, behind the 18 m arrival wall.
    for left in range(-22,22,4):
        for j in range(-1,6):
            m.facet([(s,height(s,f),min(4.96,depth(f)-.62+max(0,1-7*f)))
                     for s,f in ((left,j/6),(left+4,j/6),(left+4,(j+1)/6),(left,(j+1)/6))],
                    PEAT,rng.random(2))

    cuts = np.linspace(-21.8,21.8,9)
    cuts[1:-1] += rng.uniform(-1.45,1.45,7)
    for left,right in zip(cuts,cuts[1:]):
        phase = rng.uniform(0,2*pi)
        slump = rng.uniform(-1.35,1.35)
        seams = [0,.21,.34,.55,.61,.82,.93,1]+rng.uniform(-.022,.022,8)
        for j,(lo,hi) in enumerate(zip(seams,seams[1:])):
            uv = rng.random(2)
            material = (SILT,PEAT,SILT,IRON,PEAT,SILT,MOSS)[j]
            cap = MOSS if j in (2,5,6) else (IRON if j==3 else PEAT)
            lip = rng.uniform(.23,.78)
            offset = rng.uniform(-.09,.44)

            def row(f,setback):
                pts = []
                for k,r in enumerate((0,.13,.35,.76,.94,1)):
                    s = left-.4+r*(right-left+.8)+f*slump+.18*sin(phase+4*f+k)
                    h = height(s,f)+.41*cos(phase+s*.51)
                    d = depth(f)+offset-setback+(-1.82,-.09,.33,.27,-.18,-1.56)[k]
                    pts.append((s,h,min(d,4.92)))
                return pts

            bottom = row(lo-(.16 if j==0 else .02),lip)
            edge = row(hi-.013,0)
            shelf = row(hi,lip+.15)
            for k in range(5):
                m.facet([bottom[k],bottom[k+1],edge[k+1],edge[k]],material,uv)
                m.facet([edge[k],edge[k+1],shelf[k+1],shelf[k]],cap,uv)
            m.facet(shelf,cap,uv)
    yield

    # Torn skirts of roots hanging from the upper ledges.
    for _ in range(14):
        s = rng.uniform(-20,20)
        f = rng.choice((.34,.55,.82,.93))
        h = height(s,f)
        d = min(4.49,depth(f)+.65)
        for _ in range(3):
            u = s+rng.uniform(-.65,.65)
            r = rng.uniform(.05,.21)
            length = rng.uniform(1.07,3.8)
            bend = rng.uniform(-.48,.48)
            strand = [(u-r,h+.4,d-.94),(u+r,h+.4,d-.94),(u+r,h-.6,d),
                      (u+bend,h-length,d+.29),(u-r,h-.6,d)]
            m.facet(strand[::-1],PEAT,rng.random(2))
    for j in range(17):
        s = rng.uniform(-20,20)
        r = rng.uniform(.54,2.42)
        h = r*rng.uniform(.69,1.86)
        y = height(s,0)

        def ring(f,w):
            return [(s+w*r*cos(v)+.34*f,y+f*h+.32*sin(v+j),3.83+1.09*w*sin(v))
                    for v in np.arange(6)*pi/3]

        bottom,knee,top = ring(-1,.94),ring(.58,1),ring(1,.75)
        uv = rng.random(2)
        for low,high in ((bottom,knee),(knee,top)):
            for k in range(6):
                m.facet([low[k],low[k-1],high[k-1],high[k]],j%3,uv)
        m.facet(top[::-1],MOSS if j%3==0 else SILT,uv)
    yield


def dress(lines):
    for name,x,z,yaw in sections():
        place(lines,ground,"decor/cutbank",name,x,z,yaw)


if __name__=="__main__":
    paint()
    rng = np.random.default_rng(SEED)
    for name,x,z,yaw in sections():
        mesh = Bedding()
        small_shape(name,mesh,layers(mesh,rng,x,z,yaw),ATLAS,"cutbank")
        assert max(p[2] for p in mesh.positions)<5
