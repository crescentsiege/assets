"""Flint nodules, chalk buttresses and fallen blocks around the White Cut."""
from math import cos, sin, radians, pi

import numpy as np
from PIL import Image

from basin import P, ground
from escarpment import Bedding
from banks import small_shape
from verges import place

ATLAS = "obj/decor/scarp/flint.ktx2"
CHALK, MARL, SHADE, THYME = range(4)
SEED = 7392


def pigment():
    rng = np.random.default_rng(SEED)
    v,u = np.mgrid[0:1:512j,0:1:512j]
    canvas = Image.new("RGB",(1024,1024))

    def noise(w,h):
        im = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(im.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,base in enumerate(((208,201,176),(173,165,139),(105,101,89),(119,127,67))):
        grain = 14*noise(307,346)+7*noise(107,90)+13*noise(14,18)+16*noise(6,5)
        if i==THYME:
            grain += 21*noise(163,83)+17*noise(43,11)
            rgb = base+grain[...,None]
        else:
            # Warped hairline cracks and the blue-black interiors of flints
            # which the sea has exposed in the softer beds.
            y = v+.017*np.cos(12*u+3*v)+.048*u+.012*noise(11,13)+.003*noise(69,61)
            grain += noise(15,84)*9+noise(7,228)*7
            for j in range(18):
                d = (y-rng.uniform(-.01,1.08))*rng.uniform(60,190)
                amount = np.clip(.58+.77*noise(5,3),0,1)
                grain += amount*(19*np.exp(-(d-1)**2)-51*np.exp(-d*d))
            for j in range(11):
                x = u+rng.uniform(-.42,.34)*v+.018*np.sin(v*10+j)+.007*noise(21,25)
                grain -= np.exp(-((x-rng.random())*201)**2)*np.clip(1-abs(v-rng.random())*3,0,1)*78
            rgb = base+grain[...,None]
            for offset in (.15,.44,.83):
                flint = np.clip(1.7+noise(47,27)*1.04+noise(116,63)*.6-abs(y-offset)*104,0,1)
                flint *= np.clip(noise(17,14)*2+.27,0,1)
                rgb += flint[...,None]*[-94,-85,-62]
            stripes = np.clip(noise(26,4)*.55+noise(123,24)*.33-.2,0,1)
            rgb += stripes[...,None]*[-42,-33,-44]
        canvas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(i%2*512,i//2*512))
    canvas.save(P/"obj/decor/scarp/flint.png")


def sections():
    for side,name in enumerate(("chalk","gull","roost","salt")):
        for i in range(25):
            t = 32+40*i
            x,z = ((t,18),(1006,t),(1024-t,1006),(18,1024-t))[side]
            yield f"{name}-{i:02}",x,z,-90*side


def cliff(mesh,rng,x,z,yaw):
    a = radians(yaw)
    stations = np.arange(-25,26)
    centre = ground(x,z)

    def heights(d):
        u = x+stations*cos(a)+(d-18)*sin(a)
        v = z-stations*sin(a)+(d-18)*cos(a)
        return ground(u,v)-centre

    low = heights(24)
    high = np.maximum(low+4,heights(10)+1.93+.92*np.sin(.54*stations+x+z))
    def edge(t,f):
        return np.interp(t,stations,low+f*(high-low))

    # The toe stops just short of the arrival wall. The buttresses stand
    # proud of the terrain even towards the top, where it flattens out.
    def depth(f):
        return 5.36-3.7*f-3.14*f*f

    for left in range(-22,22,4):
        for j in range(-1,7):
            mesh.facet([(t,edge(t,f),min(5.985,depth(f)-.68+1.33*max(0,1-5*f))) for t,f in
                        ((left,j/7),(left+4,j/7),(left+4,(j+1)/7),(left,(j+1)/7))],
                       SHADE,rng.random(2))
    cuts = np.linspace(-21.6,21.6,10)
    cuts[1:-1] += rng.uniform(-1.31,1.31,8)
    for left,right in zip(cuts,cuts[1:]):
        phase = rng.uniform(0,2*pi)
        lean = rng.uniform(-1.33,1.06)
        steps = np.array([0,.12,.29,.50,.64,.73,.91,1.])
        steps[1:-1] += rng.uniform(-.037,.037,6)
        steps[-1] += rng.uniform(.01,.085)
        for j,(lo,hi) in enumerate(zip(steps,steps[1:])):
            base = rng.uniform(.05,.87)
            recess = rng.uniform(.24,.93)
            colour = (MARL,CHALK,CHALK,MARL,CHALK,MARL,CHALK)[j]
            lip = THYME if j==6 or rng.random()<.16 else MARL
            uv = rng.random(2)

            def row(f,back):
                strip = []
                for k,s in enumerate((0,.09,.49,.85,1)):
                    t = left-.36+s*(right-left+.72)+f*lean+.26*sin(phase+5*f+2*k)
                    y = edge(t,f)+.29*sin(t*.76+phase)
                    d = depth(f)+base-back+(-1.94,-.03,.23,.07,-1.86)[k]
                    strip.append((t,y,min(5.92,d)))
                return strip

            foot = row(lo-(.14 if j==0 else .024),recess)
            brow = row(hi-.012,0)
            shelf = row(hi,recess)
            for k in range(4):
                mesh.facet([foot[k],foot[k+1],brow[k+1],brow[k]],colour,uv)
                mesh.facet([brow[k],brow[k+1],shelf[k+1],shelf[k]],lip,uv)
            for k in range(1,4):
                mesh.facet([shelf[0],shelf[k],shelf[k+1]],lip,uv)
    yield
    for i in range(19):
        t = rng.uniform(-20,20)
        toe = edge(t,0)
        r = rng.uniform(.62,2.23)
        h = r*rng.uniform(.96,2.8)

        def ring(f,s):
            return [(t+r*s*cos(a)+f*.41,toe+f*h+.22*sin(a+i),4.72+1.16*s*sin(a))
                    for a in np.arange(6)*pi/3]
        block = [ring(-.75,.9),ring(.43,1),ring(.9,.7),ring(1,.52)]
        uv = rng.random(2)
        for j,(bottom,top) in enumerate(zip(block,block[1:])):
            for k in range(6):
                mesh.facet([bottom[k],bottom[k-1],top[k-1],top[k]],(MARL,CHALK,MARL)[j],uv)
        mesh.facet(block[-1][::-1],THYME if i%3==0 else CHALK,uv)
    yield


def dress(lines):
    for name,x,z,yaw in sections():
        place(lines,ground,"decor/scarp",name,x,z,yaw)


if __name__=="__main__":
    pigment()
    rng = np.random.default_rng(SEED)
    for name,x,z,yaw in sections():
        mesh = Bedding()
        small_shape(name,mesh,cliff(mesh,rng,x,z,yaw),ATLAS,"scarp")
        assert max(p[2] for p in mesh.positions)<6
