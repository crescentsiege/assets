"""A banded oak block and horn anvil for the yard on Orin’s east road."""
import math

import numpy as np
from PIL import Image

from land import P
from shapes import export

OAK, END, IRON, EDGE, BRASS, STRAP, HEAT, SCALE, CHALK = range(9)


def paint():
    rng = np.random.default_rng(43042)
    y,x = np.mgrid[:192,:192]/191
    sheets = Image.new("RGB",(576,576))
    for i,pigment in enumerate([(126,70,33),(175,109,53),(63,75,101),
                                (169,187,203),(223,152,53),(38,33,43),
                                (242,75,19),(99,108,129),(218,216,195)]):
        noise = rng.normal(0,6,x.shape)
        if i in (OAK,END):
            radius = np.hypot(x-.48,.92*y-.53)
            wave = x+.014*np.sin(11*y+5*x)+.012*np.sin(6*y+9*x)
            grain = radius+.009*np.sin(x*19+y*12) if i==END else wave
            rings = np.sin(grain*137+2*np.sin(grain*53))
            tone = 16*rings-23*(rings<-.91)+.7*noise
            if i==OAK:
                tone += 18*np.cos(13*x)-45*((wave*7)%1<.036)
            else:
                tone -= 75*((np.abs(x-.37+.31*y)<.008)&(radius>.26))
        elif i==HEAT:
            # The free end cools first. Scales of oxide break the bright lip.
            heat = np.sin(x*math.pi)**.6
            tone = noise+12*np.cos(32*y)-74*(noise>11)
            pigment = np.stack((150+108*heat,33+151*heat,26+36*heat),axis=-1)
        else:
            grind = np.sin(y*216+x*3)+.6*np.sin(y*82-x*17)
            tone = noise*.6+grind*6+12*np.cos(x*7+y)
            tone += np.where(y<.09,27,np.where(y>.91,-24,0))
            tone -= 37*(noise< -13)
        tile = Image.fromarray(np.uint8(np.clip(pigment+tone[...,None],0,255)))
        sheets.paste(tile,(192*(i%3),192*(i//3)))
    sheets.resize((512,512),Image.Resampling.LANCZOS).save(P/"obj/blocking/twinlight/smithing.png")


def anvil(m):
    # Match the flared feet, narrow waist and long horn on the forge sign.
    m.loft([(-.09,0,0,.362,.34),(.1,0,0,.344,.333),(.63,0,0,.32,.31)],12,OAK)
    profile = [(.05,.63,.27,.195),(.05,.71,.27,.195),(.05,.79,.154,.105),
               (.05,.88,.154,.105),(.025,.974,.356,.158)]
    def corners(row):
        x,y,w,d = row
        return [(x-w,y,d),(x+w,y,d),(x+w,y,-d),(x-w,y,-d)]
    m.simple_face(corners(profile[0])[::-1],STRAP)
    for a,b in zip(profile,profile[1:]):
        lo,hi = corners(a),corners(b)
        for i in range(4):
            j=(i+1)%4
            m.simple_face([lo[i],lo[j],hi[j],hi[i]],IRON)
    m.box(.025,.97,0,.713,.087,.316,SCALE)
    # A gently rounded horn slopes up to the working face.
    def section(x,y,h,d):
        return [(x,y+math.sin(i*math.pi/4)*h,math.cos(i*math.pi/4)*d) for i in range(8)]
    neck = section(.228,.979,.067,.106)
    tip = section(.645,1.022,.012,.016)
    for i in range(8):
        j=(i+1)%8
        m.simple_face([neck[i],tip[i],tip[j],neck[j]],EDGE if i in (1,2) else SCALE)
    for i in range(1,7):
        m.simple_face([tip[0],tip[i+1],tip[i]],SCALE)
    yield

    # Keep the end grain radial across the top of the block.
    for i in range(12):
        a,b = (j*math.pi/6 for j in (i,i+1))
        unit = [(0,0),(math.sin(a),math.cos(a)),(math.sin(b),math.cos(b))]
        m.simple_face([(.32*x,.633,.31*z) for x,z in unit],END,
                      [(.5+.49*x,.5+.49*z) for x,z in unit])
    for h,w in [(.06,.358),(.496,.339)]:
        m.loft([(h,0,0,w,w-.009),(h+.076,0,0,w,w-.009)],12,STRAP)
        m.loft([(h+.052,0,0,w+.004,w-.005),(h+.068,0,0,w+.004,w-.005)],12,BRASS)
    m.box(.025,1.057,0,.71,.019,.313,EDGE)
    m.box(-.11,1.076,0,.49,.033,.066,HEAT)
    yield

    # Corner clamps and brass rivets secure the plate and hoops.
    for side in (-1,1):
        for x in (-.13,.2):
            m.box(x,.632,side*.209,.052,.094,.031,STRAP)
            m.box(x,.71,side*.184,.052,.018,.08,BRASS)
        for h,w in [(.08,.35),(.516,.332)]:
            m.box(0,h,side*w,.033,.033,.016,BRASS)
        m.box(-.266,1.076,side*.04,.147,.04,.021,STRAP)
    m.box(-.254,1.109,0,.04,.015,.098,CHALK)
    yield


def build():
    export("twinlight","anvil",anvil,lambda m:m.box(.14,-.09,0,1.05,1.22,.74,IRON),
           "obj/blocking/twinlight/smithing.ktx2")
    paint()
