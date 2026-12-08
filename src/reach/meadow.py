"""Paint cool hollows, sun-bleached grass and clover drifts in Bellwater world space."""
from math import cos, sin, pi
import numpy as np
from PIL import Image, ImageDraw
from groundcover import smooth

COLONIES=((55,35,3.2,2.4),(32,24,4.5,2.7),(81,56,4.1,2.3),
          (103,49,3.5,3.4),(49,59,4,2.3),(19,14,3.6,1.8),(73,30,2.1,2.3))


def colonies(x,z):
    drift=np.zeros_like(x,dtype=float)
    for cx,cz,rx,rz in COLONIES:
        distance=((x-cx)/rx)**2+((z-cz)/rz)**2
        drift=np.maximum(drift,smooth(1-distance+.15*np.sin(1.2*x+.8*z)))
    return drift


def pigment(x,z,grass):
    # A diagonal band of dry ground, broken by damp pockets and shorter crosswise strokes.
    field=(.63*np.sin(.110*x+.065*z+.55*np.sin(z*.09))+
           .37*np.cos(.048*x-.15*z))
    sun=smooth((field+.28)/1.22)
    hollow=smooth((.28-field)/1.22)
    # Keep coarse brushwork in the thin overlay so the ground blades remain visible.
    brush=.90+.10*np.cos(2.7*x+1.3*z+.43*np.sin(z*5))
    colony=colonies(x,z)
    bright=sun*.56
    shade=hollow*.62
    clover=colony*.18
    opacity=bright+shade+clover
    rgb=(bright[...,None]*[174,155,74]+shade[...,None]*[32,57,49]+clover[...,None]*[112,142,77])
    rgb/=np.maximum(.001,opacity[...,None])
    return rgb,(.5*np.minimum(.68,opacity)*grass*brush)


def light_map():
    from groundcover import fields
    texels=np.arange(1024)
    # TER-021 colour-map records have separate guards. This near pass instead
    # uses the centred six of each light-map cell's eight texels.
    pos=texels//8+(texels%8-.5)/6
    out=np.zeros((1024,1024,4),dtype=np.uint8)
    for start in range(0,1024,32):
        x,z=np.meshgrid(pos,pos[start:start+32])
        weights,_=fields(x,z)
        rgb,alpha=pigment(x,z,weights[:,:,:3].sum(2))
        out[start:start+32,:,:3]=np.uint8(np.rint(rgb))
        out[start:start+32,:,3]=np.uint8(np.rint(255*alpha))
    return Image.fromarray(out)


def clover_tile(material,seed):
    # Leave a generous unpainted perimeter to preserve the exact eight-way joins.
    rng=np.random.default_rng(seed)
    img=Image.fromarray(material.copy())
    draw=ImageDraw.Draw(img)
    for _ in range(25):
        x,y=rng.uniform(20,235,2)
        blade=float(rng.uniform(3,6)); turn=float(rng.uniform(0,2*pi))
        for i in range(3):
            a=turn+2*pi*i/3
            dx,dy=cos(a)*blade,sin(a)*blade
            leaf=[(x,y),(x+dx-dy*.53,y+dy+dx*.53),(x+1.62*dx,y+1.62*dy),
                  (x+dx+dy*.56,y+dy-dx*.56)]
            draw.polygon(leaf,fill=(64,99,48))
            draw.line((x+.44*dx,y+.44*dy,x+1.28*dx,y+1.28*dy),fill=(151,169,91),width=1)
        if rng.random()<.60:
            draw.line((x,y,x+3,y-8),fill=(92,119,56),width=2)
            for px,py in ((2,-9),(5,-9),(0,-7),(3,-7),(6,-7),(3,-5)):
                tone=int(rng.integers(0,23))
                draw.ellipse((x+px-1,y+py-1,x+px+1,y+py+1),fill=(226-tone,219-tone,178-tone))
    return img
