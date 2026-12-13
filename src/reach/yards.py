"""Hooped rain barrels, stacked billets, mending trestles and garden ladders."""
from math import cos, sin, radians

from copse import Grove, wood, RIND, HEART, TEXTURE
from shapes import WOOD, STONE, export
from village import VillageSurface, BUILDING_ATLAS
from landscape import ground
from verges import place


def barrel(m,x,z,r,h):
    m.loft([(-.15,x,z,r*.88,r*.88),(.18*h,x,z,r,r),
            (.49*h,x,z,r*1.09,r*1.09),(.88*h,x,z,r,r),(h,x,z,.91*r,.91*r)],12,WOOD)
    for y,size in ((.12,1.04),(.49,1.13),(.87,1.04)):
        # Weather-darkened hoops from the bottom edge of the stone swatch.
        start = len(m.positions)
        m.loft([(h*y,x,z,r*size,r*size),(h*y+.046,x,z,r*size,r*size)],12,WOOD)
        for k in range(start,len(m.positions)):
            a,b,c = m.positions[k]
            m.uv[k] = m.map_uv(9,.52+.2*(a+c),.88+.14*(b-.5))
    m.box(x,h,z,r*1.74,.039,.11,WOOD)


def yard(m,name):
    if name=="coopering":
        barrel(m,-.35,0,.36,.89)
        barrel(m,.38,.12,.28,.64)
    elif name=="rain-butt":
        barrel(m,.3,0,.41,1.17)
        m.box(-.46,-.13,0,.56,.66,.54,WOOD)
    elif name=="orchard-ladder":
        for x in (-.28,.28):
            m.loft([(-.18,x,.31,.051,.049),(2.98,x,-.36,.043,.042)],6,WOOD)
        for i in range(8):
            y = .24+i*.34
            m.box(0,y,.27-.21*y,.64,.073,.086,WOOD)
    else:
        for x in (-.63,.63):
            for side in (-1,1):
                m.loft([(-.14,x,.33*side,.071,.075),(.83,x+.09,0,.054,.06)],5,WOOD)
        m.box(0,.77,0,1.92,.13,.51,WOOD)
        m.box(0,.91,0,1.43,.07,.18,WOOD)
    yield
    if name in ("coopering","rain-butt"):
        for x in (-.67,-.49,-.29):
            m.loft([(-.17,x,-.28,.071,.051),(1.24+x*.24,x+.13,-.41,.071,.052)],5,WOOD)
    elif name=="orchard-ladder":
        for x in (-.28,.28):
            m.box(x,.12,.24,.133,.14,.14,STONE)
    else:
        for j in range(4):
            m.box(-.36+j*.24,.99,0,.13,.06,.31,WOOD)
    yield


def billets(m,rows):
    for x in (-.57,.57):
        m.box(x,-.12,0,.14,.22,.74,RIND)
    for j in range(rows):
        for i in range(3):
            wood(m,0,.18+.204*j,(i-1)*.242+.045*(j%2),1.31+.15*sin(5*i+j),.119,.018)
        yield
    for x in (-.51,.51):
        for z in (-.38,.38):
            m.loft([(-.21,x,z,.043,.051),(.14+rows*.21,x,z,.034,.047)],6,HEART)
    yield


DESIGNS = {
    "coopering": (1.47,.84,.84),
    "rain-butt": (1.46,.96,1.06),
    "orchard-ladder": (.67,.54,1.77),
    "trestle": (1.81,.56,.89),
    "winter-store": (1.43,.76,1.14),
    "kindling": (1.41,.75,.67),
}


def build():
    for name,(w,d,h) in DESIGNS.items():
        def hull(m):
            m.box(0,-.16,0,w,h+.16,d,WOOD)
        if name in ("winter-store","kindling"):
            count = 5 if name=="winter-store" else 3
            export("yards",name,lambda m: billets(m,count),hull,TEXTURE,Grove())
        else:
            export("yards",name,lambda m: yard(m,name),hull,BUILDING_ATLAS,VillageSurface(1))


def dress(rows):
    # In cottage-local coordinates, with +Z facing the doorway. Leave the
    # door steps and gaps between the market stalls clear.
    for x,z,yaw,scale,group in (
        (20,31,52,1,[("winter-store",3.15,-.77,90),("rain-butt",-.94,-2.79,180),
                    ("orchard-ladder",-1.64,2.59,0)]),
        (42,30,-38,1.06,[("coopering",1.72,2.81,0),("winter-store",-3.1,.14,-90),
                         ("orchard-ladder",-2.23,2.58,0)]),
        (22,42,105,.89,[("kindling",-1.63,2.75,0),("trestle",3.17,.21,90)]),
        (44,48,169,.94,[("rain-butt",1.79,2.75,0),("trestle",-1.76,2.75,0)]),
        (32,47,165,1.04,[("coopering",3.16,.36,90),("kindling",-3.2,-.94,-90)]),
    ):
        c,s = cos(radians(yaw))*scale,sin(radians(yaw))*scale
        for name,a,b,turn in group:
            u,v = round(x+c*a+s*b,3),round(z-s*a+c*b,3)
            place(rows,ground,"blocking/yards",name,u,v,yaw+turn,scale)


if __name__=="__main__":
    build()
