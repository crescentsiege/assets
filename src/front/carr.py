"""Windswept crest trees and small river groves at the three crossings."""
import numpy as np

from front_basin import sample
from canopy import SNAGS
from woodlot import BEECH, FIR
from copse import BRAMBLES
from verges import place
from zones.groves import reserve, restrictions

ASPEN=("amber-stool","candle-pair","fan-stool","lantern","lost-leader","sickle","spire","wind-flag")


def species(family,index):
    name=tuple(family)[index%len(family)]
    return ("aspen" if family is ASPEN else "woodlot"),name


def skyline(stream):
    """Move trees off the steep outer rock to the upper lip and its foot."""
    previous=[]
    counts={}
    for item in stream:
        if not item.asset.startswith("obj/blocking/forest/"):
            yield item
            continue
        x,z=item.x,item.z
        edge=min(x,z,512-x,512-z)
        if edge>=41:
            yield item
            continue
        if edge<32:
            # A broken line just beyond the crest instead of individual
            # trunks sticking sideways out through the stone courses.
            d=10.3+1.74*np.sin(.39*(x+z))
            x,z=max(d,min(x,512-d)),max(d,min(z,512-d))
            if edge==item.x:
                x=d
            elif edge==512-item.x:
                x=512-d
            elif edge==item.z:
                z=d
            else:
                z=512-d
            if any((x-a)**2+(z-b)**2<4.7**2 for a,b in previous):
                continue
            previous.append((x,z))
        if edge>=32 and item.asset.endswith("low-coppice"):
            yield item
            continue
        n=int(item.yaw*10)
        if n%11==0:
            family=SNAGS
        elif n%3==0:
            family=ASPEN
        else:
            family=FIR if z>290 else BEECH
        group,name=species(family,n//7)
        height=(.76,1.23,1.01)[counts.get(name,0)%3]
        counts[name]=counts.get(name,0)+1
        scale=round(item.scale[0]*(.91 if edge<32 else .74),4)
        item.asset=f"obj/blocking/{group}/{name}"
        item.scale=(scale,scale*height,scale)
        item.x,item.z=x,z
        item.lift=-.21
        yield item


def groves(rows,walk):
    rng=np.random.default_rng(6431)
    blocked=~walk.copy()
    for a,b,c,d in restrictions('weir'):
        blocked[b:d+1,a:c+1]=True
    for u,v in ((64,256),(448,256),(53,249),(53,265),(51,276),(459,265),(459,249)):
        blocked[int(v)-5:int(v)+6,int(u)-5:int(u)+6]=True
    sites=[
        (52,234),(55,241),(58,228),(51,221),(55,271),(51,258),
        (184,164),(161,152),(176,177),(201,143),(198,209),(138,188),
        (206,242),(208,268),(230,239),(244,228),(263,232),(278,236),
        (232,116),(240,140),(269,145),(275,136),(267,118),(244,122),
        (243,370),(270,394),(241,392),(270,381),(238,199),(234,181),
        (277,188),(275,202),(268,180),(236,322),(281,316),(232,347),
        (462,231),(457,241),(459,258),(465,281),(326,168),(350,147),
        (322,251),(306,245),(305,273),(358,347),(334,389),(382,320),
    ]
    for i,(cx,cz) in enumerate(sites):
        for j in range(4):
            x,z=(cx,cz) if not j else rng.normal((cx,cz),(3.54,3.25))
            x,z=round(float(x),2),round(float(z),2)
            y=sample(x,z)
            if y<5.6 or y>13.8 or max(abs(sample(x+u,z+v)-y)
                                       for u,v in [(1,0),(-1,0),(0,1),(0,-1)])>.42:
                continue
            family=(ASPEN,BEECH,FIR,SNAGS)[(i+j)%4]
            group,name=species(family,i*3+j)
            turn=int(rng.integers(360))
            scale=round(float(rng.uniform(.94,1.53)),3)
            # Keep the bank overlooking the open channel free of trunks.
            if 234<x<246 and 190<z<198:
                continue
            if not reserve(walk,blocked,f"obj/blocking/{group}/{name}.glb",x,z,turn,scale):
                continue
            place(rows,sample,"blocking/"+group,name,x,z,turn,scale)
            a,b=round(x+.91*np.cos(turn),2),round(z+.91*np.sin(turn),2)
            place(rows,sample,"decor/thickets",tuple(BRAMBLES)[i%len(BRAMBLES)],a,b,turn,.96)
