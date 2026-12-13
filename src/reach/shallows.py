"""Still water, drowned ledges and rushes at Bellwater's ferry pond."""
from math import cos, sin, pi
import numpy as np
from PIL import Image

from landscape import ground
from banks import small_shape
from escarpment import ATLAS, SHALE, OCHRE, SHADE, TURF, Bedding
from verges import place

LEVEL = 1.34
SEED = 6424
SHOALS = ("wet-ledge","skipping-stones","moss-cap","brook-teeth","split-stone","ferry-step")
RUSHES = ("velvet-rush","fan-sedge","water-flags","sickle-reed","round-rush","ochre-panicle")


def pond(folder):
    # Use a pond-specific painting. The repeating lake swatch is still shared
    # by several other fields. Map the pool once, over the entire water grid.
    x,z = np.meshgrid(np.arange(64,113),np.arange(42,5,-1))
    depth = LEVEL-ground(x,z)
    v,u = np.mgrid[0:1:1024j,0:1:1024j]
    d = np.asarray(Image.fromarray(depth.astype('float32')).resize((1024,1024),
                                                                   Image.Resampling.BILINEAR))
    ripples = np.sin(166*v+2.41*np.sin(27*u+13*v)+.75*np.sin(84*u-7*v))
    wind = np.sin(51*u+9*v)*np.cos(28*v-8*u)
    edge = d+.023*ripples+.037*wind
    # A thin broken pale fringe, then green shallows grading to deeper blue.
    deep = np.clip((edge-.22)/.72,0,1)
    deep = deep*deep*(3-2*deep)
    scale = .74+.19*np.sin(58*u-112*v)+.13*np.sin(155*v+61*u)
    crest = np.maximum(0,ripples)**11*(.49+.51*wind)
    line = np.exp(-((edge-.06)/.038)**2)*scale
    flecks = np.maximum(0,np.cos(372*v+2.6*ripples+np.sin(u*131)))**14
    rgb = (1-deep[...,None])*[105,178,152]+deep[...,None]*[37,83,111]
    rgb += (13*wind+52*crest+58*line+16*flecks)[...,None]
    alpha = 224+13*deep+20*line
    pixels = np.dstack((rgb,alpha))
    Image.fromarray(np.uint8(np.clip(pixels,0,255))).save(folder/"bellwater.png")

    lines=['','[[water]]','kind = "pond"','rows = 37','columns = 49',
           'texture = "environment/water/bellwater.ktx2"','centre = [88,1.34,24]',
           'radius = 33.0','ceiling = 1.35','ripple_limit = 0.0005','vertices = [']
    for j,i in np.ndindex(depth.shape):
        a = round(174+81*float(np.clip((depth[j,i]+.09)/.43,0,1)))
        colour = (a<<24)|0xffffff
        lines.append(f'{{position=[{x[j,i]},{LEVEL},{z[j,i]}],colour={colour},'
                     f'uv=[{i/48:.7f},{j/36:.7f}]}},')
    lines.append(']')
    return lines


def shelf(m,rng,index):
    for i in range(3+index%3):
        a = rng.uniform(0,2*pi)
        x,z = i*.38*cos(a),i*.23*sin(a)
        radius = rng.uniform(.31,.57) if i else .67
        n = 5+(i+index)%4
        h = rng.uniform(.26,.59) if i else .53
        points = [(radius*rng.uniform(.79,1.22)*sin(t),radius*.72*cos(t))
                  for t in np.arange(n)*2*pi/n]
        def loop(size,height):
            return [(x+dx*size,height+.19*dz+.08*dx,z+dz*size) for dx,dz in points]
        bottom,lip,cap = loop(1,-.36),loop(.84,h-.13),loop(.61,h)
        for k in range(n):
            offset = rng.random(2)
            m.facet([bottom[k-1],bottom[k],lip[k],lip[k-1]],SHADE,offset)
            m.facet([lip[k-1],lip[k],cap[k],cap[k-1]],SHALE if i else OCHRE,offset)
            m.facet([cap[k-1],cap[k],(x,h+.038,z)],TURF if index%2 else SHALE,offset)
        if i==1:
            yield
    yield


def build():
    rng = np.random.default_rng(SEED)
    for i,name in enumerate(SHOALS):
        m = Bedding()
        small_shape(name,m,shelf(m,rng,i),ATLAS,"shallows")


def dress(rows):
    # Follow the actual submerged contour. Alternate open landing places
    # and dense tongues of reeds, deeper in the water than the first beds.
    rng = np.random.default_rng(SEED)
    angles = np.arange(104)*2*pi/104
    radii = np.arange(5,24,.1)
    x = 88+radii[:,None]*np.cos(angles)*1.19
    z = 24+radii[:,None]*np.sin(angles)*.83
    water = LEVEL-ground(x,z)
    # Low stepping stones sit deeper in the pond. Their caps emerge
    # 20–40 cm above the surface, with open water between the groups.
    for i,(u,v,angle) in enumerate(((78,18,46),(79,18.35,28),(76,24,51),
                                    (81,29,78),(83,30.45,134),(89,32,85),
                                    (94,19.1,11),(99,24.15,31),(97,28.4,98))):
        height = .28+LEVEL-float(ground(u,v))
        place(rows,ground,"decor/shallows",SHOALS[(i*5)%6],u,v,angle,round(height/.53,3))
    for i,a in enumerate(angles):
        if 1.7< a <2.09 or 2.83<a<3.14 or 4.51<a<5.04 or a<.22:
            continue
        exposed = i%6==0 or i%11==0
        if not exposed and (2.25<a<2.68 or 3.33<a<3.68 or .36<a<.91):
            continue
        if not exposed and rng.random()<.42:
            continue
        target = rng.uniform(.195,.31) if exposed else rng.uniform(.11,.28)
        k = np.argmin(abs(water[:,i]-target))
        u,v = round(float(x[k,i]),2),round(float(z[k,i]),2)
        if v<15.25 or abs(water[k,i]-target)>.032:
            continue
        if exposed:
            name = SHOALS[(i//6)%6]
            place(rows,ground,"decor/shallows",name,u,v,int(rng.integers(0,360)),.96)
        else:
            choice = RUSHES[int(rng.integers(0,len(RUSHES)))]
            scale = round(float(rng.uniform(.81,1.26)),2)
            place(rows,ground,"decor/banks",choice,u,v,int(rng.integers(0,360)),scale)


if __name__=="__main__":
    build()
