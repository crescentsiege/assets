"""Four still reaches below the court sills, with shoals fitted to the bed."""
from functools import cache
import tomllib

import numpy as np
from PIL import Image
from front_basin import P, channel
from shallows import SHOALS,RUSHES
from verges import place

SECTIONS=[("upper-reeds",25,103),("gauge-north",160,219),
          ("gauge-south",292,353),("lower-reeds",408,488)]
WIDTH=14
ROWS,COLS=81,33


@cache
def contour():
    return np.asarray(Image.open(P/"terrain/data/weir/height.png"),dtype=float)*(48/65535)


def bed(x,z):
    """Read the same alternating triangles as the sample used for props."""
    h=contour()
    i,j=np.floor(np.asarray(x)/2).astype(int),np.floor(np.asarray(z)/2).astype(int)
    u,v=x/2-i,z/2-j
    k=np.where((i+j)%2==0,np.minimum(u,v),np.maximum(0,u+v-1))
    return h[j,i]*(1-u-v+k)+h[j,i+1]*(u-k)+h[j+1,i]*(v-k)+h[j+1,i+1]*k


def pools():
    for name,start,end in SECTIONS:
        v,u=np.mgrid[0:1:1024j,0:1:512j]
        z=end-v*(end-start)
        x=channel(z)+WIDTH*(2*u-1)
        wind=np.cos(.76*x-1.13*z)+.38*np.sin(3.23*x+.61*z)
        wave=np.cos(5.6*z+1.28*x+2.34*wind+1.86*np.sin(.66*x))
        depth=5-bed(x,z)+.026*wave+.049*wind
        fade=np.clip((depth-.07)/1.63,0,1)
        fade=fade*fade*(3-2*fade)
        froth=np.exp(-((depth-.052)/.051)**2)*(.71+.22*wind)
        spark=np.maximum(0,wave)**12*(.36+.27*wind)
        riffle=np.maximum(0,np.sin(11.29*z+1.37*x+.72*wave+1.85*wind))**21
        rgb=[124,167,136]*(1-fade[...,None])+[34,83,109]*fade[...,None]
        rgb+=(8*wind+52*spark+62*froth+19*riffle)[...,None]
        paint=np.dstack((rgb,202+50*fade+53*froth))
        Image.fromarray(np.uint8(paint.clip(0,255))).save(P/f"environment/water/{name}.png")
        verts=[]
        for v in np.linspace(0,1,ROWS):
            z=end-v*(end-start)
            for u in np.linspace(0,1,COLS):
                x=channel(z)+WIDTH*(2*u-1)
                alpha=round(165+90*float(np.clip((5.04-bed(x,z))/.52,0,1)))
                verts.append(f'{{position=[{x:.5f},5,{z:.5f}],colour={(alpha<<24)|0xffffff},'
                             f'uv=[{u:.7f},{v:.7f}]}}')
        yield (f'[[water]]\nkind="pond"\nrows={ROWS}\ncolumns={COLS}\n'
               f'texture="environment/water/{name}.ktx2"\ncentre=[256,5,{(start+end)/2}]\n'
               f'radius={(end-start)/2+32}\nceiling=5.01\nripple_limit=0.0005\nvertices=[\n'
               +',\n'.join(verts)+'\n]')


def dress(rows):
    # Retire the original random reeds and shingle under deep water.
    for i in reversed(range(len(rows))):
        if not rows[i].startswith("shape"):
            continue
        ref=tomllib.loads(rows[i])["shape"]
        if not ref.startswith(("obj/decor/banks/","obj/decor/ashbed/",
                               "obj/decor/sedge/","obj/decor/spillway/")):
            continue
        x,y,z=tomllib.loads(rows[i+1])["position"]
        if y<6.69 and abs(x-channel(z))<15:
            assert rows[i-1]=="[[objects]]" and rows[i+3].startswith("scale")
            del rows[i-1:i+4]
    rng=np.random.default_rng(8552)
    for name,start,end in SECTIONS:
        for side in (-1,1):
            for j,mid in enumerate(np.linspace(start+10,end-10,11)):
                if (j+side)%5==0 and name!="gauge-north":
                    continue
                for k in range(4+j%3):
                    z=round(float(mid+.81*(k-2)+rng.uniform(-.24,.24)),3)
                    x=channel(z)+side*np.linspace(14,4,601)
                    stone=k==1 or (j%3==1 and k==3)
                    depth=rng.uniform(.24,.38) if stone else rng.uniform(.11,.22)
                    wet=np.flatnonzero(5-bed(x,z)>=depth)
                    if not len(wet):
                        continue
                    u=round(float(x[wet[0]]),3)
                    if stone:
                        group,asset="decor/shallows",SHOALS[(j+k+side)%len(SHOALS)]
                        scale=(5-bed(u,z)+rng.uniform(.19,.44))/.53
                    else:
                        group,asset="decor/banks",str(rng.choice(RUSHES))
                        scale=rng.uniform(.87,1.54) if (side<0 and 189<z<200) else rng.uniform(1.43,2.33)
                    place(rows,bed,group,asset,u,z,int(rng.integers(360)),round(float(scale),3))
