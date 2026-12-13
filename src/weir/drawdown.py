"""The long pool under both crossings, including the shallow gravel shelf."""
from functools import cache
import numpy as np
from PIL import Image
from kit import PACKAGE
from weir.basin import course
from shallows import RUSHES, SHOALS
from verges import place


@cache
def levels():
    return np.asarray(Image.open(PACKAGE/"terrain/data/spillway/height.png"),dtype=float)*(48/65535)


def bed(x,z):
    h=levels()
    i,j=np.floor(x).astype(int),np.floor(z).astype(int)
    u,v=x-i,z-j
    k=np.where((i+j)%2==0,np.minimum(u,v),np.maximum(0,u+v-1))
    return (h[j,i]*(1-u-v+k)+h[j,i+1]*(u-k)+h[j+1,i]*(v-k)+h[j+1,i+1]*k)


def channel():
    # Use a single texture over the sinuous water grid. Each column follows
    # the surveyed centre line and spans the two submerged edges.
    v,u=np.mgrid[0:1:256j,0:1:2048j]
    x=5+118*u
    z=course(x,True)+5.3*(1-2*v)
    gust=np.sin(.91*z+1.71*x)+.4*np.sin(4.5*z-1.13*x)
    ripple=np.cos(z*9.48-x*1.32+1.27*gust+1.83*np.cos(2.39*x))
    depth=2.7-bed(x,z)+.027*ripple+.046*gust
    shallow=np.clip(1-depth/1.58,0,1)
    shallow=shallow*shallow*(3-2*shallow)
    foam=np.exp(-((depth-.068)/.061)**2)*(.69+.21*gust)
    sun=np.maximum(0,ripple)**14*(.66+.21*gust)
    sparks=np.maximum(0,np.cos(15.1*z+4.8*x-1.28*ripple))**26
    light=1-.38*np.exp(-((x-96)/1.97)**4)-.21*np.exp(-((x-28)/1.6)**4)
    tint=[33,89,112]*(1-shallow[...,None])+[136,174,135]*shallow[...,None]
    tint+=(8*gust+52*sun+79*foam+24*sparks)[...,None]
    rgba=np.dstack((light[...,None]*tint,247-44*shallow+33*foam))
    Image.fromarray(np.uint8(rgba.clip(0,255))).save(PACKAGE/"environment/water/drawdown.png")
    vertices=[]
    for v in np.linspace(0,1,25):
        for u in np.linspace(0,1,129):
            x=5+118*u
            z=course(x,True)+5.3*(1-2*v)
            alpha=round(169+86*float(np.clip((2.74-bed(x,z))/.61,0,1)))
            vertices.append(f'{{position=[{x:.6f},2.7,{z:.6f}],colour={(alpha<<24)|0xffffff},'
                            f'uv=[{u:.7f},{v:.7f}]}}')
    return ('[[water]]\nkind="pond"\nrows=25\ncolumns=129\n'
            'texture="environment/water/drawdown.ktx2"\ncentre=[64,2.7,64]\nradius=69\n'
            'ceiling=2.71\nripple_limit=0.0005\nvertices=[\n'+',\n'.join(vertices)+'\n]\n')


def edge(rows):
    rng=np.random.default_rng(1964)
    for side in (-1,1):
        for j,mid in enumerate([15,20,24,32,38,46,52,58,68,77,85,91,101,107,113]):
            for k in range(3+j%4):
                x=round(float(mid+(k-2)*.74+rng.uniform(-.17,.17)),3)
                if min(abs(x-28),abs(x-96))<2.16:
                    continue
                z=course(x,True)+side*np.linspace(5,2,601)
                stone=k%4==1
                depth=rng.uniform(.19,.36) if stone else rng.uniform(.09,.2)
                wet=np.flatnonzero(2.7-bed(x,z)>=depth)
                if not len(wet):
                    continue
                v=round(float(z[wet[0]]),3)
                if stone:
                    group,name="decor/shallows",SHOALS[(j+k+side)%len(SHOALS)]
                    scale=(2.7-bed(x,v)+rng.uniform(.11,.29))/.53
                else:
                    group,name="decor/banks",str(rng.choice(RUSHES))
                    scale=rng.uniform(.88,1.25)
                place(rows,bed,group,name,x,v,47*j+33*k,round(float(scale),3))
