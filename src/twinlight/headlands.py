"""Bedded rock above the closed bank of Glasswater."""
import math
import random

import numpy as np
from PIL import Image

from land import P
from shapes import export


def paint():
    # Quartz ribbons, dark wet seams and a scattering of small ochre pits.
    rng = np.random.default_rng(54011)
    atlas = Image.new('RGB', (768,768))
    y,x = np.mgrid[:256,:256]
    for i,base in enumerate(((100,113,107),(126,130,121),(98,109,111),
                             (146,129,105),(157,144,128),(157,150,128),
                             (119,130,96),(93,105,80),(173,173,147))):
        beds = y+2.5*np.sin(x*.05+i)+.8*np.sin(.19*x)+.03*x
        split = x+5*np.sin(y*.012+i)+1.9*np.sin(y*.09)
        mineral = 7*np.sin(.21*beds)+3*np.sin(.68*beds)+11*np.sin(x*.05+y*.02)
        quartz = (beds+8*np.sin(beds*.028+i))%55
        joint = (split+12*np.sin(.017*x+i))%105
        wash = 1.03-.28*(y/256)**3
        shade = mineral+19*(quartz<3)-18*(quartz>53)-24*(joint<2)
        shade += rng.normal(0,8,x.shape)+np.minimum(0,rng.normal(1.8,1.2,x.shape))*24
        colour = wash[...,None]*base + shade[...,None]
        tile = Image.fromarray(np.uint8(colour.clip(0,255)))
        atlas.paste(tile,(256*(i%3),256*(i//3)))
    atlas.resize((512,512), Image.Resampling.LANCZOS).save(P/'obj/blocking/twinlight/bedding.png')


def spur(m, rng, x,z, height,width,depth, layers, tilt, rock):
    sides = rng.choice((7,8,9))
    rotation = rng.uniform(-.4,.4)
    ends = [(math.cos(rotation+2*math.pi*i/sides)*rng.uniform(.89,1.08),
             -math.sin(rotation+2*math.pi*i/sides)*rng.uniform(.88,1.1)) for i in range(sides)]
    rake = rng.uniform(.08,.33)
    shift = rng.uniform(-.17,.17)
    taper = rng.uniform(.20,.66)
    dip = rng.uniform(-.25,.39)
    crest = (x-height*rake,height+.25,z+height*shift)

    def course(y, radius, drift):
        return [(x+a*width*radius-y*rake+drift,
                 y+tilt*b*depth-dip*a*width+.58*math.sin(i*3+rotation),
                 z+b*depth*radius+y*shift)
                for i,(a,b) in enumerate(ends)]
    lower=course(-3,1.25,0)
    for layer in range(layers):
        top=layer==layers-1
        t=1 if top else (layer+1+rng.uniform(-.24,.24))/layers
        y=height*t
        spread=1-t*taper+rng.uniform(-.08,.06)
        lip=course(y-(.89 if top else .27),spread,rng.uniform(-1,1))
        upper=course(y,spread*(.65 if top else 1.07),rng.uniform(-.75,.75))
        for i in range(sides):
            j=(i+1)%sides
            mat=rock+rng.randrange(3)
            m.simple_face([lower[i],lower[j],lip[j],lip[i]],mat)
            m.simple_face([lip[i],lip[j],upper[j],upper[i]],rng.choice((4,6,8)) if top else 0)
        lower=upper
    for i in range(sides):
        m.simple_face([lower[i],lower[(i+1)%sides],crest],6)


    return crest


def shape(m,seed,tops):
    rng=random.Random(seed)
    lean=rng.uniform(-.37,.37)
    height=rng.uniform(25,45)
    rock=3 if math.sin(seed*.88)>.32 else 0
    for i in (-1,0,1):
        peak=spur(m,rng,rng.uniform(-4,5),9.7*i,height*rng.uniform(.61,1.13),
                  rng.uniform(9,13),rng.uniform(7,11),rng.choice((3,4,5,7)),lean,rock)
        tops.append(peak)
    yield
    for i in (-1,1):
        spur(m,rng,rng.uniform(7,11),6.6*i,height*rng.uniform(.34,.78),
             6,6.4,rng.choice((3,4,5)),lean,rock)
    yield
    for z in (-10,1,9):
        spur(m,rng,12,z,rng.uniform(8,15),4.4,4.9,3,lean,0)
    yield


def build(add,ground):
    paint()
    # Every outcrop rises from submerged ground, clear of the walking bank.
    for i in range(22):
        z=119+12*i
        x=25+4*math.sin(z/16)+2*math.sin(z/5)
        name=f'glasswater-{i+1:02}'
        tops=[]
        export('twinlight',name,lambda m: shape(m,54011+i,tops),
               lambda m:m.box(0,-2,0,11,20,20,0),
               'obj/blocking/twinlight/bedding.ktx2')
        add('blocking/twinlight/'+name,x,z,.62,0,float(ground(x,z))-1.8)

        # Anchor roots in the cap of a column retained at every detail level.
        for j,(u,h,v) in enumerate(tops):
            u,h,v = .62*u,1.8+.62*h,.62*v
            if (i+j)%3==2 or float(ground(x+u,z+v))>h-1:
                continue
            scale=1.04+.34*math.sin(i*13.8+j)
            add('blocking/forest/silver-fir',x+u,z+v,scale,37*i%360,
                float(ground(x+u,z+v))-h+.85)
