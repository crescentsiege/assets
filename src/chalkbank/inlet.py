"""The flint inlet below the wharf, from the same triangles the survey uses."""
from functools import cache

import numpy as np
from PIL import Image

from basin import P

LEVEL = 2.90
WIDTH, ROWS = 193, 21


@cache
def relief():
    return np.asarray(Image.open(P/"terrain/data/chalkbank/height.png"),dtype=float)*(64/65535)


def bed(x,z):
    h = relief()
    i,j = np.floor(np.asarray(x)/2).astype(int),np.floor(np.asarray(z)/2).astype(int)
    u,v = x/2-i,z/2-j
    a,b,c,d = h[j,i],h[j,i+1],h[j+1,i],h[j+1,i+1]
    return np.where((i+j)%2==0,
                    np.where(u>=v,a+(b-a)*u+(d-b)*v,a+(d-c)*u+(c-a)*v),
                    np.where(u+v<=1,a+(b-a)*u+(c-a)*v,d+(c-d)*(1-u)+(b-d)*(1-v)))


def pond(folder):
    # The two rows of the former strip ran inland, leaving the upper
    # surface back-facing. Advance columns east and rows towards -Z.
    z,x = np.mgrid[38:17:-1,12:205]
    depth = LEVEL-bed(x,z)
    u = (x-12)/(WIDTH-1)
    v = (38-z)/(ROWS-1)
    t,s = np.mgrid[0:1:256j,0:1:2048j]
    d = LEVEL-bed(12+192*s,38-20*t)
    chop = np.sin(71*t+1.7*np.sin(314*s+6*t)+.68*np.cos(677*s-26*t))
    wind = np.cos(127*s+23*t)*np.sin(73*s-19*t)
    dazzle = np.maximum(0,chop)**17*(.4+.6*np.maximum(0,wind))
    jag = d+.043*wind+.019*chop
    deep = np.clip((jag-.13)/1.11,0,1)
    deep = deep*deep*(3-2*deep)
    wash = np.exp(-((jag-.085)/.064)**2)*(.73+.27*wind)
    glints = np.maximum(0,np.sin(163*t+4*chop+3*np.cos(448*s)))**17
    rgb = (1-deep[...,None])*[112,188,164]+deep[...,None]*[33,91,125]
    rgb += (15*wind+59*dazzle+26*glints+53*wash)[...,None]
    rgba = np.dstack((rgb,220+19*deep+24*wash))
    Image.fromarray(np.uint8(rgba.clip(0,255))).save(folder/"chalkbank.png")
    for j,i in np.ndindex(depth.shape):
        opacity = round(143+112*float(np.clip((depth[j,i]+.06)/.53,0,1)))
        yield (f'{{position=[{x[j,i]},{LEVEL},{z[j,i]}],colour={(opacity<<24)|0xffffff},'
               f'uv=[{u[j,i]:.7f},{v[j,i]:.7f}]}}')


def dress(rows):
    from verges import place
    from shallows import SHOALS, RUSHES
    rng = np.random.default_rng(8311)
    # Only the lower reaches hold water at low tide. Omit dry slots
    # between the shallow pans and leave the punt's berth clear.
    for k,cx in enumerate((26,29,33,36,39,48,50,54,58,61,65,71,76,82,121,129,137,149,154)):
        for j in range(3+k%3):
            x = round(cx+(j-1.56)*.77+rng.uniform(-.22,.22),3)
            if x<24.5:
                continue
            stones = (j+k)%3==0
            target = rng.uniform(.24,.42) if stones else rng.uniform(.105,.26)
            line = np.arange(24.16,36,.02)
            depths = LEVEL-bed(x,line)
            inside = np.flatnonzero(depths>=target)
            if not len(inside):
                continue
            index = inside[-1]
            z = round(float(line[index]),3)
            if stones:
                group,name = "decor/shallows",SHOALS[(k+3*j)%6]
                size = (depths[index]+rng.uniform(.12,.34))/.53
            else:
                group,name = "decor/banks",RUSHES[(k*2+j)%6]
                size = rng.uniform(1.24,1.69)
            place(rows,bed,group,name,x,z,int(rng.integers(360)),round(float(size),3))
