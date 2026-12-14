"""Sun-fired brick, turquoise lintels and the warm light of the Cistern Stair."""
import numpy as np
from PIL import Image, ImageDraw

from masonry import BANNER, DOOR, LIGHT, METAL, ROOF, STONE, TRIM, WOOD, arch, canopy
from arcade import lamp, valance


def age(atlas):
    rng=np.random.default_rng(7334)
    y,x=np.mgrid[:256,:128]
    def patch(k):
        return atlas.crop((128*(k%4),256*(k//4),128*(k%4+1),256*(k//4+1)))
    def apply(k,rgb):
        atlas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(128*(k%4),256*(k//4)))
    for k,base in ((STONE,(204,141,85)),(METAL,(43,123,117)),(ROOF,(151,63,37)),
                   (TRIM,(155,79,52)),(WOOD,(93,57,44))):
        raw=np.asarray(patch(k),float)
        rgb=raw/raw.mean(axis=(0,1))*base
        veins=.49*np.cos(.61*x+.23*np.sin(.23*y))+.23*np.sin(.091*x+.21*y)
        if k==STONE:
            soot=np.clip(.96-y/94+.54*veins,0,1)
            rust=np.clip((y-182)/64+.39*veins,0,1)
            rgb+=soot[...,None]*[-56,-37,-22]+rust[...,None]*[-62,-45,-27]
            rgb+=14*np.sin(y*.19+veins)[...,None]
        elif k==ROOF:
            stop=(x+8*(y//19%2))%16
            rgb+=(23*np.cos(.38*stop)-26*(stop<2)-32*(y%19<3))[...,None]
        elif k==METAL:
            rgb+=(31*veins+13*np.sin(.24*y))[...,None]
            rgb[(x%54<4)|(y%85<6)]=[206,146,59]
        elif k==TRIM:
            rgb[138:]=raw[138:]
        rgb+=rng.normal(0,4,x.shape)[...,None]
        apply(k,rgb)
    for k in (DOOR,BANNER,LIGHT):
        raw=patch(k)
        pen=ImageDraw.Draw(raw)
        if k==DOOR:
            for n in (6,66):
                pen.rectangle((n,5,n+55,207),fill=(107,50,35),outline=(204,144,62),width=4)
                for j in range(3):
                    a=16+62*j
                    pen.polygon(((n+27,a),(n+46,a+22),(n+27,a+52),(n+8,a+22)),fill=(62,110,99))
                    pen.rectangle((n+3,a+54,n+52,a+58),fill=(62,38,32))
        if k==BANNER:
            for n in range(15,116,14):
                pen.polygon(((n,231),(n+6,217),(n+12,231),(n+6,245)),fill=(227,170,82))
        if k==LIGHT:
            for a in range(-256,256,42):
                pen.line((a,0,a+256,256),fill=(105,56,37),width=4)
                pen.line((a,256,a+256,0),fill=(105,56,37),width=4)
        atlas.paste(raw,(128*(k%4),256*(k//4)))


def stall(m,y):
    for x in (-2.64,2.64):
        m.box(x,-.48,1.69,.63,.81,.64,TRIM)
        m.box(x,.27,1.69,.54,.23,.53,METAL)
        m.box(x,y-.27,1.69,.55,.24,.52,ROOF)
    m.box(0,.54,.62,3.86,.57,.1,BANNER)
    for x in (-1.63,1.63):
        m.box(x,.48,.67,.16,.56,.15,METAL)
    for x in (-2.25,2.2):
        m.loft([(-.39,x,.81,.37,.36),(.16,x,.81,.43,.43),
                (.81,x,.81,.37,.34),(.93,x,.81,.19,.21)],9,ROOF)
        m.loft([(.85,x,.81,.24,.25),(.99,x,.81,.24,.24)],9,METAL)


def street(m,key):
    if key in ("bank","forge"):
        w,d,h=(12,9,5.3) if key=="bank" else (10,8,4)
        front=d*.5
        # Split the stone plinth along the deep stairs. Behind the flags
        # are dark timber shutters, edged with glazed earthenware.
        for side in (-1,1):
            m.box(side*(w/2+.09),-1.21,0,.63,1.97,d+.67,ROOF)
            m.box(side*(w/2+.11),.68,0,.55,.13,d+.71,TRIM)
            m.box(side*w*.31,.17,front+.46,w*.34,.29,.82,TRIM)
            for sign in (-1,1):
                m.box(side*w*.36+sign*.97,1.31,front+.27,.39,1.78,.19,WOOD)
                for j in range(5):
                    m.box(side*w*.36+sign*.97,1.4+.34*j,front+.39,.38,.09,.11,METAL)
            m.box(side*1.38,.28,front+.87,.18,2.71,.13,METAL)
            m.box(side*1.39,.26,front+.64,.75,.34,.76,ROOF)
            lamp(m,side*1.82,2.21,front+.74)
            m.box(side*1.81,3.2,front+.42,.13,.13,.93,WOOD)
            for z in (-d*.27,d*.18):
                for j in range(4):
                    m.box(side*(w*.5+.23),1.57+.33*j,z,.16,.11,1.17,METAL)
        arch(m,0,2.9,front+.84,1.28,.19,.17,METAL)
        m.box(0,h+.43,0,w+.62,.18,d+.52,METAL)
        for i in range(9):
            m.box((i-4)*w/9,h+.77,front+.12,.61,.59,.56,TRIM)
        if key=="forge":
            for x in (-3.31,-2.72):
                m.box(x,8.67,-d*.22,.51,.91,.52,ROOF)
                m.box(x,9.46,-d*.22,.68,.18,.71,TRIM)
        else:
            canopy(m,0,4.85,front+.44,4.81,1.67,.91,BANNER)
            for x in (-1.92,1.92):
                m.box(x,4.48,front+.47,.26,.34,1.44,WOOD)
    elif key in ("gate","herald"):
        gap,d=(3.72,2) if key=="gate" else (2.95,3)
        for x in (-gap,gap):
            for y in (1.07,4.91):
                m.box(x,y,0,1.94,.26,1.83*d,METAL)
            for side in (-1,1):
                m.box(x,1.7,side*.81*d,1.09,2.52,.27,ROOF)
                m.box(x,1.59,side*.87*d,1.21,.17,.46,METAL)
                lamp(m,x,1.74,side*d)
                m.box(x,1.52,side*d,.82,.23,.84,TRIM)
        for side in (-1,1):
            arch(m,0,4.35,side*.79-.08,gap-.49,.16,.31,METAL)
    elif key=="landing":
        for x in (-2.45,2.45):
            for z in (-1.6,1.6):
                m.box(x,.74,z,.74,.81,.75,ROOF)
                m.box(x,1.51,z,.81,.24,.79,METAL)
                m.box(x,3.6,z,.71,.41,.69,METAL)
        for z in (-2.32,2.32):
            m.box(0,3.89,z,6.34,.21,.35,WOOD)
            for x in (-2.45,2.45):
                m.box(x,3.68,z,.17,.46,.18,METAL)
                lamp(m,x,2.68,z)
        valance(m,6.53,4.01,2.62,14)
    elif key=="awning":
        valance(m,6.37,3.03,2.26,13)
        stall(m,3.03)
    elif key=="parapet":
        m.box(0,.14,.58,5.07,.16,.24,METAL)
        for i in (-1,1):
            m.box(i*1.47,-1.29,.53,.43,1.36,.31,TRIM)
            m.box(i*1.47,-.59,.71,.34,.27,.13,METAL)
