"""Raised grey track, low wet margins and yellow tussocks over fine ash."""
from math import atan2, degrees, hypot

import numpy as np
from PIL import Image

from terrace.banks import WEST, EAST, distance, ground, shore, weights
from zones.hunting import FIELDS, noise, track_distance

FIELD = FIELDS["terrace"]


def smooth(t):
    u = np.clip(t,0,1)
    return u*u*(3-2*u)


def colour(x,z,layers):
    turf,track,silt,stone = np.moveaxis(layers,-1,0)
    colour = np.zeros((*x.shape,3))
    opacity = np.zeros_like(x)

    def glaze(tone,weight):
        a = np.clip(weight,0,1)
        colour[:] = colour*(1-a[...,None])+tone*a[...,None]
        opacity[:] = opacity*(1-a)+a

    drift = 2*noise(x,z,6.1,348)-1
    u,v = x+.51*drift,z+1.73*np.sin(.14*x+.42*z)
    cloud = noise(u,v,3.41,134)+.62*noise(u,v,1.16,478)+.35*noise(x,z,.71,93)-.98
    light = smooth(.21+1.49*cloud+.49*drift)
    dark = smooth(.31-1.66*cloud-.35*drift)
    grain = .41+.22*np.cos(2.96*x-3.74*z)+.19*np.sin(5.41*x+3.82*z)
    glaze([48,79,57],turf*(dark+.26*grain))
    glaze([183,170,85],turf*light)
    glaze([128,97,72],turf*smooth(4*cloud-.93))
    glaze([60,58,63],stone*(dark+.31*grain))
    glaze([190,167,116],stone*light)
    glaze([51,71,65],silt*(.3+.69*dark))
    glaze([116,150,117],silt*light)
    glaze([94,76,53],track*dark)
    glaze([219,185,125],track*(light+.24*grain))

    r = track_distance(FIELD,x,z)
    if z.flat[0]<192:
        mask = (x<192)&(z<192)
        a,b = x[mask],z[mask]
        if len(a):
            r[mask] = np.minimum.reduce([r[mask],distance(a,b,WEST),distance(a,b,EAST)])
            tide = np.zeros_like(x)
            tide[mask] = np.exp(-((shore(a,b)-1.87+.38*cloud[mask])/.93)**2)
            glaze([75,56,42],.86*tide)

    rut = r-1.05+.27*cloud+.14*drift
    rim = r-2.86-smooth((np.maximum(x,z)-171)/23)+.61*cloud
    glaze([64,44,33],(.46+.51*dark+.28*grain)*np.exp(-(rut/.38)**2))
    glaze([231,190,124],(.37+.29*light)*np.exp(-(r/.49)**2))
    glaze([79,60,39],(.53+.32*grain)*np.exp(-(rim/.78)**2))
    glaze([162,143,72],.6*np.exp(-((rim-.9)/.83)**2))
    for a,b,radius in ((20,38,6),(31,39,4),(48,50,4.5),(63,80,5),(111,119,5),
                       (158,139,5.5),(842,797,7),(700,895,6),(719,908,5)):
        if z.flat[0]>b+9 or z.flat[-1]<b-9:
            continue
        d = np.hypot(x-a,z-b)
        glaze([81,63,49],.73*smooth(.52*(radius-d+drift+1.67)))
        glaze([203,166,99],(.39+.45*grain)*smooth(.74*(radius-d+cloud)))
    # At distance the coarser slope can occlude the foot of the rock.
    # Match the ash underlayer to the mesh up to the edge of the scree.
    depth = np.minimum(np.minimum(x,z),np.minimum(FIELD["side"]-x,FIELD["side"]-z))
    shelf = smooth((22.3-depth+1.87*drift)/6.4)
    tone = np.array([124,118,107])+(17*drift+14*cloud+7*grain)[...,None]
    glaze(tone,shelf)
    # Keep the blue pools clear beneath the gauge frames.
    from groundshade import shelter
    # Keep the fine projection around the gauge pools. Blend into
    # the full field across the 24 m rise towards the survey camps.
    fine = smooth((236-np.maximum(x,z))/24)
    shadow = fine*shelter(x,z,"terrace",240,ground)
    shadow += (1-fine)*shelter(x,z,"terrace",int(FIELD["side"]),ground)
    glaze([34,40,50],shadow*smooth((shore(x,z)+.28)/1.1))
    intensity = .65+.32*grain
    return colour/np.maximum(.0001,opacity[...,None]),opacity*(intensity+(1-intensity)*shelf)


def bake(path):
    # Sample each 1.5 m cell at half-metre intervals and repeat a texel
    # from the neighbouring cells on each side to protect the joins.
    axis = (np.arange(2306)-.5)*.5
    image = np.empty((2306,2306,4),dtype=np.uint8)
    for j in range(0,len(axis),64):
        x,z = np.meshgrid(axis,axis[j:j+64])
        paint,amount = colour(x,z,weights(x,z))
        image[j:j+len(x)] = np.uint8(np.rint(np.dstack((paint,amount*255)).clip(0,255)))
    t = np.arange(3840)
    strips = t//5*3+t%5
    Image.fromarray(image[np.ix_(strips,strips)]).save(path)


def dress(lines):
    from soundings import OATS
    from wayside import GRAVEL, KERBS, LEAVES, WINDFALL
    from verges import place
    rng = np.random.default_rng(7392)

    def patch(family,x,z,yaw):
        if min(x,z)<15 or (max(x,z)<192 and shore(x,z)<.25):
            return
        group = "decor/seedheads" if family is OATS else "decor/wayside"
        name = str(rng.choice(tuple(family)))
        place(lines,ground,group,name,round(float(x),3),round(float(z),3),
              round(yaw,2),round(float(rng.uniform(.83,1.29)),3))

    for k,line in enumerate((WEST,EAST,FIELD["spur"],FIELD["road"])):
        for (x,z),(u,v) in zip(line,line[1:]):
            length = hypot(u-x,v-z)
            dx,dz = (u-x)/length,(v-z)/length
            yaw = degrees(atan2(-dz,dx))
            for t in np.arange(2,length,(5.9,7.4,8.9,21)[k]):
                sign = rng.choice((-1,1))
                for j in range(int(rng.integers(2,5))):
                    along = t+rng.uniform(-2.3,2.3)
                    w = sign*((2.56 if k<2 else 3.62)+rng.uniform(-.52,1.11))
                    family = (GRAVEL,LEAVES,OATS,WINDFALL)[j]
                    patch(family,x+along*dx-w*dz,z+along*dz+w*dx,yaw+rng.uniform(-49,49))

    # Broken steps mark some of the former survey pads. Keep the threshold
    # facing the beat of the road open between the two surviving corners.
    for x,z,yaw in [(20,39,40),(47,50,-16),(63,80,19),(111,119,-15),(158,139,-8),
                    (842,797,-43),(700,895,-38),(719,908,-33),(594,977,54)]:
        for side in (-1,1):
            for j in range(3):
                patch(KERBS,x+side*(1.84+j*.94),z+.33*j,yaw)
                patch(GRAVEL,x+side*(1.68+j*.9),z-.82,yaw+32*j)
                patch(LEAVES,x+side*(1.97+j*1.01),z+1.02,yaw-14*j)
