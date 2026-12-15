"""Wagon tracks, worn flagstones and spoil drifting out of the Kiln court."""
from math import atan2, degrees, hypot

import numpy as np
from PIL import Image

from front_basin import COURTS, PATHS, court_edge, road, smooth, weights, sample
from zones.hunting import noise


def colour(x,z,layers):
    turf,paving,spoil,shingle=np.moveaxis(layers,-1,0)
    pigment=np.zeros((*x.shape,3))
    opacity=np.zeros_like(x)

    def glaze(tone,amount):
        a=np.clip(amount,0,1)
        pigment[:]=pigment*(1-a[...,None])+tone*a[...,None]
        opacity[:]=opacity*(1-a)+a

    broad=2*noise(x,z,7.31,293)-1
    clod=noise(x+1.32*broad,z,2.3,521)+.52*noise(x,z,.83,41)-.76
    scratches=noise(x,z,.44,92)
    light=smooth(.19+.62*broad+1.39*clod)
    dark=smooth(.29-.53*broad-1.62*clod)
    glaze([42,72,53],turf*(dark+.31*scratches))
    glaze([157,158,78],turf*(light+.21*scratches))
    glaze([120,88,61],turf*smooth(4*clod-1.22))
    glaze([56,51,52],shingle*(dark+.48*scratches))
    glaze([141,137,117],shingle*light)
    glaze([80,52,49],spoil*(dark+.38*scratches))
    glaze([212,128,73],spoil*light)
    glaze([89,74,65],paving*(.26+.73*dark+.32*scratches))
    glaze([198,168,129],paving*light)
    # Damp sills under the walls and traffic radiating from each court.
    court=np.minimum.reduce([court_edge(x,z,k) for k in COURTS])
    d=road(x,z)
    edge=np.minimum(d-6.25,court+1)+.71*clod+.58*broad
    glaze([80,63,44],(.62+.34*dark)*np.exp(-(edge/.91)**2))
    glaze([151,141,79],(.55+.23*light)*np.exp(-((edge-1.12)/.85)**2))
    glaze([58,54,50],.67*np.exp(-((court+.29*clod)/2.9)**2)*smooth((d-4)/3))
    rut=d-1.19+.32*clod+.12*broad
    glaze([88,62,43],(.52+.42*dark)*np.exp(-(rut/.47)**2))
    glaze([211,182,138],(.34+.48*light)*np.exp(-(d/.69)**2))
    for key,(u,v) in COURTS.items():
        r=np.hypot(x-u,z-v)
        wash=smooth((31-r)/18)
        local=(np.minimum(abs(x-u),abs(z-v))-.26*broad)
        glaze([118,102,78],wash*np.exp(-((local-2.92)/.49)**2))
        glaze([65,60,52],wash*np.exp(-((r-10-.26*clod)/.46)**2))
        glaze([219,186,117],wash*np.exp(-((r-9.21)/.33)**2))
    # Hang a soot skirt round the kilns. Water drains from the boat trestles.
    for u,v,rx,rz,tone in [(254,386,10,8,[96,49,38]),(274,370,7,8,[108,64,46]),
                            (252,136,8,6,[54,75,65]),(245,237,8,6,[73,68,64]),
                            (62,231,7,6,[103,74,51]),(64,244,5,4,[91,69,56]),
                            (58,256,5,9,[87,73,61]),(454,256,5,9,[87,73,61])]:
        r=np.hypot((x-u)/rx,(z-v)/rz)-.24*clod
        glaze(tone,smooth(1.4-r)*(.58+.52*dark))
    from front_basin import channel,heights
    bank=abs(x-channel(z))<19
    waterline=np.zeros_like(x)
    waterline[bank]=np.exp(-((heights(x[bank],z[bank])-5.21+.13*clod[bank])/.62)**2)
    glaze([52,52,39],waterline*(.95+.13*scratches))
    glaze([86,96,57],waterline*light)
    # Cool the open court beneath the timber galleries and the stone
    # piers. The stream under the crossings keeps its painted bed.
    from groundshade import shelter
    shadow = shelter(x,z,"weir",512,heights)
    shade = shadow.copy()
    shade[bank] *= smooth((heights(x[bank],z[bank])-4.81)/.59)
    glaze([30,39,46],shade)
    coverage=.67+.18*scratches
    return pigment/np.maximum(.00001,opacity[...,None]),opacity*coverage


def bake(path):
    # Each block has six samples across the cell and two guards.
    axis=(np.arange(1538)-.5)/3
    data=np.empty((1538,1538,4),dtype=np.uint8)
    for i in range(0,len(axis),64):
        x,z=np.meshgrid(axis,axis[i:i+64])
        tone,a=colour(x,z,weights(x,z))
        data[i:i+len(x)]=np.uint8(np.rint(np.dstack((tone,255*a)).clip(0,255)))
    t=np.arange(2048)
    guard=t//8*6+t%8
    Image.fromarray(data[np.ix_(guard,guard)]).save(path)


def dress(rows):
    from verges import place
    from wayside import GRAVEL,KERBS,LEAVES,WINDFALL

    rng=np.random.default_rng(4730)

    def patch(group,x,z,yaw,scale):
        x,z=round(float(x),3),round(float(z),3)
        y=sample(x,z)
        if y<5.25 or y>16:
            return
        if max(abs(sample(x+u,z+v)-y) for u,v in ((.75,0),(-.75,0),(0,.75),(0,-.75)))>.21:
            return
        place(rows,sample,"decor/wayside",str(rng.choice(group)),x,z,round(yaw,2),scale)

    for path in PATHS:
        for (a,b),(c,d) in zip(path,path[1:]):
            length=hypot(c-a,d-b)
            u,v=(c-a)/length,(d-b)/length
            yaw=degrees(atan2(-v,u))
            for t in np.arange(4,length,13.5):
                side=rng.choice([-1,1])
                x,z=a+u*t-6*v*side,b+v*t+6*u*side
                if min(court_edge(x,z,k) for k in COURTS)<-4:
                    continue
                patch(KERBS,x,z,yaw,1.37)
                patch(GRAVEL,x+1.1*u+v*side,z+1.1*v-u*side,yaw+23,1.61)
                patch(LEAVES,x-v*side,z+u*side,yaw+37,1.35)
    for x,z in [(58,236),(63,240),(61,250),(61,261),(66,257),(248,238),
                (263,246),(211,252),(212,261),(248,134),(257,135),(258,382),
                (252,381),(174,161),(172,169),(238,190),(241,198)]:
        for i in range(7):
            u,v=rng.uniform(-2.76,2.76,2)
            patch((GRAVEL,LEAVES,WINDFALL)[i%3],x+u,z+v,i*59,1.42)
