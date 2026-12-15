"""Embercut cart tracks, red oxide stains and chalk-filled joints in the paving."""
from math import atan2, degrees, hypot

import numpy as np

import country
from land import ground, distance, weights, terrain_sampler, ROUTES
from paving import smooth
from verges import place
from zones.hunting import noise


def cover(x,z):
    if z.flat[0]>192:
        return country.cover("embercut",x,z)
    return weights("embercut",x,z)


def kiln_ground(x,z):
    return ground("embercut",x,z)


def surface(x,z,layers):
    sand,flags,wash,rock=np.moveaxis(layers,-1,0)
    rgb=np.zeros((*x.shape,3))
    alpha=np.zeros_like(x)
    def glaze(colour,density):
        a=density.clip(0,1)
        rgb[:]=rgb*(1-a[...,None])+colour*a[...,None]
        alpha[:]=alpha*(1-a)+a

    grit=noise(x,z,1.16,661)+.64*noise(z,x,.71,143)-.82
    wind=2*noise(x,z,8.52,411)-1
    patch=2*noise(x+wind,z,3.53,380)-1
    stripe=np.cos(z*2.99-.29*x+2.37*wind+1.21*patch)
    light=smooth(.25+patch+.41*wind+.38*grit)
    dark=smooth(.19-.81*patch-.54*wind-.44*grit)
    glaze([158,84,59],sand*(dark+.18*stripe))
    glaze([227,169,101],sand*(light+.13*stripe))
    glaze([137,85,64],flags*(dark+.18*wind))
    glaze([248,196,127],flags*light)
    glaze([120,70,62],wash*dark)
    glaze([198,152,109],wash*(light+.17*stripe))

    # Iron veins run obliquely through the exposed slopes and break
    # below the pale beds. Carry the same pattern into the distant map.
    phase=.12*x-.07*z+.32*wind+.15*patch
    band=(np.sin(phase*6)+.22*np.sin(phase*31)+1.22)/2.44
    joint=np.exp(-((np.remainder(x+.23*z+wind*.74,11)-1)*2.03)**2)
    stone=[151,76,49]+band[...,None]*[69,74,52]+(13*grit-39*joint)[...,None]
    edge=np.minimum(np.minimum(x,z),np.minimum(country.SIDE-x,country.SIDE-z))
    glaze(stone,np.maximum(.83*rock,smooth((23.1-edge+wind)/6)))

    r=country.trail_distance("embercut",x,z)
    town=smooth((186-np.maximum(x,z))/23)
    if z.flat[0]<192:
        mask=(x<192)&(z<192)
        r[mask]=np.minimum(r[mask],distance(x[mask],z[mask],ROUTES["embercut"]))
    wheel=r-1.18+.23*grit+.21*wind
    verge=r-3.76+.56*patch+.31*wind
    glaze([102,56,43],(.72+.21*dark)*np.exp(-(wheel/.38)**2))
    glaze([234,190,119],.57*np.exp(-(r/.62)**2))
    glaze([132,66,40],(.61+.18*dark)*np.exp(-(verge/.88)**2))
    glaze([191,144,78],.58*np.exp(-((verge-1.1)/.79)**2))

    if z.flat[0]<178:
        # A brick border and groups of pale salt marks along the switchbacks.
        border=np.exp(-((r-2.67+.09*grit)/.38)**2)
        glaze([119,49,36],town*border)
        glaze([245,193,112],town*border*(np.cos(2*x+2*z)>.66))
        for a,b,radius in ((99,92,5.1),(113,95,6.4),(85,93,7.6),(135,116,5.67)):
            radial=np.hypot(x-a,z-b)
            angle=np.arctan2(x-a,z-b)
            glaze([139,68,46],np.exp(-((radial-radius)/.53)**2))
            glaze([225,174,104],np.exp(-((radial-radius+.32*np.cos(angle*12))/.28)**2))
        # Dark ground at the well foot and small spills on the approach.
        wet=np.hypot((x-99)/3.33,(z-92)/2.81)+.18*grit+.11*wind
        glaze([67,57,48],smooth((1.41-wet)*3.3))
        spill=np.hypot((x-98.42-.27*wind)/.95,(z-95.73)/2.36)
        glaze([92,73,60],smooth((1.12-spill-.32*grit)*2.42))
    # Shade the legs of the raised kilns and the baskets by the
    # cistern, keeping the red grit visible between their feet.
    from groundshade import shelter
    shadow = shelter(x,z,"embercut",country.SIDE,kiln_ground)
    glaze([46,34,36],shadow*(.82+.18*grit))
    # Bring the stone joints back through the road colour. Retain the
    # dark wheel marks, brick shoulders and damp stone round the cistern.
    protect=np.maximum(np.exp(-(wheel/.46)**2),np.exp(-((r-2.67)/.55)**2))
    protect=np.maximum(protect,smooth((5.7-np.hypot(x-99,z-92))/1.8))
    opacity=(.74+.19*grit)*(1-(.82-.36*protect)*flags*town)
    opacity += (1-opacity)*shadow*.58
    return rgb/np.maximum(.0001,alpha[...,None]),alpha*opacity


def sweep(rows):
    from wayside import KERBS, LEAVES, GRAVEL
    from badlands import GRASSES, DEBRIS
    rng=np.random.default_rng(9502)
    sample=terrain_sampler("embercut")
    for town,path in ((True,ROUTES["embercut"]),(False,country.ROADS["embercut"])):
        for (x,z),(u,v) in zip(path,path[1:]):
            length=hypot(u-x,v-z)
            dx,dz=(u-x)/length,(v-z)/length
            for t in np.arange(.81,length,2.6 if town else 6.9):
                a,b=x+t*dx,z+t*dz
                yaw=degrees(atan2(-dz,dx))
                side=int(rng.choice((-1,1)))
                for j,kit in enumerate((KERBS,GRAVEL) if town else (GRAVEL,GRASSES,LEAVES,DEBRIS)):
                    offset=side*((3.47,1.76)[j] if town else (3.41,5.68,6.87,4.56)[j])
                    offset+=rng.uniform(-.57,.57)
                    i,k=round(float(a-dz*offset),3),round(float(b+dx*offset),3)
                    group="seedheads" if kit is GRASSES else "spoil" if kit is DEBRIS else "wayside"
                    if town and abs(sample(i+.43,k)-sample(i-.43,k))>.26:
                        continue
                    size=round(float(rng.uniform(.52,.93) if town else rng.uniform(.88,1.26)),3)
                    place(rows,sample,"decor/"+group,str(rng.choice(kit)),i,k,yaw+19*j,size)
