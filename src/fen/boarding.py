"""Worn walking strips, iron nail heads and water stains on the lamp spans."""
import numpy as np
from PIL import Image, ImageDraw


def paint(base,path):
    image = base.resize((1024,1024),Image.Resampling.BICUBIC)
    rng = np.random.default_rng(990)
    z,x = np.mgrid[:80,:340]
    for i,colour in enumerate(((128,92,65),(148,115,79),(100,79,66),
                               (139,102,65),(124,104,81),(111,85,58))):
        knot = np.hypot((x-rng.uniform(61,239))*.39,z-rng.uniform(18,61))
        grain = z+1.13*np.sin(x/28+z/16)+8*np.exp(-(knot/12)**2)
        light = 1+.08*np.sin(3.1*grain)+.065*np.sin(grain*.35)+rng.normal(0,.048,x.shape)
        light -= .33*np.exp(-(np.minimum(z,79-z)/7)**2)+.34*np.exp(-(knot/5)**2)
        light += .24*np.exp(-((z-8)/2)**2)+.11*np.exp(-((x-172)/55)**2)
        rgb = colour*light[...,None]
        wet = np.clip((59-np.minimum(x,339-x)+12*np.cos(z/6))/49,0,1)
        rgb += wet[...,None]*[-48,-19,-21]
        patch = Image.fromarray(np.uint8(rgb.clip(0,255)))
        pen = ImageDraw.Draw(patch)
        for j in range(5):
            a = 0 if j%2 else 339
            b = int(rng.integers(12,68))
            c = int(rng.integers(35,111))
            pen.line([(a,b),(abs(a-c//2),b+2),(abs(a-c),b-1)],fill=(66,50,39),width=2)
        for u in (44,295):
            for v in (21,58):
                pen.ellipse((u-6,v-7,u+6,v+7),fill=(56,42,34))
                pen.ellipse((u-4,v-5,u+4,v+5),fill=(97,96,85))
                pen.line((u-3,v-4,u+2,v-4),fill=(184,162,113),width=2)
        image.paste(patch,(683,528+i*80))
    image.save(path)


def boards(m,oak,slate):
    # Keep the top plane exactly at the height of the original hull.
    for i,z in enumerate(np.linspace(-2.29,2.29,12)):
        a,b = -1.56,1.56
        c,d = z-.199,z+.199
        t,y = .03,-.10
        for face in (((a,y,d),(b,y,d),(b,t,d),(a,t,d)),((b,y,c),(a,y,c),(a,t,c),(b,t,c)),
                     ((a,y,c),(a,y,d),(a,t,d),(a,t,c)),((b,y,d),(b,y,c),(b,t,c),(b,t,d)),
                     ((a,y,c),(b,y,c),(b,y,d),(a,y,d))):
            m.simple_face(face,oak)
        j = (2,1,3,5,2,0,4,1,5,3,4,0)[i]
        lo,hi = (9+80*j)/493,(81+80*j)/493
        u,v = (1,0) if i%2 else (0,1)
        m.simple_face([(a,t,d),(b,t,d),(b,t,c),(a,t,c)],slate,[(u,hi),(v,hi),(v,lo),(u,lo)])
