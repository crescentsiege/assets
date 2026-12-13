"""Two surveyed pools. Light over the silt shelf and ripples from the western float."""
from functools import cache
from math import cos, radians, sin

import numpy as np
from PIL import Image

from terrace.banks import P, POOLS

ROWS, COLUMNS = 41, 57
LEVELS = (7.32,8.43)


@cache
def heightmap():
    return np.asarray(Image.open(P/"terrain/data/terrace/height.png"),dtype=float)*(48/65535)


def bed(x,z):
    # The ledges are shallow enough that interpolating the authored height
    # function misses them. Sample the actual alternating terrain triangles.
    h = heightmap()
    i,j = np.floor(np.asarray(x)/1.5).astype(int),np.floor(np.asarray(z)/1.5).astype(int)
    u,v = x/1.5-i,z/1.5-j
    a,b,c,d = h[j,i],h[j,i+1],h[j+1,i],h[j+1,i+1]
    return np.where((i+j)%2==0,
                    np.where(u>=v,a+(b-a)*u+(d-b)*v,a+(d-c)*u+(c-a)*v),
                    np.where(u+v<=1,a+(b-a)*u+(c-a)*v,d+(c-d)*(1-u)+(b-d)*(1-v)))


def pools():
    for index,((a,b,w,h),level) in enumerate(zip(POOLS,LEVELS,strict=True)):
        v,u = np.mgrid[0:1:512j,0:1:512j]
        x,z = a+(2*u-1)*(w+2),b+(1-2*v)*(h+2)
        wind = np.cos(23*u-19*v)*np.sin(41*v+11*u)
        ripple = np.sin(186*v-28*u+.88*np.cos(49*u-27*v)+2.8*wind)
        d = np.hypot(x-(65,112)[index],z-(80,112)[index])
        rings = np.cos(13.4*d+.59*ripple)*np.clip(1.4-.18*d,0,1)
        depth = level-bed(x,z)+.023*wind+.015*ripple
        blend = np.clip((depth-.06)/.76,0,1)
        blend = blend*blend*(3-2*blend)
        crest = np.maximum(0,ripple)**15*(.53+.46*wind)
        foam = np.exp(-((depth-.047)/.036)**2)*(.68+.32*wind)
        glitter = np.maximum(0,np.sin(232*v+19*u-1.52*ripple+np.sin(67*u)))**23
        deep = ([47,105,122],[49,93,117])[index]
        rgb = (1-blend[...,None])*[143,173,128]+blend[...,None]*deep
        rgb += (9*wind+48*crest+68*foam+41*rings+24*glitter)[...,None]
        rgba = np.dstack((rgb,192+50*blend+53*foam))
        name = ("west-float","east-mast")[index]
        Image.fromarray(np.uint8(rgba.clip(0,255))).save(P/f"environment/water/{name}.png")
        verts = []
        for row in np.linspace(1,-1,ROWS):
            for col in np.sin(np.linspace(-1.546,1.546,COLUMNS)):
                s = row*np.sqrt(1-col*col)
                x,z = a+col*(w+2),b+s*(h+2)
                alpha = round(154+101*float(np.clip((level-bed(x,z)+.09)/.47,0,1)))
                verts.append(f'{{position=[{x:.5f},{level},{z:.5f}],colour={(alpha<<24)|0xffffff},'
                             f'uv=[{(1+col)/2:.7f},{(1-s)/2:.7f}]}}')
        yield (f'[[water]]\nkind="pond"\nrows={ROWS}\ncolumns={COLUMNS}\n'
               f'texture="environment/water/{name}.ktx2"\ncentre=[{a},{level},{b}]\n'
               f'radius={w+3}\nceiling={level+.01:.2f}\nripple_limit=0.0005\nvertices=[\n'
               +',\n'.join(verts)+'\n]')


def dress(rows):
    from shallows import RUSHES, SHOALS
    from verges import place
    rng = np.random.default_rng(8102)
    landings = ((-157,-134,-109,-94,-73,-45,-17,6,22,53,72,107,129,163),
                (-144,-116,-97,-62,-39,-8,12,29,57,79,96,119,146,172))
    for (a,b,w,h),level,beds in zip(POOLS,LEVELS,landings,strict=True):
        for j,angle in enumerate(beds):
            for i in range(4+j%4):
                theta = radians(angle+2.93*(i-2)+rng.uniform(-.92,.92))
                r = np.linspace(1.06,.63,171)
                x,z = a+w*r*cos(theta),b+h*r*sin(theta)
                stone = i%4==1
                depth = rng.uniform(.21,.39) if stone else rng.uniform(.087,.24)
                wet = np.flatnonzero(level-bed(x,z)>=depth)
                if not len(wet):
                    continue
                u,v = round(float(x[wet[0]]),3),round(float(z[wet[0]]),3)
                if stone:
                    group,name = "decor/shallows",SHOALS[(i+j)%len(SHOALS)]
                    size = (level-bed(u,v)+rng.uniform(.15,.39))/.53
                else:
                    group,name = "decor/banks",str(rng.choice(RUSHES))
                    size = rng.uniform(1.27,1.97)
                place(rows,bed,group,name,u,v,int(rng.integers(360)),round(float(size),3))
