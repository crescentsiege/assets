"""Still pools, ripple trains and the wetland fringe under the lamp crossings."""
from functools import cache
from math import radians, cos, sin

import numpy as np
from PIL import Image

from mire import P, POOLS, LAMP, distance

LEVEL = 2.83
ROWS, COLUMNS = 37, 49


@cache
def relief():
    return np.asarray(Image.open(P/"terrain/data/fen/height.png"),dtype=float)*(32/65535)


def bed(x,z):
    # Follow the alternating diagonals used for the 2 m terrain cells.
    h = relief()
    i,j = np.floor(np.asarray(x)/2).astype(int),np.floor(np.asarray(z)/2).astype(int)
    u,v = x/2-i,z/2-j
    a,b,c,d = h[j,i],h[j,i+1],h[j+1,i],h[j+1,i+1]
    return np.where((i+j)%2==0,
                    np.where(u>=v,a+(b-a)*u+(d-b)*v,a+(d-c)*u+(c-a)*v),
                    np.where(u+v<=1,a+(b-a)*u+(c-a)*v,d+(c-d)*(1-u)+(b-d)*(1-v)))


def water():
    for index,(a,b,w,h) in enumerate(POOLS,1):
        # Carry the rim into the bank. Keep the last two columns slightly
        # open so the end triangles have a strictly positive area.
        v,u = np.mgrid[0:1:512j,0:1:512j]
        x,z = a+(2*u-1)*(w+2),b+(1-2*v)*(h+2)
        breeze = np.cos(47*u+index)*np.sin(34*v-7*u)
        ripple = np.sin(144*v+12*u+2.31*np.sin(37*u+4*v)+.89*np.sin(81*u-17*v))
        shallow = LEVEL-bed(x,z)+.031*breeze+.027*ripple
        deep = np.clip((shallow-.14)/1.18,0,1)
        deep = deep*deep*(3-2*deep)
        glint = np.maximum(0,ripple)**15*(.47+.53*breeze)
        foam = np.exp(-((shallow-.075)/.059)**2)*(.65+.35*breeze)
        flecks = np.maximum(0,np.sin(271*v+2*ripple+np.cos(101*u)))**18
        rgb = (1-deep[...,None])*[112,172,133]+deep[...,None]*[38,83,103]
        rgb += (12*breeze+53*glint+63*foam+23*flecks)[...,None]
        rgba = np.dstack((rgb,223+17*deep+27*foam))
        name = f"lamp-pool-{index}"
        Image.fromarray(np.uint8(rgba.clip(0,255))).save(P/f"environment/water/{name}.png")

        t = np.sin(np.linspace(-1.538,1.538,COLUMNS))
        s = np.linspace(1,-1,ROWS)
        vertices = []
        for row in s:
            for col in t:
                r = row*np.sqrt(1-col*col)
                x,z = a+col*(w+2),b+r*(h+2)
                alpha = round(139+116*float(np.clip((LEVEL-bed(x,z)+.09)/.52,0,1)))
                vertices.append(f'{{position=[{x:.5f},{LEVEL},{z:.5f}],colour={(alpha<<24)|0xffffff},'
                                f'uv=[{(1+col)/2:.7f},{(1-r)/2:.7f}]}}')
        yield (f'[[water]]\nkind="pond"\nrows={ROWS}\ncolumns={COLUMNS}\n'
               f'texture="environment/water/{name}.ktx2"\ncentre=[{a},{LEVEL},{b}]\n'
               f'radius={w+3}\nceiling=2.84\nripple_limit=0.0005\nvertices=[\n'
               +',\n'.join(vertices)+'\n]')


def dress(lines):
    from shallows import RUSHES, SHOALS
    from verges import place
    rng = np.random.default_rng(5338)
    # Pick patches facing the crossing, divided by stretches of open water.
    arcs = ((-108,-76,-41,-13,4,21,64,94,138,169,191),
            (-129,-104,-68,-47,-11,7,69,94,119,146,187),
            (-114,-76,-41,-23,8,48,84,108,144,165))
    for (a,b,w,h),angles in zip(POOLS,arcs,strict=True):
        for j,mid in enumerate(angles):
            for i in range(4+j%4):
                angle = radians(mid+2.88*(i-2)+rng.uniform(-.74,.74))
                stone = i%4==1
                target = rng.uniform(.24,.46) if stone else rng.uniform(.095,.27)
                r = np.linspace(1.03,.67,159)
                xx = a+w*r*cos(angle)
                zz = b+h*r*sin(angle)
                hit = np.flatnonzero(LEVEL-bed(xx,zz)>=target)
                if not len(hit):
                    continue
                x,z = round(float(xx[hit[0]]),3),round(float(zz[hit[0]]),3)
                if distance(x,z,LAMP)<3.35:
                    continue
                if stone:
                    group,name = "decor/shallows",SHOALS[(i+j)%6]
                    size = (LEVEL-bed(x,z)+rng.uniform(.17,.41))/.53
                else:
                    group,name = "decor/banks",str(rng.choice(RUSHES))
                    size = rng.uniform(1.1,1.83)
                place(lines,bed,group,name,x,z,int(rng.integers(360)),round(float(size),3))
