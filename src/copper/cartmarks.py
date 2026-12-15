"""Rusted fines, green drain stains and paired ruts on the mill roads."""
from math import atan2, degrees, hypot
import numpy as np

from sluices import ground, distance, ROUTES, pan_edge
from zones.hunting import noise


def smooth(t):
    u = np.clip(t,0,1)
    return u*u*(3-2*u)


def surface(x,z,weights):
    dirt,road,sludge,slag,grass = np.moveaxis(weights,-1,0)
    colour = np.zeros((*x.shape,3))
    opacity = np.zeros_like(x)

    def glaze(pigment,amount):
        f = np.clip(amount,0,1)
        colour[:] = colour*(1-f[...,None])+f[...,None]*pigment
        opacity[:] = opacity*(1-f)+f

    drift = 2*noise(x,z,8.3,1029)-1
    a = x+1.32*drift
    b = z+1.72*np.sin(.48*x+.31*z)
    debris = (noise(a,b,3.46,631)+.62*noise(x,z,.83,114)
              +.54*noise(x,z,1.51,471)+.39*drift-1.08)
    grit = .5+.22*np.cos(2.94*x-3.9*z)+.25*np.sin(x*5.01+z*3.14)
    dark = smooth(.57+1.41*debris)
    gold = smooth(-1.84*debris)
    glaze([89,46,29],dirt*dark*(.56+.23*grit))
    glaze([222,157,84],dirt*gold*.57)
    glaze([139,65,29],dirt*smooth(4*(debris-.41))*.87)
    glaze([47,49,44],slag*dark*.76)
    glaze([174,139,83],slag*gold*.59)
    glaze([66,77,31],grass*dark*.81)
    glaze([182,157,75],grass*gold*.65)
    # Green precipitate collects in shallow drains. Break up the field
    # of turquoise between the pump shed and the open settling pans.
    rim = pan_edge(x,z)
    dry = smooth((rim+.41)/2)
    glaze([133,97,66],sludge*dry*(.55+.28*gold))
    glaze([53,72,62],sludge*dark*.72)
    glaze([126,174,129],sludge*gold*.73)
    glaze([77,57,44],.63*np.exp(-((rim-1.71+.29*debris)/.83)**2))
    glaze([85,67,51],road*dark*.52)
    glaze([214,177,120],road*gold*.46)

    r = np.minimum.reduce([distance(x,z,line) for line in ROUTES])
    joint = abs(1.04-r+.17*debris+.12*drift)
    edge = r-3.13+.62*debris-.26*drift
    wear = (.55+.41*dark)*(.66+.37*grit)
    glaze([70,46,35],wear*np.exp(-(joint/.28)**2))
    glaze([205,169,118],(.23+.29*grit)*np.exp(-(r/.48)**2))
    glaze([79,53,37],(.59+.21*grit)*np.exp(-(edge/.71)**2))
    glaze([157,89,42],.47*np.exp(-((edge-.61)/.81)**2))
    for u,v,s in ((39,41,7),(47,49,5),(67,68,4.7),(133,96,8.5),
                  (143,101,5),(202,173,8),(199,189,6.5)):
        radial = np.hypot(x-u,z-v)
        glaze([74,59,43],.63*smooth((s+1.17-radial+drift)*.55))
        glaze([201,147,86],(.51+.39*grit)*smooth((s-radial-debris)*.72))
    # Break up the orange spoil with shade from the mill and
    # wash frames. Leave the green pans visible under their rims.
    from groundshade import shelter
    shadow = shelter(x,z,"copper",240,ground)
    glaze([32,35,42],shadow*smooth((rim+.38)/1.17))
    amount = opacity*smooth((234-np.maximum(x,z))/23)*(.67+.24*grit)
    return colour/np.maximum(opacity[...,None],.0001),amount


def dress(lines):
    from verges import place
    from wayside import GRAVEL, KERBS, LEAVES, WINDFALL
    from talus import CHIPS, HERBS
    rng = np.random.default_rng(8551)

    def scatter(family,x,z,yaw):
        group = "decor/downland" if family is CHIPS or family is HERBS else "decor/wayside"
        name = str(rng.choice(tuple(family)))
        if pan_edge(x,z)<1.32:
            return
        size = round(float(rng.uniform(.73,1.17)),2)
        place(lines,ground,group,name,round(x,2),round(z,2),round(yaw),size)

    for road in ROUTES:
        for (x,z),(u,v) in zip(road,road[1:]):
            length = hypot(u-x,v-z)
            dx,dz = (u-x)/length,(v-z)/length
            yaw = degrees(atan2(-dz,dx))
            for side in (-1,1):
                for s in np.arange(rng.uniform(.51,2.06),length,3.21):
                    offset = side*rng.uniform(2.83,3.45)
                    a,b = x+s*dx+offset*dz,z+s*dz-offset*dx
                    if min(distance(a,b,line) for line in ROUTES)<2.25:
                        continue
                    if rng.random()<.84:
                        scatter(GRAVEL,a,b,yaw)
                    if rng.random()<.73:
                        family = (CHIPS,HERBS,LEAVES)[int(rng.integers(3))]
                        scatter(family,a+.77*side*dz,b-.77*side*dx,yaw+49)
                    if rng.random()<.26:
                        scatter(WINDFALL,a-.91*side*dz,b+.91*side*dx,yaw+64)
                    if (b<58 or 119<a<152 or a>192) and rng.random()<.58:
                        scatter(KERBS,a,b,yaw)
    for u,v in ((36,42),(46,48),(67,68),(78,80),(132,100),(149,107),(204,177)):
        for i in range(12):
            a,b = rng.normal([u,v],[2.64,2.04])
            scatter((GRAVEL,CHIPS,HERBS,WINDFALL)[i%4],a,b,rng.uniform(0,360))
