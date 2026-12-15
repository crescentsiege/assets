"""Silt ground into the wheelways and pebbles gathered at the bridge ends."""
from math import atan2, degrees
import numpy as np
from PIL import Image

from weir.basin import road, ground, cover
from zones.hunting import noise
from wayside import GRAVEL, LEAVES, WINDFALL, KERBS
from verges import place


def smooth(t):
    a=np.clip(t,0,1)
    return a*a*(3-2*a)


def lower_bed(x,z):
    return ground(x,z,True)


def patina(x,z):
    shingle,path=cover(x,z,True)
    turf=1-shingle-path
    pigment=np.zeros((*x.shape,3))
    opacity=np.zeros_like(x)

    def glaze(tone,a):
        a=np.clip(a,0,1)
        pigment[:]=pigment*(1-a[...,None])+tone*a[...,None]
        opacity[:]=opacity*(1-a)+a

    drift=2*noise(x,z,5.71,107)-1
    cloud=noise(x+.62*drift,z,2.45,638)+.57*noise(x,z,.84,273)-.785
    grain=noise(x,z,.29,721)
    shadow=smooth(.34-.51*drift-1.42*cloud)
    sun=smooth(.26+.39*drift+1.69*cloud)
    glaze([50,79,51],turf*(shadow+.25*grain))
    glaze([184,166,82],turf*(sun+.13*grain))
    glaze([120,91,62],turf*smooth(3.31*cloud-.89))
    glaze([66,59,55],shingle*(.42+.52*shadow))
    glaze([172,173,149],shingle*sun)
    glaze([87,58,42],path*(.26+.53*shadow+.29*grain))
    glaze([228,197,144],path*(.18+.49*sun))
    d=road(x,z,True)
    rut=d-.84+.21*cloud+.08*drift
    edge=d-2.03+.42*cloud+.21*drift
    glaze([67,53,36],(.44+.37*shadow+.26*grain)*np.exp(-(rut/.23)**2))
    glaze([231,198,139],(.32+.29*sun)*np.exp(-(d/.41)**2))
    glaze([81,62,48],(.37+.33*shadow+.42*grain)*np.exp(-(edge/.43)**2))
    glaze([151,148,67],(.21+.41*sun)*np.exp(-((edge-.53)/.39)**2))
    for u,v,w in [(22,43,3),(33,47,2.5),(27,86,4.6),(94,84,4.4),(74,82,4),
                  (28,62,2.41),(28,73,2.57),(96,54,2.84),(96,64,2.65),
                  (37,50,2.1),(54,53,2.5),(69,55,2.5),(87,53,2.5)]:
        r=np.hypot(x-u,z-v)+.51*drift+.91*cloud
        glaze([74,57,49],smooth((w+1.15-r)/1.9)*(.64+.26*grain))
        glaze([149,115,78],smooth((w+.42-r)/1.39)*sun)
    bank=ground(x,z,True)-2.7+.21*cloud
    glaze([47,54,41],np.exp(-((bank-.25)/.73)**2))
    glaze([76,103,65],np.exp(-((bank-.82)/.47)**2)*(.21+.54*sun))
    inset=np.minimum(np.minimum(x,z),np.minimum(128-x,128-z))
    rock=smooth((13.27-inset+.91*drift)/3.83)
    glaze(np.array([103,101,90])+(18*cloud+12*drift+11*grain)[...,None],rock)
    # Project only the lower basin onto its own 1 m grid.
    from groundshade import shelter
    shadow = shelter(x,z,"spillway",128,lower_bed)
    glaze([27,37,39],shadow*smooth((bank+.19)/.53))
    return pigment/np.maximum(.0001,opacity[...,None]),opacity*(.73+.17*grain)


def bake(folder):
    axis=(np.arange(770)-.5)/6
    x,z=np.meshgrid(axis,axis)
    tone,a=patina(x,z)
    pixels=np.uint8(np.rint(np.dstack((tone,a*255)).clip(0,255)))
    t=np.arange(1024)
    gutters=t//8*6+t%8
    Image.fromarray(pixels[np.ix_(gutters,gutters)]).save(folder/"ruts.png")


def dress(rows):
    rng=np.random.default_rng(3685)
    x,z=rng.uniform(12,116,(2,1300))
    d=road(x,z,True)
    keep=(d>1.94)&(d<2.63)&(ground(x,z,True)>3.87)
    for a,b in zip(x[keep],z[keep]):
        dx=road(a+.2,b,True)-road(a-.2,b,True)
        dz=road(a,b+.2,True)-road(a,b-.2,True)
        scale=np.hypot(dx,dz)
        if scale<.12:
            continue
        dx,dz=dx/scale,dz/scale
        turn=int(degrees(atan2(dx,dz)))
        start=float(rng.uniform(-.83,.83))
        for family,across,along in [(KERBS,0,0),(GRAVEL,-.58,start),(LEAVES,.51,-start),(WINDFALL,.93,.57)]:
            if family is KERBS and rng.random()>.51:
                continue
            u,v=round(float(a+dx*across+dz*along),3),round(float(b+dz*across-dx*along),3)
            if min(ground(u,v+t,True) for t in (-.5,0,.5))<3.78:
                continue
            place(rows,lambda x,z:ground(x,z,True),"decor/wayside",str(rng.choice(family)),u,v,turn,1.05)
