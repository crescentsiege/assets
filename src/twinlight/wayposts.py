"""Enamel trail signs for the meadow crossing and the two northern forks."""
from math import cos, sin, tau

from PIL import Image, ImageDraw
import numpy as np

from land import P
from shapes import export

OAK, IRON, BRASS, SHELL, BLOSSOM, HORNS, SPIRES = range(7)


def enamel():
    atlas = Image.new("RGB", (768,768))
    for index, colour in enumerate(((99,54,37),(51,43,43),(224,151,52),
                                    (22,68,96),(28,86,57),(139,40,38),(48,52,113))):
        tile = Image.new("RGB",(256,256),colour)
        d = ImageDraw.Draw(tile)
        if index == SHELL:
            # A high domed back, three bands and two pairs of digging feet.
            for side in (-1,1):
                for x,y in [(61,167),(73,115)]:
                    d.line([(128,y-16),(128+side*x,y-19),
                            (128+side*(x+11),y+6)],"#ffbb54",11)
            d.ellipse((83,140,173,211),"#ce692c","#321d24",7)
            d.ellipse((57,42,199,180),"#ffb632","#321d24",8)
            for y in (52,86,119):
                d.arc((65,y,191,y+49),8,172,"#9b4a23",9)
                d.arc((72,y-7,184,y+39),20,160,"#ffe991",8)
            for x in (107,149):
                d.ellipse((x-6,181,x+6,193),"#fff4a8")
        elif index == BLOSSOM:
            for k in range(5):
                a = tau*k/5
                x,y = 128+46*sin(a),128-46*cos(a)
                d.ellipse((x-34,y-34,x+34,y+34),"#fff7da")
                d.line([(128,128),(x,y)],"#edb38f",6)
            d.ellipse((103,103,153,153),"#ffbb2d","#a95625",6)
        elif index == HORNS:
            # A pair of heavy curling horns and the white blaze between them.
            for side in (-1,1):
                curve = []
                for i in range(120):
                    t = i/119
                    a = -2.8+5.9*t
                    r = 52-40*t
                    x,y = 128+side*(56+r*cos(a)),121+r*sin(a)
                    w = 14-10*t
                    d.ellipse((x-w,y-w,x+w,y+w),"#ffcf56")
                    curve.append((x,y))
                d.line(curve,"#fff0ad",5,joint="curve")
            d.polygon([(93,102),(128,86),(163,102),(145,189),(128,203),(111,189)],"#fff7dc")
            for x in (111,145):
                d.ellipse((x-5,126,x+5,136),"#392131")
            d.ellipse((118,174,138,187),"#582a29")
        elif index == SPIRES:
            # Leave the pass open between the two slate towers.
            d.ellipse((102,81,154,133),"#ffbc4d")
            for side in (-1,1):
                def peak(points,colour):
                    d.polygon([(128+side*x,y) for x,y in points],colour)
                peak([(11,185),(20,100),(36,49),(80,155),(94,185)],"#99d4ee")
                peak([(11,185),(36,49),(63,185)],"#d6f6ff")
                peak([(20,104),(36,49),(59,110),(38,90),(33,106)],"#fff8d8")
                peak([(38,185),(71,128),(94,185)],"#599ac0")
        v,u = np.mgrid[:256,:256]
        if index == OAK:
            light = 11*np.sin(.45*u+np.sin(v*.08)) + 6*np.cos(.18*u)
        else:
            light = 18*np.cos((u+v)*.043) if index == BRASS else (130-v)*.08
        pixels = np.asarray(tile) + light[...,None]
        if index in (HORNS,SPIRES):
            # Keep the filter taps outside the five earlier swatches black.
            pixels[:4] = pixels[-4:] = 0
            pixels[:,:4] = pixels[:,-4:] = 0
        atlas.paste(Image.fromarray(np.uint8(np.clip(pixels,0,255))),
                    (index%3*256,index//3*256))
    atlas.resize((512,512),Image.Resampling.LANCZOS).save(P/'obj/blocking/twinlight/trails.png')


def shield(m, emblem):
    # A different silhouette for each route. Both faces carry the emblem.
    sides, radius, offset = {
        SHELL: (8,.87,.5), BLOSSOM: (4,1.02,0),
        HORNS: (16,.91,0), SPIRES: (6,.98,.5),
    }[emblem]
    angles = (np.arange(sides)+offset)*tau/sides
    ring = [(cos(a),sin(a)) for a in angles]

    def corner(i, r, z):
        x,y = ring[i%sides]
        return (r*x,2.34+r*y,z)

    m.box(0,-.2,0,.17,3.65,.17,OAK)
    m.box(0,-.15,0,.43,.51,.43,IRON)
    m.box(0,.27,0,.46,.09,.46,BRASS)
    m.loft([(3.39,0,0,.1,.1),(3.53,0,0,.18,.18),(3.74,0,0,.035,.035)],8,BRASS)
    for side in (-1,1):
        z = side*.14
        order = range(0,sides) if side == 1 else range(sides-1,-1,-1)
        m.face([corner(i,radius-.09,z) for i in order],emblem,
               [(.5+side*.5*ring[i][0],.5-.5*ring[i][1]) for i in order])
        for i in order:
            j = i+side
            m.face([corner(i,radius-.09,z),corner(i,radius,z*.82),
                    corner(j,radius,z*.82),corner(j,radius-.09,z)],BRASS)
    for i in range(sides):
        m.face([corner(i,radius,-.14*.82),corner(i+1,radius,-.14*.82),
                corner(i+1,radius,.14*.82),corner(i,radius,.14*.82)],IRON)
    yield
    for y in (.42,1.21,3.37):
        m.box(0,y,0,.21,.06,.21,BRASS)
    yield


def build():
    enamel()
    for name,emblem in [('shell-post',SHELL),('blossom-post',BLOSSOM),
                        ('ram-post',HORNS),('spire-post',SPIRES)]:
        export('twinlight',name,lambda m:shield(m,emblem),
               lambda m:m.box(0,-.2,0,.46,3.9,.46,IRON),
               'obj/blocking/twinlight/trails.ktx2',always_lods=True)
