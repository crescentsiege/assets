"""Limestone shallows, crossing wakes and the lee of the upper landing posts."""
from functools import cache
from math import cos, sin, radians, hypot

import numpy as np
from PIL import Image

from country import LAKES
from land import P, inlet_x, lake_radius
from shallows import RUSHES, SHOALS
from verges import place

# Half-extents include a buried margin. The main sheet reaches up the
# inlet and under the bridge without a second overlapping water plane.
POOLS=[
    ("moon-quay",72,131,58,43,4.60,41,57,106,105),
    ("survey-pier",420,522,109,53,4.15,41,65,507,495),
    ("north-sounding",746,758,80,93,4.15,53,49,803,701),
]


@cache
def heights():
    return np.array(Image.open(P/"terrain/data/stillmere/height.png"),float)*(48/65535)


def bed(x,z):
    # Interpolate the two exported triangles of each 1.5 metre cell.
    h=heights()
    i,j=np.floor(np.asarray(x)/1.5).astype(int),np.floor(np.asarray(z)/1.5).astype(int)
    u,v=x/1.5-i,z/1.5-j
    k=np.where((i+j)%2==0,np.minimum(u,v),np.maximum(0,u+v-1))
    return h[j,i]*(1-u-v+k)+h[j,i+1]*(u-k)+h[j+1,i]*(v-k)+h[j+1,i+1]*k


def water():
    heights.cache_clear()
    sheets=[]
    for index,(name,a,b,w,h,level,rows,cols,px,pz) in enumerate(POOLS):
        res=((1024,1024),(512,1024),(1024,1024))[index]
        v,u=np.mgrid[0:1:complex(0,res[0]),0:1:complex(0,res[1])]
        x,z=a+w*(2*u-1),b+h*(1-2*v)
        wind=np.sin(.37*x+.41*z)*np.cos(.15*x-.56*z)
        r=np.hypot(x-px,z-pz)
        wave=np.sin(6.23*z-.98*x+1.53*wind+.56*np.cos(2.71*x))
        wake=np.sin(7.21*r+.54*wave)*np.clip(1.53-.097*r,0,1)
        depth=level-bed(x,z)+.027*wave+.019*wind
        dark=np.clip((depth-.04)/1.14,0,1)
        dark=dark*dark*(3-2*dark)
        far=([38,92,108],[42,105,127],[46,102,105])[index]
        rgb=(1-dark[...,None])*[153,179,136]+dark[...,None]*far
        foam=np.exp(-((depth-.061)/.042)**2)*(.72+.27*wind)
        sparkle=np.maximum(0,np.cos(7.12*z+2.3*x-.68*wave))**23
        crest=np.maximum(0,wave)**14*(.57+.42*wind)
        rgb+=(47*wake+74*foam+54*crest+29*sparkle+13*wind)[...,None]
        rgba=np.dstack((rgb,197+53*dark+58*foam))
        Image.fromarray(np.uint8(rgba.clip(0,255))).save(P/f"environment/water/{name}.png")
        vertices=[]
        for v in np.linspace(0,1,rows):
            for u in np.linspace(0,1,cols):
                x,z=a+w*(2*u-1),b+h*(1-2*v)
                alpha=round(179+76*float(np.clip((level-bed(x,z)+.09)/.68,0,1)))
                vertices.append(f'{{position=[{x:.6f},{level},{z:.6f}],colour={(alpha<<24)|0xffffff},'
                                f'uv=[{u:.7f},{v:.7f}]}}')
        sheets.append(f'[[water]]\nkind="pond"\nrows={rows}\ncolumns={cols}\n'
                      f'texture="environment/water/{name}.ktx2"\ncentre=[{a},{level},{b}]\n'
                      f'radius={hypot(w,h)+.5:.4f}\nceiling={level+.01:.3f}\nripple_limit=0.0005\n'
                      'vertices=[\n'+',\n'.join(vertices)+'\n]\n')
    return "\n".join(sheets)


def margin(rows):
    rng=np.random.default_rng(1334)
    def tuft(x,z,level,i,j):
        stone=i%4==1
        target=rng.uniform(.19,.35) if stone else rng.uniform(.097,.22)
        wet=np.flatnonzero(level-bed(x,z)>=target)
        if not len(wet) or wet[0]==0:
            return
        u,v=round(float(x[wet[0]]),3),round(float(z[wet[0]]),3)
        if min(u,v)<18.5 or min(hypot(u-p,v-q) for p,q in ((507,495),(803,701)))<3.7:
            return
        if stone:
            group,name="decor/shallows",SHOALS[(i+j)%len(SHOALS)]
            size=(level-bed(u,v)+rng.uniform(.09,.37))/.53
        else:
            group,name="decor/banks",str(rng.choice(RUSHES))
            size=rng.uniform(.93,1.71)
        place(rows,bed,group,name,u,v,int(rng.integers(360)),round(float(size),3))

    for index,(a,b,w,h) in enumerate([(72,137,50,35),*LAKES]):
        level=POOLS[index][5]
        for j,angle in enumerate(np.linspace(-175,178,28 if index else 22)):
            for i in range(5+j%4):
                t=radians(angle+(i-2)*(1.68 if index else 2.2)+rng.uniform(-.49,.49))
                radius=1 if index else lake_radius(t)
                r=np.linspace(radius+3/min(w,h),radius-11/min(w,h),183)
                tuft(a+w*r*cos(t),b+h*r*sin(t),level,i,j)
    # Short rushes under the parapet ends, outside the deck footprint.
    for side in (-1,1):
        for j,origin in enumerate((94,98,110,114)):
            for i in range(5):
                v=origin+i*.51
                x=inlet_x(v)+side*np.linspace(5,1,121)
                tuft(x,np.full_like(x,v),4.6,i,j)
