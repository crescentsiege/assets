"""Peat stains, cart ruts, bronze moss and reed litter along the old tow."""
from math import atan2, degrees, hypot
import numpy as np

from mire import DRY, LAMP, distance, ground, pool_edge
from zones.hunting import noise


def smooth(t):
    u = np.clip(t,0,1)
    return u*u*(3-2*u)


def surface(x,z,weights):
    grass,road,silt,moss,reed,sedges = np.moveaxis(weights,-1,0)
    colour = np.zeros((*x.shape,3))
    opacity = np.zeros_like(x)

    def glaze(pigment,amount):
        a = np.clip(amount,0,1)
        colour[:] = colour*(1-a[...,None])+a[...,None]*pigment
        opacity[:] = opacity*(1-a)+a

    warp = noise(x,z,7.2,471)*2-1
    a,b = x+1.62*warp,z+1.16*np.sin(.32*z+.26*x)
    pocket = (noise(a,b,3.3,874)+.64*noise(x,z,1.23,742)
              +.43*noise(x,z,.54,381)-1.04+.41*warp)
    blade = .47+.26*np.sin(3.99*x+.83*z)+.23*np.cos(2.23*x-4.79*z)
    wet = smooth(.58+1.81*pocket)
    sun = smooth(-1.82*pocket)
    glaze([40,70,53],(grass+sedges)*wet*(.44+.23*blade))
    glaze([181,154,75],grass*sun*.66)
    glaze([156,79,49],grass*smooth(4*(pocket-.61))*.83)
    glaze([53,49,34],(moss+reed)*wet*.78)
    glaze([186,129,66],moss*sun*.78)
    glaze([36,56,56],silt*wet*.69)
    glaze([91,129,99],silt*sun*.48)
    glaze([70,51,34],road*wet*.61)
    glaze([205,169,99],road*sun*.54)

    # The cart track divides around the pools. The last load of reeds
    # was set down at each end of the plank crossing.
    r = np.minimum.reduce([distance(x,z,path) for path in (DRY,LAMP[:2],LAMP[-2:])])
    wheel = abs(r-.99+.17*pocket-.12*warp)
    wear = (.39+.61*wet)*(.56+.35*blade)
    glaze([57,43,35],wear*np.exp(-(wheel/.27)**2))
    glaze([184,147,97],(.19+.23*blade)*np.exp(-(r/.51)**2))
    edge = r-2.88+.72*pocket+.23*warp
    glaze([69,61,32],(.42+.24*blade)*np.exp(-(edge/.76)**2))
    glaze([134,148,62],.46*np.exp(-((edge-.81)/.68)**2))
    for u,v,radius in ((34,49,5.7),(42,49,3.2),(46,145,3.9),(210,182,6.4),(201,178,3.2)):
        radial = np.hypot(x-u,z-v)
        glaze([73,57,36],.68*smooth((radius+1.12-radial+warp)*.61))
        glaze([187,141,84],(.53+.31*blade)*smooth((radius-radial-pocket)*.81))
    # Let the grass fibres and gravel show through the peat glaze.
    opacity *= .71+.14*blade
    colour *= (.71+.14*blade)[...,None]
    from reflections import bed, LEVEL
    wet_edge = bed(np.maximum(0,x),np.maximum(0,z))-LEVEL
    stain = smooth((1.37-wet_edge+.26*pocket)/.94)*smooth((wet_edge+.65)/.59)
    glaze([44,50,36],(.69+.26*blade)*stain)
    glaze([108,135,81],.53*np.exp(-((wet_edge-.14+.11*pocket)/.26)**2))
    # Catch the reed stacks and the feet of the raised plank paths
    # against the moss. Let the pools keep their reflected colour.
    from groundshade import shelter
    shadow = shelter(x,z,"fen",240,ground)
    glaze([25,35,39],shadow*(.78+.22*blade)*smooth((wet_edge+.17)/.52))
    return colour/np.maximum(opacity[...,None],.0001),opacity*smooth((233-np.maximum(x,z))/21)


def dress(lines):
    from verges import place
    from wayside import GRAVEL, LEAVES, WINDFALL, KERBS
    rng = np.random.default_rng(4186)

    def scatter(family,x,z,yaw):
        if pool_edge(x,z)<1.5:
            return
        name = str(rng.choice(family))
        size = round(float(rng.uniform(.75,1.24)),2)
        place(lines,ground,"decor/wayside",name,round(x,2),round(z,2),round(yaw),size)

    for route in (DRY,LAMP[:2],LAMP[-2:]):
        for (x,z),(u,v) in zip(route,route[1:]):
            length = hypot(u-x,v-z)
            dx,dz = (u-x)/length,(v-z)/length
            yaw = degrees(atan2(-dz,dx))
            for side in (-1,1):
                for t in np.arange(rng.uniform(.81,1.98),length,2.84):
                    d = side*rng.uniform(2.68,3.32)
                    a,b = x+t*dx+d*dz,z+t*dz-d*dx
                    if min(distance(a,b,LAMP),distance(a,b,DRY))<2.1:
                        continue
                    if rng.random()<.72:
                        scatter(GRAVEL,a,b,yaw)
                    if rng.random()<.64:
                        scatter(LEAVES,a+.59*side*dz,b-.59*side*dx,yaw+45)
                    if rng.random()<.33:
                        scatter(WINDFALL,a-.91*side*dz,b+.91*side*dx,yaw+38)
                    if (b<54 or 142<b<152 or a>193) and rng.random()<.46:
                        scatter(KERBS,a,b,yaw)
    for u,v in ((32,49),(37,48),(44,144),(53,57),(207,182),(201,180)):
        for j in range(17):
            a,b = rng.normal([u,v],[2.41,1.74])
            scatter((GRAVEL,WINDFALL,LEAVES)[j%3],a,b,rng.uniform(0,360))
