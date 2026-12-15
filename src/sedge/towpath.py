"""Ruts, trodden gravel, old flood lines and the pale margins of the boardwalk."""
from math import atan2, degrees, hypot
import numpy as np
from PIL import Image
from land import tow, ford_crest, weights

PATHS = [((89,40),(93,55),(94,64),(89,70)),
         ((104,55),(93,55),(85,57)),
         ((57,float(tow(57))),(53,58),(62,69))]


def smooth(t):
    u = np.clip(t,0,1)
    return u*u*(3-2*u)


def patina(x,z,w):
    # One field for the colour map and the close overlay. The town paint
    # falls away gradually before the approach to the ferry district.
    grass,shingle,silt,track,planks = np.moveaxis(w,-1,0)
    colour = np.zeros((*x.shape,3))
    opacity = np.zeros_like(x,dtype=float)
    def glaze(tint,amount):
        a = np.clip(amount,0,1)
        colour[:] = colour*(1-a[...,None])+a[...,None]*np.array(tint)
        opacity[:] = opacity*(1-a)+a

    wind = np.sin(.39*x+.31*z+1.37*np.sin(z*.32))
    swale = (.51*np.cos(.91*x+.56*z+1.16*np.sin(1.86*z))+.28*np.sin(.58*z-1.36*x)
             +.23*np.cos(2.37*x+.43*z)+.17*np.sin(z*3.16-x*2.3)+.32*wind)
    grain = .52+.23*np.cos(1.26*x+3.4*z)+.25*np.cos(4.6*x-.71*z)
    wet = smooth((swale+.21)*1.58)
    straw = smooth((-.16-swale)*2.1)
    glaze([40,65,43],grass*wet*(.51+.24*grain))
    glaze([175,151,76],grass*straw*.64)
    glaze([119,80,45],grass*smooth((swale-.57)*3.7)*.84)
    glaze([71,63,46],(shingle+silt)*wet*.71)
    glaze([187,162,117],(shingle+silt)*straw*.6)
    glaze([62,51,36],track*wet*.64)
    glaze([192,158,94],track*straw*.6)
    glaze([42,41,31],planks*wet*.67)
    glaze([212,182,133],planks*straw*.47)
    glaze([39,56,42],grass*smooth((.14-np.sin(x*.22+z*.17))*.94)*.41)

    dist = np.abs(z-tow(x)+.113*wind)
    edge = dist-2.09
    for path in PATHS:
        for (a,b),(u,v) in zip(path,path[1:]):
            dx,dz = u-a,v-b
            t = np.clip(((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz),0,1)
            verge = np.hypot(x-a-t*dx,z-b-t*dz)
            dist = np.minimum(dist,verge+.23)
            edge = np.minimum(edge,verge-1.51)
    road = smooth((x-8)/6)*smooth((125-x)/7)*(1-planks)
    glaze([60,46,26],road*(.64+.26*grain)*np.exp(-((dist-.82-.11*swale)/.32)**2))
    glaze([195,163,105],road*grain*.43*np.exp(-(dist/.46)**2))
    glaze([48,54,29],road*(.44+.27*grain)*np.exp(-((edge-.09+.28*swale)/.59)**2))
    glaze([118,126,56],road*.36*np.exp(-((edge-.64+.24*swale)/.68)**2))
    # Pale grit polished into the narrow ford carries the route across
    # the dark pockets between the stone shelves.
    upstream = smooth((45-z)/6)*smooth((z-14)/6)
    crossing = x-ford_crest(z)+.08*wind
    glaze([206,182,143],upstream*.57*np.exp(-((crossing+.19)/.85)**2))
    glaze([58,61,47],upstream*.62*np.exp(-((np.abs(crossing)-1.21+.16*swale)/.42)**2))
    joint = np.minimum(abs(x-22.16),abs(x-27.83))
    glaze([70,52,39],planks*.57*np.exp(-(joint/.55)**2))
    from land import ground
    from soundings import LEVEL
    tide = ground(x,z)-LEVEL
    wet = smooth((.68-tide+.11*swale)/.45)*smooth((tide+.54)/.37)
    glaze([36,53,39],wet*(.77+.12*grain)*smooth((46-z)/3))
    # Broken pale marl spills onto the steep bank opposite the ferry.
    # Strands of dark moss interrupt the scree above the wet margin.
    depth = np.minimum(x,z)
    run = smooth((16.1-depth+1.92*swale+wind)/6.2)
    bank = run*smooth((tide-.75)/2)*(1-track)*(1-planks)
    tint = np.array([120,112,93])+(22*swale+12*grain+6*wind)[...,None]
    glaze(tint,.91*bank)
    glaze([67,74,47],.72*bank*smooth((grain+swale-.76)*2.7))
    # Let the sheds, mooring posts and stacks cast cool shade on
    # the towpath. Keep the underwater paint clear below the waterline.
    from groundshade import shelter
    shadow = shelter(x,z,"sedge",152,ground)
    glaze([24,37,41],shadow*(.73+.27*grain)*smooth((tide+.18)/.46))
    fade = smooth((145-np.maximum(x,z))/25)
    # The local pigments end at the ferry. Fade in the outer field
    # through the same reach of the road, keeping the wet bank clear.
    tint,outer = outer_paint(x,z)
    amount = opacity*fade + outer
    rgb = colour*fade[...,None] + tint*outer[...,None]
    return rgb/np.maximum(.0001,amount[...,None]),amount


def outer_paint(x,z):
    from land import ground
    from groundshade import shelter
    fade = smooth((145-np.maximum(x,z))/25)
    from zones.roadside import yards
    shade=(1-fade)*shelter(x,z,"sedge",1024,ground)*.84
    wash,cover=yards("sedge",x,z,([157,129,87],[67,57,35],[99,121,49]))
    opacity=shade+(1-shade)*cover
    paint=wash*(1-shade[...,None])+np.array([24,37,41])*shade[...,None]
    return paint/np.maximum(opacity[...,None],1e-9),opacity


def bake(folder):
    # Paint the two unique samples of each cell once. Duplicate their
    # neighbours into the guard border before exporting the light map.
    axis = (np.arange(2050)-.5)/2
    pixels = np.zeros((2050,2050,4),np.uint8)
    for j in range(0,len(axis),96):
        x,z = np.meshgrid(axis,axis[j:j+96])
        patch = pixels[j:j+len(x)]
        rgb,amount = outer_paint(x,z)
        patch[...,:3] = np.uint8(np.rint(np.clip(rgb,0,255)))
        patch[...,3] = np.uint8(np.rint(amount*255))
    x,z = np.meshgrid(axis[:306],axis[:306])
    colour,opacity = patina(x,z,weights(x,z))
    pixels[:306,:306] = np.uint8(np.clip(np.rint(np.dstack([colour,255*opacity])),0,255))
    t = np.arange(4096)
    indices = t//4*2+t%4
    Image.fromarray(pixels[np.ix_(indices,indices)]).save(folder/"towpath.png")


def dress(rows):
    from verges import place
    from wayside import GRAVEL, LEAVES, WINDFALL, KERBS
    from land import ground
    rng = np.random.default_rng(8761)

    def add(choices,x,z,angle):
        name = str(rng.choice(choices))
        size = round(float(rng.uniform(.76,1.24)),2)
        place(rows,ground,"decor/wayside",name,round(x,2),round(z,2),round(angle),size)

    def borders(path,width,load):
        for (x,z),(u,v) in zip(path,path[1:]):
            length = hypot(u-x,v-z)
            dx,dz = (u-x)/length,(v-z)/length
            angle = degrees(atan2(-dz,dx))
            for side in (-1,1):
                for t in np.arange(rng.uniform(.1,1),length,1.93):
                    offset = side*(width+rng.uniform(-.27,.28))
                    a,b = x+t*dx+offset*dz,z+t*dz-offset*dx
                    if 21.7<a<28.1 and 39<b<51:
                        continue
                    if rng.random()<.82:
                        add(GRAVEL,a,b,angle)
                    if rng.random()<.71:
                        add(LEAVES,a+side*.47*dz,b-side*.47*dx,angle+47)
                    if load and rng.random()<.43:
                        add(KERBS,a+.18*dx,b+.18*dz,angle)
                    if rng.random()<.36:
                        add(WINDFALL,a-.81*side*dz,b+.81*side*dx,angle)

    borders([(x,tow(x)) for x in range(13,121,4)],2.11,True)
    for path in PATHS:
        borders(path,1.44,False)
    borders([(ford_crest(z),z) for z in range(17,42,3)],1.38,True)
    for x in (22.1,27.9):
        for z in np.arange(42,50,.89):
            add(GRAVEL,x,z,90)
            add(LEAVES,x+(.34 if x>25 else -.34),z+.34,90)
    for x,z,n in [(47,60,24),(53,66,29),(58,89,27),(52,94,25),(90,43,16),
                  (37,44,16),(84,52,14),(67,44,14),(110,34,15)]:
        for _ in range(n):
            a,b = rng.normal([x,z],[2.28,2.44])
            family = WINDFALL if rng.random()<.42 else LEAVES if rng.random()<.55 else GRAVEL
            add(family,a,b,rng.uniform(0,360))
