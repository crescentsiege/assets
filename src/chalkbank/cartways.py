"""Lime dust, wheel marks and flint gravel on the two routes up the cut."""
from math import atan2, degrees, hypot
import numpy as np

from basin import ROUTES, cover, distance, ground


def smooth(value):
    u = np.clip(value,0,1)
    return u*u*(3-2*u)


def surface(x,z,weights):
    """A shared field for the stamped wheel marks and the distant painting."""
    grass,track,chalk,shore,soot,thyme = np.moveaxis(weights,-1,0)
    grass = grass+thyme
    colour = np.zeros((*x.shape,3))
    opacity = np.zeros_like(x)

    def glaze(pigment,amount):
        u = np.clip(amount,0,1)
        colour[:] = colour*(1-u[...,None])+u[...,None]*np.array(pigment)
        opacity[:] = opacity*(1-u)+u

    from zones.hunting import noise
    drift = 2*noise(x,z,9,942)-1
    u = x+2*drift+noise(x,z,2.6,938)
    v = z+1.89*np.sin(x*.35+z*.28)
    pockets = (.98*noise(u,v,3.5,471)+.69*noise(x,z,1.35,559)
               +.51*noise(x,z,.54,87)-1.09+.46*drift)
    grit = .47+.28*np.cos(1.95*x-5.3*z)+.25*np.sin(3.1*x+4.6*z)
    wet = smooth(.65+1.46*pockets)
    sun = smooth(-1.75*pockets)
    glaze([49,73,39],grass*wet*(.35+.19*grit))
    glaze([186,159,87],grass*sun*.47)
    glaze([146,95,61],grass*smooth(4*(pockets-.66))*.86)
    glaze([89,82,71],chalk*wet*(.43+.22*grit))
    glaze([157,139,107],chalk*sun*.6)
    glaze([57,49,42],(shore+soot)*wet*.74)
    glaze([149,131,93],(shore+soot)*sun*.64)
    glaze([78,53,34],track*wet*.43)
    glaze([225,192,123],track*sun*.37)

    # Two ruts separated by a crown of compacted lime. Damp soil collects
    # between the tyre and the grass, especially on the outer bends.
    r = np.minimum.reduce([distance(x,z,line) for line in ROUTES])
    crossing = np.minimum.reduce([np.hypot(x-a,z-b) for a,b in (ROUTES[0][0],ROUTES[1][0],ROUTES[2][0])])
    wear = (.08+.92*smooth((crossing-1.8)/5))*(.48+.52*wet)
    wheel = abs(r-1.03+.19*pockets+.09*drift)
    glaze([91,68,53],wear*(.42+.25*grit)*np.exp(-(wheel/.26)**2))
    glaze([208,182,136],(.17+.15*grit)*np.exp(-(r/.42)**2))
    edge = r-3.04+.64*pockets+.18*drift
    glaze([68,63,33],(.27+.17*grit)*np.exp(-(edge/.69)**2))
    glaze([138,151,69],.34*np.exp(-((edge-.64)/.71)**2))
    for a,b,s in ((52,43,6),(84,103,3.3),(108,135,3.6),(165,109,7),(176,184,3.7)):
        radial = np.hypot(x-a,z-b)
        glaze([105,73,38],.64*smooth((s+.86-radial+drift)*.58))
        glaze([216,196,146],(.54+.32*grit)*smooth((s-radial-pockets)*.85))
    # Follow the surveyed height instead of assuming the high-water
    # line has a constant offset from the cart road.
    from inlet import bed, LEVEL
    level = bed(np.clip(x,0,240),np.clip(z,0,240))-LEVEL
    tide = smooth((39-z)/3)*smooth((211-x)/6)
    dark = smooth((1.22-level+.19*pockets)/.87)*smooth((level+.67)/.63)
    glaze([46,54,45],tide*dark*(.72+.22*grit))
    glaze([119,155,113],tide*.41*np.exp(-((level-.19+.07*pockets)/.27)**2))
    # The walls and sleds cool the chalk beneath them. Taper off at
    # the waterline where the inlet paint takes over.
    from groundshade import shelter
    shadow = shelter(x,z,"chalkbank",240,ground)
    glaze([43,44,48],shadow*(.76+.24*grit)*(1-tide+tide*smooth((level+.21)/.52)))
    return colour/np.maximum(opacity[...,None],.0001),opacity*smooth((235-np.maximum(x,z))/24)


def field():
    from zones import overlays
    return overlays.shade_field("chalkbank",ground,235,24,(43,44,48),
                                tints=([202,184,147],[93,74,59],[114,135,69]))


def bake(folder):
    from zones import overlays
    overlays.bake(folder/"cartways.png",cover,surface,field=field())


def distance_paint(mats):
    from zones import overlays
    return overlays.distance_paint(mats,cover,surface,field=field())


def dress(rows):
    from verges import place
    from wayside import GRAVEL, LEAVES, WINDFALL, KERBS
    from talus import HERBS, CHIPS
    rng = np.random.default_rng(4937)

    def scatter(family,x,z,yaw):
        name = str(rng.choice(tuple(family)))
        group = "decor/downland" if name in HERBS or name in CHIPS else "decor/wayside"
        scale = round(float(rng.uniform(.74,1.28)),2)
        place(rows,ground,group,name,round(x,2),round(z,2),round(yaw),scale)

    for line in ROUTES:
        for (x,z),(u,v) in zip(line,line[1:]):
            length = hypot(u-x,v-z)
            dx,dz = (u-x)/length,(v-z)/length
            yaw = degrees(atan2(-dz,dx))
            for side in (-1,1):
                for t in np.arange(rng.uniform(.38,1.34),length,2.46):
                    edge = side*rng.uniform(2.74,3.38)
                    a,b = x+dx*t+edge*dz,z+dz*t-edge*dx
                    if min(distance(a,b,route) for route in ROUTES)<2.05:
                        continue
                    if rng.random()<.78:
                        scatter(GRAVEL,a,b,yaw)
                    if rng.random()<.68:
                        scatter(LEAVES if rng.random()<.58 else HERBS,a+side*.66*dz,b-side*.66*dx,yaw+39)
                    if rng.random()<.31:
                        scatter(WINDFALL,a-.94*side*dz,b+.94*side*dx,yaw+22)
                    if 102<b<148 and rng.random()<.44:
                        scatter(KERBS,a,b,yaw)
    for u,v in ((46,39),(54,45),(86,102),(165,112),(112,134),(176,185),(130,157)):
        for i in range(18):
            x,z = rng.normal((u,v),(2.72,2.31))
            family = (GRAVEL,GRAVEL,CHIPS,WINDFALL,LEAVES)[i%5]
            scatter(family,x,z,rng.uniform(0,360))
