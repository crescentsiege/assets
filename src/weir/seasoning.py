"""Patinated copper, tide-stained planking and the mill and watch fittings."""
from math import cos, sin, pi
import numpy as np
from PIL import Image, ImageDraw

from kit import (PACKAGE, KIT, FullSheet, BuildingSurface, standard_panel, fitted_shape,
                 STONE, WOOD, ROOF, PLASTER, WINDOW, CLOTH, watch, wheel, spar)

PAINT="obj/blocking/landings/seasoned.ktx2"


def weather():
    rng=np.random.default_rng(7302)
    atlas=Image.new("RGB",(1024,1024))
    def field(w,h):
        im=Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(im.resize((256,256),Image.Resampling.BICUBIC))/127.5-1

    v,u=np.mgrid[0:1:256j,0:1:256j]
    for i,base in enumerate([(123,81,51),(85,77,58),(139,91,56),(38,117,123),
                             (98,80,62),(129,91,62),(181,151,94),(254,176,53),
                             (143,118,89),(168,152,128),(111,105,89),(174,68,31),
                             (123,135,66),(234,195,127),(94,102,66),(71,86,66)]):
        grain=15*field(91,154)+17*field(29,23)+13*field(7,5)
        stain=field(27,6)+.41*field(91,11)+.29*field(37,57)
        foot=np.clip(3.71*v-2.78+.43*stain,0,1)
        drip=np.clip(1.01-3.4*v+.47*stain,0,1)
        if i==0:
            grain+=19*field(126,6)+17*np.cos(u*170+3*np.sin(v*6))-.19*255*(np.cos(u*10*pi)>.987)
        if i==3:
            grain+=18*field(5,31)+14*np.sin(u*7)+16*np.cos(v*7)
            grain-=31*((v*4)%1>.93)
        if i==7:
            grain+=47*(1-v)-75*(np.cos(10*pi*u)>.81)
        if i==11:
            grain+=14*np.cos(36*u)+37*(abs(v-.75)<.044)+61*(abs(v-.24)<.06)
        art=base+(grain-43*foot-33*drip)[...,None]
        if i in (0,3,9):
            moss=np.clip(.55*foot+.48*stain+.48*field(17,17)-.29,0,1)
            art+=moss[...,None]*[-47,18,-24]
        tile=Image.fromarray(np.uint8(art.clip(0,255)))
        if i==9:
            draw=ImageDraw.Draw(tile)
            for row,y in enumerate(range(-6,257,38)):
                for x in range(-88+44*(row%2),257,88):
                    draw.rounded_rectangle((x,y,x+87,y+37),4,outline=(70,66,55),width=2)
                    draw.line((x+4,y+3,x+81,y+3),fill=(184,167,134))
        atlas.paste(tile,(256*(i%4),256*(i//4)))
    atlas.save(PACKAGE/"obj/blocking/landings/seasoned.png")


def barrel(m,x,z,y):
    m.loft([(y,x,z,.31,.31),(y+.49,x,z,.42,.42),(y+.92,x,z,.34,.34)],10,WOOD)
    for h in (.14,.68):
        m.loft([(y+h,x,z,.396,.396),(y+h+.078,x,z,.402,.402)],10,ROOF)


def watch_house(m):
    yield from watch(m)
    for h,r,material in ((-.35,3.14,STONE),(.04,3.02,WOOD),(.28,2.81,ROOF),
                         (1.1,2.27,WOOD),(4.57,1.94,WOOD),(5.04,2.03,ROOF)):
        m.loft([(h,0,0,r,r),(h+(.43 if h<0 else .21),0,0,r,r)],12,material)
    # A clock on each face reads the mill shift against a broad brass surround.
    for sign in (-1,1):
        spar(m,(0,3,1.46*sign),(0,3,2.05*sign),1.21,WOOD,16)
        spar(m,(0,3,2.02*sign),(0,3,2.17*sign),1.03,PLASTER,16)
        for i in range(12):
            a=i*pi/6
            m.box(.84*cos(a),2.91+.84*sin(a),sign*2.19,.13,.17,.12,ROOF)
        for x,y in ((.64,3.21),(-.19,3.47)):
            spar(m,(0,3,sign*2.26),(x,y,sign*2.26),.064,WOOD)
    for i in range(8):
        a=i*pi/4+pi/8
        spar(m,(2.39*sin(a),.41,2.39*cos(a)),(1.71*sin(a),5.46,1.71*cos(a)),.14,WOOD)
        m.box(1.65*sin(a),5.67,1.65*cos(a),.36,.66,.36,CLOTH)
    for x in (-.76,.76):
        m.box(x,5.84,0,.76,1.14,.93,WINDOW)
    m.loft([(8.15,0,0,.31,.31),(9.26,0,0,.065,.065)],8,PLASTER)
    barrel(m,-1.46,-2.08,.46)
    barrel(m,-.58,-2.46,.46)
    yield


def wheel_house(m):
    yield from wheel(m)
    m.box(0,-.91,0,4.81,1.03,3.93,STONE)
    m.box(0,.08,0,4.71,.21,3.85,ROOF)
    for side in (-1,1):
        for x in (-1.93,-.66,.66,1.93):
            m.box(x,.23,side*1.77,.18,2.55,.19,WOOD)
        m.box(0,1.07,side*1.79,4.32,.23,.24,WOOD)
        for x in (-1.32,1.32):
            m.box(x,1.29,side*1.78,.89,1.04,.16,WINDOW)
            m.box(x,1.79,side*1.89,.94,.14,.14,WOOD)
    for x in (-1.67,-.93):
        barrel(m,x,-2.03,.24)
    for z in (-1.43,1.43):
        m.box(2.84,-.37,z,.33,4.51,.27,WOOD)
        spar(m,(2.84,.14,z),(2.84,1.5,0),.108,WOOD)
    m.box(2.84,3.84,0,.57,.42,3.43,WOOD)
    m.box(2.17,4.24,0,2.05,.25,3.64,ROOF)
    spar(m,(2.41,1.64,0),(3.17,1.64,0),.43,ROOF,10)
    for j in range(12):
        a=j*pi/6
        spar(m,(2.88,1.64+1.12*sin(a),1.12*cos(a)),(2.88,1.64+1.56*sin(a),1.56*cos(a)),.11,PLASTER)
    yield


def build():
    weather()
    def tower_hull(m):
        m.loft([(-1.70,0,0,2.93,2.93),(.22,0,0,2.77,2.77),
                (.53,0,0,2.48,2.48),(5.55,0,0,1.68,1.68)],12,STONE)
    for name,shape,standard,bounds,collision in [
        ("shift-clock",watch_house,"lunar-standard",(2.63,2.00,2.07),tower_hull),
        ("reed-mill",wheel_house,"solar-standard",(.82,1.86,1.67),
         lambda m:m.box(0,-.12,0,5.7,3.7,3.8,WOOD)),
    ]:
        parts=[("Building",BuildingSurface(),shape,PAINT),
               ("Standard",FullSheet(),lambda m:standard_panel(m,*bounds),KIT+"/"+standard+".ktx2")]
        fitted_shape(PACKAGE/f"obj/blocking/landings/{name}.glb",parts,collision)
