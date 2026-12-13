"""A single depth painting for the ferry reach, with open moorings and a dry ford."""
import numpy as np
from PIL import Image
from land import bank, south, ground

LEVEL = 2.55
WIDTH, ROWS = 129, 25


def channel(folder):
    v,u = np.mgrid[0:1:complex(0,ROWS),0:1:complex(0,WIDTH)]
    x = u*(WIDTH-1)
    z = (1-v)*(bank(x)+3)+v*(south(x)-3)
    depth = LEVEL-ground(x,z)
    # Include both shores in the same UV rectangle, with the upstream
    # crossing and the two spits of gravel cutting back into the water.
    d = np.asarray(Image.fromarray(depth.astype('float32')).resize(
        (1024,256),Image.Resampling.BICUBIC))
    t,s = np.mgrid[0:1:256j,0:1:1024j]
    current = np.sin(125*t+3*np.sin(67*s-7*t)+.89*np.sin(178*s+8*t))
    gust = np.sin(97*s+13*t)*np.sin(29*t-36*s)
    depth_tint = d+.051*current+.033*gust
    f = np.clip((depth_tint-.17)/1.04,0,1)
    f = f*f*(3-2*f)
    edge = np.exp(-((depth_tint-.073)/.065)**2)*(.77+.23*gust)
    glint = np.maximum(0,current)**14*(.54+.46*gust)
    wake = np.maximum(0,np.sin(233*t+2*current+1.4*np.sin(157*s)))**12
    rgb = (1-f[...,None])*[123,180,139]+f[...,None]*[32,85,111]
    rgb += (12*gust+54*glint+28*wake+43*edge)[...,None]
    image = np.dstack((rgb,214+29*f+24*edge))
    Image.fromarray(np.uint8(np.clip(image,0,255))).save(folder/"sedge.png")
    for j,i in np.ndindex(depth.shape):
        opacity = round(139+116*float(np.clip((depth[j,i]+.03)/.52,0,1)))
        yield (f'{{position=[{i},{LEVEL},{z[j,i]:.5f}],colour={(opacity<<24)|0xffffff},'
               f'uv=[{u[j,i]:.7f},{v[j,i]:.7f}]}}')


def dress(rows):
    from verges import place
    from shallows import SHOALS, RUSHES
    # Start at both banks and follow the contour inwards to the first
    # submerged shelf. Keep the boarding ramp and the sounding staff clear.
    rng = np.random.default_rng(17123)
    for side,centres in ((1,(14,19,30,34,39,46,51,56,60,66,72,78,83,87,95,101,105)),
                         (-1,(16,23,31,38,45,54,62,69,77,88,94,101))):
        for k,cx in enumerate(centres):
            for j in range(3+k%3):
                x = round(cx+(j-1.35)*.92+rng.uniform(-.22,.22),3)
                edge = bank(x) if side==1 else south(x)
                stone = (j+k)%3==0
                target = rng.uniform(.24,.45) if stone else rng.uniform(.13,.28)
                z = edge-side*np.arange(-2.4,4,.035)
                d = LEVEL-ground(x,z)
                i = int(np.argmin(abs(d-target)))
                if abs(d[i]-target)>.025:
                    continue
                yaw = int(rng.integers(360))
                if stone:
                    group,name = "decor/shallows",SHOALS[(3*k+j+side)%6]
                    scale = (d[i]+rng.uniform(.14,.31))/.53
                else:
                    group,name = "decor/banks",RUSHES[(k+2*j+side)%6]
                    scale = rng.uniform(1.06,1.52)
                place(rows,ground,group,name,x,round(float(z[i]),4),yaw,round(float(scale),3))
