"""Worn ribbons of harbour paving, survey trails and grass over lake marl."""
from math import hypot, atan2, degrees
import numpy as np
from PIL import Image

from country import trail_distance, lake_distance, ROADS, SIDE
from land import ground, distance, ROUTES, shore, terrain_sampler, weights
from zones.hunting import noise


def smooth(t):
    u=np.clip(t,0,1)
    return u*u*(3-2*u)


def cover(x,z):
    # Most tiles are entirely beyond the marina.
    if z.flat[0]>=192:
        from country import cover as country_cover
        return country_cover("stillmere",x,z)
    return weights("stillmere",x,z)


def harbour_ground(x,z):
    return ground("stillmere",x,z)


def surface(x,z,layers):
    grass,paved,shingle,stone=np.moveaxis(layers,-1,0)
    rgb=np.zeros((*x.shape,3))
    amount=np.zeros_like(x)
    def glaze(tone,density):
        a=np.clip(density,0,1)
        rgb[:]=rgb*(1-a[...,None])+tone*a[...,None]
        amount[:]=amount*(1-a)+a

    ripple=2*noise(x,z,7,142)-1
    dapple=noise(x+.83*ripple,z,2.6,823)+.63*noise(x,z,1.2,755)+.41*noise(x,z,.61,325)-1.02
    cool=smooth(.54+1.37*dapple+.29*ripple)
    chalk=smooth(.14-1.68*dapple-.14*ripple)
    grain=.49+.26*np.cos(3.07*x+4.01*z)+.23*np.sin(5.1*z-1.27*x)
    glaze([46,85,67],grass*(cool+.32*grain))
    glaze([175,159,76],grass*chalk)
    glaze([130,104,64],grass*smooth(3*dapple-1))
    glaze([74,89,97],stone*(cool+.23*grain))
    glaze([186,173,126],stone*chalk)
    glaze([63,94,88],shingle*cool)
    glaze([188,176,152],shingle*chalk)
    glaze([99,90,67],paved*(.52*cool+.27*grain))
    glaze([233,214,159],paved*chalk)

    town=smooth((180-np.maximum(x,z))/23)
    r=trail_distance("stillmere",x,z)
    water=lake_distance(x,z)
    if z.flat[0]<192:
        local=(x<192)&(z<192)
        u,v=x[local],z[local]
        r[local]=np.minimum(r[local],distance(u,v,ROUTES["stillmere"]))
        water[local]=shore(u,v)
        # Bands of blue slate inlaid with occasional brass lozenges. The
        # centre and outside corners of the route are rubbed pale by feet.
        glaze([224,213,173],town*np.exp(-(r/1.9)**2)*(.44+.42*grain))
        border=np.exp(-((r-2.52+.08*dapple)/.41)**2)*town
        glaze([49,79,88],border)
        glaze([211,167,80],border*(np.cos(x*2.92+z*1.13)>.53))
        glaze([84,96,76],town*smooth(.5+dapple)*np.exp(-((r-3.47)/.48)**2))
        for cx,cz,radius in ((44,91,3.62),(71,90,3.21),(114,109,3.76),(125,106,3.2),(145,119,4.1)):
            rad=np.hypot(x-cx,z-cz)
            angle=np.arctan2(z-cz,x-cx)
            glaze([216,194,137],.77*smooth(radius-rad))
            glaze([42,83,98],np.exp(-((rad-radius)/.39)**2))
            glaze([213,168,84],np.exp(-((rad-radius+.17*np.cos(angle*12))/.19)**2))

    rut=r-1.21+.27*dapple+.11*ripple
    glaze([75,56,35],(1-town)*(.46+.43*cool+.21*grain)*np.exp(-(rut/.43)**2))
    glaze([222,197,143],(1-town)*(.32+.36*chalk)*np.exp(-(r/.54)**2))
    edge=r-3.89+.81*dapple+.17*ripple
    glaze([73,70,44],(1-town)*(.51+.27*grain)*np.exp(-(edge/.87)**2))
    glaze([162,148,71],(1-town)*.51*np.exp(-((edge-1)/.86)**2))
    glaze([59,70,54],.81*np.exp(-((water-1.54+.36*ripple)/1.66)**2))
    glaze([164,154,103],.73*np.exp(-((water-4+.32*ripple+.43*dapple)/1.2)**2))
    depth=np.minimum(np.minimum(x,z),np.minimum(SIDE-x,SIDE-z))
    talus=smooth((24.2-depth+1.81*ripple)/7.1)
    glaze(np.array([139,141,122])+(18*ripple+19*dapple+9*grain)[...,None],talus)
    # Work across the whole field so the survey camps cast the
    # same soft ground shade as the waterfront warehouses.
    from groundshade import shelter
    shadow = shelter(x,z,"stillmere",SIDE,harbour_ground)
    shade = shadow*smooth((water+.52)/1.38)
    glaze([24,36,47],shade)
    # Preserve the fine joints and chips from the tile below the lighting.
    # The two slate borders still need their full contrast at street level.
    paving=town*paved*(1-.76*np.exp(-((r-2.52)/.48)**2))
    opacity=np.maximum(talus,(.64+.34*grain)*(1-.62*paving))
    opacity += (1-opacity)*shade*.61
    return rgb/np.maximum(.0001,amount[...,None]),amount*opacity


