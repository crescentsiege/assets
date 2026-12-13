"""Waxed canvas, brass corner plates and tide marks at the sounding camp."""
import numpy as np
from PIL import Image

from fittings import BRONZE, OAK, SLATE, ROPE, PAINT, IRON, spar


def weather():
    rng = np.random.default_rng(7481)
    canvas = Image.new("RGB",(1024,1024))
    v,u = np.mgrid[0:1:512j,0:1:342j]

    def noise(w,h):
        im = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(im.resize((342,512),Image.Resampling.BICUBIC))/127.5-1

    for slot,tone in enumerate(((126,80,46),(61,74,76),(183,148,92),
                                 (179,111,56),(32,106,116),(118,124,121))):
        grain = 13*noise(282,431)+14*noise(54,32)+16*noise(6,7)
        run = noise(56,8)+.47*noise(117,22)+.33*noise(178,203)
        drip = np.clip(1.07+.39*run-3.5*v,0,1)
        dirt = np.clip(.21*run+.32*noise(17,6)+3.9*v-3,0,1)
        if slot==OAK:
            x = u+.014*np.sin(9*v)+.007*noise(12,8)
            grain += 26*noise(79,9)+14*noise(136,21)+15*np.cos(x*121)
            grain -= 66*(np.sin(8*np.pi*u)>.978)
        if slot in (ROPE,PAINT):
            # A doubled seam, two rows of stitches and pulled threads.
            grain += 9*np.cos(516*u)+7*np.cos(589*v)+13*noise(53,7)
            for x in (.09,.48,.91):
                d = abs(u-x-.004*np.sin(12*v+x*29))
                grain -= 35*np.exp(-(d*77)**2)
                grain += 45*(abs(d-.018)<.004)*(v*48%1<.61)
            if slot==PAINT:
                grain += 32*(abs(v-.19)<.034)+26*(abs(v-.26)<.011)
        if slot in (IRON,BRONZE):
            grain += 21*np.sin(14*u)+21*np.cos(8*u+2*v)+23*noise(49,56)
            grain += 28*(v<.061)-37*(v>.91)
        if slot==SLATE:
            grain += 13*noise(51,126)+24*noise(17,29)+17*(v<.087)
        rgb = tone+(grain-43*drip-51*dirt)[...,None]
        bloom = np.clip(noise(12,9)+.46*noise(52,27)+.31*run-.52,0,1)
        if slot==BRONZE:
            rgb += bloom[...,None]*[-124,35,69]
        if slot in (OAK,SLATE):
            rgb += np.clip(bloom+.52*dirt,0,1)[...,None]*[-47,12,-42]
        canvas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(slot%3*341,slot//3*512))
    return canvas


def stool(m,x,z,w,d):
    for y,h,r,slot in ((-.94,.96,1,SLATE),(.02,.28,.94,SLATE),
                       (.30,.081,.87,BRONZE),(.381,.13,.79,IRON)):
        m.box(x,y,z,w*r,h,d*r,slot)


def fit(m,k):
    if k=="sounding-tent":
        for s in (-1,1):
            for j in range(6):
                stool(m,2.63*s,(j-2.5)*.8,.47,.78)
            for x in (-1.77,1.77):
                stool(m,x,2.41*s,1.67,.48)
                m.box(x,1.56,2.59*s,1.64,.21,.12,ROPE)
            for j in range(3):
                m.box(0,-.47,2.34*s,2-.1*j,.53+.15*j,1.19-.32*j,SLATE)
            # Small flared supports on the fly over the measuring bench.
            for x in (-1.33,1.33):
                spar(m,(x,1.14,2.55*s),(x,1.98,3.13*s),.073,OAK,6)
            flap = [(-1.45,2.26,2.42*s),(1.45,2.26,2.42*s),
                    (1.57,1.97,3.26*s),(-1.57,1.97,3.26*s)]
            m.simple_face(flap,PAINT)
            m.simple_face(flap[::-1],PAINT)
            m.box(0,1.81,3.25*s,3.11,.18,.07,ROPE)
    elif k=="warning-frame":
        for x in (-1.96,1.96):
            stool(m,x,0,1.37,1.37)
            for s in (-1,1):
                m.box(x,1.36,.22*s,.48,1.73,.09,PAINT)
                for j in range(7):
                    m.box(x,1.46+.22*j,.28*s,.38 if j%2 else .17,.073,.08,BRONZE)
            spar(m,(x,3.61,0),(x*.53,4.85,0),.086,IRON,6)
    elif k in ("datum-pair","wire-mast"):
        for x in ((-.68,.66) if k=="datum-pair" else (0,)):
            stool(m,x,0,1.19,1.23)
            for y in (.71,1.82):
                m.loft([(y,x,0,.47,.46),(y+.089,x,0,.47,.46)],10,BRONZE)
        if k=="wire-mast":
            for x in (-.84,.84):
                m.box(x,-.33,0,.29,1.46,.31,OAK)
                spar(m,(x,1.12,0),(0,2.36,0),.078,IRON,6)
                spar(m,(x,1.09,0),(0,1.09,0),.089,BRONZE,6)
    elif k=="float-cradle":
        for x in (-.96,.96):
            stool(m,x,0,.52,1.28)
            for j in range(10):
                m.box(x,.72+j*.19,0,.34 if j%3 else .48,.065,.34,BRONZE)
        spar(m,(-1.13,3.39,0),(1.13,3.39,0),.19,OAK)
        for x in (-.69,.69):
            spar(m,(x-.19,3.39,0),(x+.19,3.39,0),.31,ROPE,10)
    else:
        stool(m,0,0,1.71,1.28)
    yield
