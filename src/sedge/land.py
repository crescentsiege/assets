"""Sedge Ferry's two banks, towpath and soundings, in world metres."""
import numpy as np

BOARS = ((54,67),(62,70),(71,65))
SHEDS = ((85,57,-28,.94),(95,61,32,.81),(105,55,62,.73),(89,70,-12,.72))

def bank(x):
    return 38+4*np.sin(x/17)+2*np.cos(x/9)

def south(x):
    return bank(x)-18-5.7*np.exp(-((x-29)/21)**2)

def tow(x):
    return bank(x)+6.4+1.1*np.sin(x/8)

def bank_distance(x,z):
    return np.maximum(z-bank(x),south(x)-z)

def rim(x,z):
    edge=np.minimum(np.minimum(x,128-x),np.minimum(z,128-z))
    width=17+2.8*np.sin(.13*x+.15*z)
    t=np.clip((width-edge)/(width-3),0,1)
    shoulder=t*t*(3-2*t)
    return shoulder*(9.0+2.3*np.cos(.095*x-.11*z)+1.3*np.sin(.16*z+.19*x))

def ford_crest(z):
    return 111+2.5*np.sin(z*.16)

def ford(x,z):
    centre=ford_crest(z)
    outside=np.maximum(0,np.maximum(z-bank(x)-2,south(x)-2-z))
    return np.clip(1-abs(x-centre)/4.9,0,1)*np.exp(-(outside/5)**2)

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zones.boundaries import outer_bank
from zones import hunting

def town_ground(x,z):
    dry=bank_distance(x,z)
    shelf=np.clip(dry/5,-1,1)
    back=np.clip((dry-11)/40,0,1)
    hills=back*(4+.9*np.cos(x/10)+2*np.sin(x/12+z/7))
    for cx,cz,rx,rz,h in ((18,90,17,15,9),(53,96,14,9,8),(95,92,15,11,10),(116,61,10,16,4.5)):
        hills+=h*np.exp(-((x-cx)/rx)**2-((z-cz)/rz)**2)*back
    marsh=np.exp(-((x-28)/23)**4-((z-south(x))/5)**4)
    ridges=.78*np.sin(.52*x+.37*z)+.46*np.cos(.29*x-.69*z)
    height=np.maximum(.22,2.48+1.60*shelf+.18*np.cos(x/10)+.18*np.sin(z/8)+hills+marsh*ridges+2.8*ford(x,z)+rim(x,z))
    # Carry the gravel apron from the ford crest into the rim over the shallow pocket.
    back_of_ford=np.clip((x-ford_crest(z))/1.5,0,1)
    apron=3.25+.06*(x-ford_crest(z))
    base = height+back_of_ford*np.maximum(apron-height,0)
    return outer_bank(x, z, base, 128, 7, 33, (3, 56))

def path_segment(x,z,start,end,width):
    ax,az=start;bx,bz=end
    dx,dz=bx-ax,bz-az
    t=np.clip(((x-ax)*dx+(z-az)*dz)/(dx*dx+dz*dz),0,1)
    return np.clip((width-np.hypot(x-ax-t*dx,z-az-t*dz))/.9,0,1)

def town_cover(x,z):
    """Independent continuous material cover for near-cell corners and far-map samples."""
    d=z-bank(x)
    dist=bank_distance(x,z)
    scree=np.clip((4.7-dist+.58*np.sin(x*.32))/3,0,1)
    silt=np.clip((1.4-dist)/2,0,1)
    road=np.clip((2.3-abs(z-tow(x)))/1.4,0,1)
    road*=np.clip((np.minimum(x,128-x)-7)/9,0,1)
    for a,b in [((89,40),(93,55)),((93,55),(94,64)),((94,64),(89,70)),
                ((93,55),(104,55)),((93,55),(85,57)),((57,tow(57)),(53,58)),((53,58),(62,69))]:
        road=np.maximum(road,path_segment(x,z,a,b,1.55))
    deck=np.clip((4-abs(x-25))/1.2,0,1)*np.clip((5.8-abs(d-4.6))/1.3,0,1)
    result=np.stack(((1-road)*(1-deck)*(1-scree),(1-road)*(1-deck)*scree*(1-silt),
                     (1-road)*(1-deck)*scree*silt,road*(1-deck),deck),axis=-1)
    rooting=np.zeros_like(x,dtype=float)
    for cx,cz in BOARS:
        distance=((x-cx)/5.7)**2+((z-cz)/3.9)**2
        rooting=np.maximum(rooting,np.clip(1.55-distance+.28*np.cos(.85*x+.62*z),0,1))
    gravel=np.clip(ford(x,z)*1.9,0,1)
    for cx,cz,r in ((18,90,8),(53,96,7),(95,92,8),(112,71,6),(45,21,4),(76,19,5)):
        gravel=np.maximum(gravel,np.clip(1.2-((x-cx)/r)**2-((z-cz)/(.66*r))**2+.18*np.sin(x*.76+z*.53),0,1))
    result*=1-gravel[...,None]
    result[...,1]+=gravel
    result*=1-rooting[...,None]
    result[...,2]+=rooting
    return result

def ground(x,z):
    return hunting.height("sedge", x, z, town_ground)


def weights(x,z):
    return hunting.weights("sedge", x, z, town_cover)