def paint(data,mats,cover=cover,surface=surface):
    from zones.overlays import distance_paint
    axis=(np.arange(2306)-.5)*.5
    image=np.empty((2306,2306,4),dtype=np.uint8)
    for j in range(0,len(axis),64):
        x,z=np.meshgrid(axis,axis[j:j+64])
        colour,alpha=surface(x,z,cover(x,z))
        image[j:j+len(x)]=np.uint8(np.rint(np.dstack((colour,alpha*255)).clip(0,255)))
    # Three half-metre samples and both neighbours guard each tile.
    t=np.arange(3840)
    strips=t//5*3+t%5
    Image.fromarray(image[np.ix_(strips,strips)]).save(data/"wear.png")
    far=distance_paint(mats,cover,surface,span=288,extent=2042)
    Image.fromarray(far).save(data/"far.png")


def verges(rows):
    from wayside import GRAVEL, KERBS, LEAVES, WINDFALL
    from verges import place
    from lakeroad import OATS
    rng=np.random.default_rng(8311)
    sample=terrain_sampler("stillmere")

    def scatter(family,x,z,yaw):
        if lake_distance(x,z)<1.8 or (max(x,z)<192 and shore(x,z)<.52):
            return
        group="decor/seedheads" if family is OATS else "decor/wayside"
        place(rows,sample,group,str(rng.choice(family)),round(x,3),round(z,3),yaw,
              round(float(rng.uniform(.71,1.21))*(.61 if max(x,z)<159 else 1),3))

    for town,path in ((True,ROUTES["stillmere"]),(False,ROADS["stillmere"])):
        for (x,z),(u,v) in zip(path,path[1:]):
            length=hypot(u-x,v-z)
            dx,dz=(u-x)/length,(v-z)/length
            for t in np.arange(1.4,length,2.32 if town else 6.41):
                a,b=x+t*dx,z+t*dz
                side=int(rng.choice((-1,1)))
                offset=side*rng.uniform(3.05,4.72) if town else side*rng.uniform(4.12,6.75)
                yaw=degrees(atan2(-dz,dx))
                if town and abs(a-106)<8:
                    continue
                scatter((KERBS if town else OATS),a-offset*dz,b+offset*dx,yaw)
                scatter(WINDFALL if town else GRAVEL,a-.61*offset*dz,b+.61*offset*dx,yaw+16)
                if not town:
                    scatter(LEAVES,a-offset*dz+dx,b+offset*dx+dz,yaw-37)
    for x,z in ((47,93),(70,88),(87,95),(119,111),(143,119),(506,490),(521,479),(818,699),(824,705)):
        for j in range(9):
            a,b=rng.normal((x,z),1.8)
            scatter((GRAVEL,WINDFALL,LEAVES)[j%3],a,b,j*97)
