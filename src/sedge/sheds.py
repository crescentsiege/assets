"""Salt-washed shakes, stained clapboard, loft vents and net rails."""
from math import sin,cos,radians
import numpy as np
from PIL import Image

from shapes import PACKAGE, WOOD, STONE, CLOTH
from village import BUILDING_ATLAS, cottage
from land import SHEDS

WEATHER = "obj/blocking/lockyard/salt-wash.ktx2"


def paint():
    # Preserve the shadow cast by the eaves and sills in the elevation
    # drawings. Old planking shows through a coat of coloured lime.
    image = Image.open((PACKAGE/BUILDING_ATLAS).with_suffix(".png")).convert("RGB")
    n = image.width//4
    v,u = np.mgrid[:n,:n]/n
    rng = np.random.default_rng(34173)

    def grain(w,h):
        noise = rng.integers(0,256,(h,w),dtype=np.uint8)
        return np.asarray(Image.fromarray(noise).resize((n,n),Image.Resampling.BICUBIC))/128-1

    for i,colour in enumerate(((75,129,122),(181,114,71),(190,162,97))):
        for j in (0,1):
            crop = image.crop((n*i,n*j,n*(i+1),n*(j+1)))
            boards = np.asarray(crop,dtype=float)
            level = (v*25+.019*grain(11,17)+.033*np.sin(14*u+i))%1
            tint = np.asarray(colour)*boards.mean(axis=2,keepdims=True)/185
            stain = grain(9,12)+.36*grain(46,71)+.22*grain(170,191)
            flake = np.clip(5*(stain+.51*v-1.03),0,1)
            wood = np.array((87,69,54))+grain(19,87)[...,None]*25
            wash = .17*boards+.83*tint
            paint = wash+(wood-wash)*flake[...,None]
            light = 1-.53*np.exp(-(level/.12)**2)+.21*np.exp(-((level-.16)/.08)**2)
            light += .088*grain(8,184)+.045*grain(33,207)
            dark = np.clip(3*(v-.5)+.41*grain(83,9),0,1)
            paint *= (light-.28*dark)[...,None]
            image.paste(Image.fromarray(np.uint8(np.clip(paint,0,255))),(n*i,n*j))
    image.save((PACKAGE/WEATHER).with_suffix(".png"))


def loft(m):
    yield from cottage(m)
    # Deep slats screen the attic vents. The back of each workshop faces
    # the water, so the crew can reach the drying rail from the towpath.
    for side in (-1,1):
        m.box(0,3.34,side*2.153,1.18,.99,.11,WOOD)
        for j in range(5):
            m.box(0,3.39+j*.179,side*2.228,1.27,.079,.18,WOOD)
        for k in (-1,1):
            m.box(k*.67,3.29,side*2.189,.106,1.09,.16,WOOD)
        m.box(0,3.29,side*2.165,1.52,.093,.38,WOOD)
        m.box(0,4.34,side*2.165,1.52,.11,.43,WOOD)
        m.box(2.46*side,-.32,-2.21,.39,.64,.54,STONE)
        m.box(2.46*side,.32,-2.21,.33,.36,.47,STONE)
        m.box(2.46*side,.68,-2.23,.13,2.45,.13,WOOD)
    m.box(0,2.92,-2.32,5.35,.137,.19,WOOD)
    # Catenary of cork floats and a pair of drying cloths at the rail ends.
    for i in range(11):
        x = (i-5)*.45
        y = 2.84-.35*(1-(x/2.25)**2)
        m.box(x,y,-2.365,.037,2.97-y,.044,WOOD)
        m.loft([(y-.14,x,-2.375,.058,.053),(y,x,-2.375,.13,.11),
                (y+.094,x,-2.375,.074,.063)],5,WOOD)
    for k in (-1,1):
        m.box(k*2.21,1.56,-2.40,.35,1.32,.081,CLOTH)
    yield


def yards():
    # Shallow groups on either side of the steps, in each shed's local axes.
    for (x,z,yaw,scale),group in zip(SHEDS,[
        [("rain-butt",1.41,-2.89,180),("winter-store",-3.23,-.77,-90),
         ("orchard-ladder",-1.67,-2.79,180)],
        [("coopering",1.54,-2.89,180),("kindling",-3.26,.58,-90),
         ("rain-butt",3.31,.74,90)],
        [("trestle",3.24,.21,90),("winter-store",-3.27,-.36,-90),
         ("orchard-ladder",1.66,2.75,0)],
        [("rain-butt",1.44,-2.92,180),("kindling",-1.61,2.86,0),
         ("coopering",-3.27,.64,-90)],
    ],strict=True):
        c,s = cos(radians(yaw))*scale,sin(radians(yaw))*scale
        for name,a,b,turn in group:
            yield name,round(x+c*a+s*b,3),round(z-s*a+c*b,3),yaw+turn,scale
