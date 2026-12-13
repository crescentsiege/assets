"""A peat backwater and the stock trail along its raised north bank."""
import numpy as np

WEST,EAST,LEVEL = 501,927,6.38
FORD = 707


def centreline(x):
    return 906 + 17*np.sin((x-520)/64) + 8*np.sin((x-520)/31)


def width(x):
    part = np.clip((x-WEST)/(EAST-WEST),0,1)
    return 12.2*np.sqrt(4*part*(1-part))*(.86+.13*np.cos(x/32))


def radius(x,z):
    half = np.maximum(width(x),1.0)
    end = np.maximum(np.maximum(WEST-x, x-EAST),0)
    return np.hypot((z-centreline(np.clip(x,WEST,EAST)))/half,end/8)


def channel(x,z,original):
    r = radius(x,z)
    bank = np.clip((r-.52)/.62,0,1)
    local = LEVEL-.47+1.07*bank
    # One gravel riffle connects the towpath to the nesting bank.
    ford = np.clip(1-(np.abs(x-FORD)-2.5)/9,0,1)
    local += ford*np.maximum(LEVEL-.09-local,0)
    blend = np.clip((r-1.16)/2.6,0,1)
    blend = blend*blend*(3-2*blend)
    land = local + blend*(original-local)
    # The netters levelled a patch of peat for the house and creel yard.
    yard = np.maximum(np.abs(x-519)/5.8, np.abs(z-936)/5.8)
    fade = np.clip((yard-1)/1.18,0,1)
    fade = fade*fade*(3-2*fade)
    return 6.52 + fade*(land-6.52)


def cover(x,z,original):
    r = radius(x,z)
    damp = np.clip((1.52-r)/.40,0,1)
    reed = np.clip((2.36-r)/.68,0,1)
    # Leave the dry-side towpath visible above the reed litter.
    road = original[...,1]
    reed *= 1-road
    wet = np.zeros_like(original)
    wet[...,2] = damp
    wet[...,4] = 1-damp
    return (1-reed[...,None])*original + reed[...,None]*wet


def water():
    vertices=[]
    for sign in (1,-1):
        for x in np.linspace(WEST+.25,EAST-.25,161):
            z=centreline(x)+sign*width(x)*1.03
            vertices.append(f'{{position=[{x:.4f},{LEVEL},{z:.4f}],colour=4294967295,uv=[{x/10:.4f},{z/10:.4f}]}}')
    middle=(WEST+EAST)*.5
    return (f'[[water]]\nkind="pond"\nrows=2\ncolumns=161\ntexture="environment/water/inkfen.ktx2"\n'
            f'centre=[{middle},{LEVEL},{centreline(middle):.4f}]\nradius=222\nceiling={LEVEL+.02}\n'
            'ripple_limit=0.00025\nvertices=['+','.join(vertices)+']')
