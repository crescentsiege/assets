"""Broken curbs, gravel, verge weeds and windblown leaf drifts for Bellwater."""
from math import atan2, cos, degrees, hypot, pi, sin
import numpy as np

from landscape import ground, distance, ROAD, TRAIL
from banks import small_shape
from escarpment import ATLAS, Bedding, SHALE, SHADE, OCHRE, TURF
from meadow_plants import Plants, TEXTURE
from verges import place

SEED = 7213
KERBS = ("dropped-kerb","rim-course","twin-setts","stepping-ends","split-run","broken-sill")
GRAVEL = ("lost-slate","rill-chips","rain-scatter","bare-chalk","wheel-gravel","shale-bed")
LEAVES = ("sorrel","goosefoot","wild-chive","gold-star","shepherds-cup","dandelion")
WINDFALL = ("autumn-beech","red-dock","catkin-litter","fir-mulch")


def cobble(m,rng,x,z,w,d,h,n,slot):
    # Individual stones taper into the surface, with a chipped bevel.
    phase = rng.uniform(0,.45)
    turn = phase+np.arange(n)*2*pi/n
    shape = rng.uniform(.84,1.13,n)
    def band(size,height):
        return [(x+w*k*size*sin(t),height+.018*cos(2*t+phase),
                 z+d*k*size*cos(t)) for t,k in zip(turn,shape)]
    foot,edge,top = band(.92,-.17),band(1,h*.64),band(.82,h)
    offset = rng.random(2)
    for i in range(n):
        m.facet([foot[i-1],foot[i],edge[i],edge[i-1]],SHADE,offset)
        m.facet([edge[i-1],edge[i],top[i],top[i-1]],slot,offset)
        m.facet([top[i-1],top[i],(x,h+.012,z)],slot,offset)


def drift(m,rng,kerb,index):
    if kerb:
        for i in range(4):
            if i==index:
                continue
            cobble(m,rng,i*.42-.63,rng.uniform(-.06,.06),.236,rng.uniform(.13,.23),
                   rng.uniform(.072,.16),6+i%2,(SHALE,SHADE,OCHRE,SHALE)[i])
    else:
        for i in range(index+3):
            cobble(m,rng,rng.uniform(-.63,.63),rng.uniform(-.28,.28),
                   rng.uniform(.085,.19),rng.uniform(.075,.14),
                   rng.uniform(.064,.124),5,(SHALE,OCHRE,SHADE)[i%3])
    yield
    for _ in range(12):
        r = rng.uniform(.032,.081)
        cobble(m,rng,rng.uniform(-.96,.96),rng.uniform(-.37,.37),1.31*r,r,.89*r,
               5,int(rng.choice([SHALE,OCHRE,SHADE,TURF])))
    yield


def rosette(m,rng,index,litter):
    for phase in range(2):
        for k in range(6+index):
            x,z = rng.uniform(-.83,.83),rng.uniform(-.28,.28)
            a = rng.uniform(0,2*pi)
            if litter:
                for i in range(4):
                    px,pz = x+.14*cos(i),z+.14*sin(i)
                    m.leaf(px,-.024,pz,a+i*1.69,rng.uniform(.13,.26),
                           .047+.008*index,rng.uniform(.05,.11),int(rng.choice([1,4,6])))
                continue
            h = rng.uniform(.119,.29)+.04*index
            for j in range(9):
                m.leaf(x,-.05,z,a+j*2.4,rng.uniform(.12,.26),
                       .019+.006*(index%3),h*rng.uniform(.61,1.16),j%3)
            if k%3==0:
                m.leaf(x,-.04,z,a,.08,.008,h+.09,7)
                if index%2==0:
                    m.head(x+.08*cos(a),h+.038,z+.08*sin(a),a,index==0)
                else:
                    for j in range(6):
                        m.leaf(x+.08*cos(a),h+.04,z+.08*sin(a),a+j*pi/3,.053,.021,.038,6)
        yield


def build():
    rng = np.random.default_rng(SEED)
    for names in (KERBS,GRAVEL):
        for i,name in enumerate(names):
            m = Bedding()
            small_shape(name,m,drift(m,rng,names==KERBS,i),ATLAS,"wayside")
    for names in (LEAVES,WINDFALL):
        for i,name in enumerate(names):
            m = Plants()
            small_shape(name,m,rosette(m,rng,i,names==WINDFALL),TEXTURE,"wayside")


def dress(rows):
    rng = np.random.default_rng(SEED)
    def scatter(family,x,z,yaw):
        if min(x,z)<15:
            return
        name = str(rng.choice(family))
        scale = round(float(rng.uniform(.83,1.12)),2)
        place(rows,ground,"decor/wayside",name,round(x,2),round(z,2),round(yaw),scale)

    # Interrupted stone apron around the green. Skip the approach roads.
    for a in np.arange(0,2*pi,.218):
        x,z = 32+8.19*cos(a),36+6.73*sin(a)
        if distance(x,z,ROAD)<2.3 or distance(x,z,TRAIL)<1.25:
            continue
        yaw = degrees(atan2(-6.73*cos(a),-8.19*sin(a)))
        scatter(KERBS,x,z,yaw)
        scatter(LEAVES,x+.32*cos(a),z+.32*sin(a),yaw)
        scatter(GRAVEL,x-.39*cos(a),z-.39*sin(a),yaw)

    for route in (ROAD,TRAIL):
        trail = route==TRAIL
        for (x,z),(u,v) in zip(route,route[1:]):
            length = hypot(u-x,v-z)
            dx,dz = (u-x)/length,(v-z)/length
            yaw = degrees(atan2(-dz,dx))
            for side in (-1,1):
                for s in np.arange(.87,length,1.91):
                    a,b = x+s*dx,z+s*dz
                    if hypot((a-32)*.82,b-36)<7.4:
                        continue
                    lip = (1.34 if trail else 2.18)+rng.uniform(-.15,.18)
                    ax,bz = a+side*lip*dz,b-side*lip*dx
                    if not trail and rng.random()<.72:
                        scatter(KERBS,ax,bz,yaw)
                    if rng.random()<.86:
                        scatter(GRAVEL,ax-.29*side*dz,bz+.29*side*dx,yaw+rng.uniform(-20,20))
                    if rng.random()<.88:
                        dist = rng.uniform(.16,.67)
                        scatter(LEAVES,ax+side*dist*dz,bz-side*dist*dx,yaw)
                    if trail:
                        scatter(WINDFALL,a+.58*side*dz,b-.58*side*dx,yaw)
    for a,b,yaw,n in [(24,32,74,3),(31,32,0,5),(30,42,0,4),(36,35,-30,3),
                      (51,34,7,5),(50,37,28,3),(65,25,-53,4),(63,27,-42,4),
                      (31,60,-85,5),(39,71,-40,4),(73,78,-41,4),(76,81,0,4)]:
        for i in range(n):
            along = 1.36*i+rng.uniform(-.53,.53)
            x = a+along*cos(yaw*pi/180)+rng.uniform(-.89,.89)
            z = b-along*sin(yaw*pi/180)+rng.uniform(-.84,.84)
            if i%3!=1:
                scatter(GRAVEL,x,z,yaw+rng.uniform(-75,75))
            if i%2 or a>=50:
                scatter(LEAVES,x+rng.uniform(-.78,.72),z+rng.uniform(-.8,.69),
                        yaw+rng.uniform(-82,82))


if __name__=="__main__":
    build()
