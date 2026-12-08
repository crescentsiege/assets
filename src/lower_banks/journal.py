"""Bellwater's ridge register, drawn in world coordinates on the survey grid."""
from pathlib import Path
import sys
import tomllib
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'src/reach'), str(ROOT/'src/sedge')]
from landscape import ROAD, TRAIL
from lettering import ink

def chart():
    grid = Image.open(ROOT/'package/terrain/data/reach/height.png')
    terrain = tomllib.loads((ROOT/"package/terrain/reach.terrain.toml").read_text())
    low,high = terrain["height"]["range"]
    heights = low + np.asarray(grid, dtype=float) * (high-low)/65535
    h = np.asarray(Image.fromarray(heights[:128,:128].astype('float32')).resize((512,512),Image.Resampling.BICUBIC))
    land = np.asarray(Image.open(ROOT/'package/terrain/data/reach/far-colour.png').convert('RGB').resize((512,512)),float)
    y,x = np.mgrid[:512,:512]
    contours = np.exp(-(np.minimum(h%1.2,1.2-h%1.2)/.05)**2)
    dy,dx = np.gradient(h)
    tone = 1 - .13*contours - .38*dx - .25*dy + .014*np.cos((x+y)*2)
    colour = (.72*np.array([216,202,159]) + .28*land)*tone[...,None]
    wet = (h < terrain["water"][0]["centre"][1]) & (x>=64*4) & (x<=112*4) & (y>=6*4) & (y<=42*4)
    ripple = 1+.045*np.cos(y*.7+.8*np.sin(x*.09))
    colour = np.where(wet[...,None],np.array([98,142,142])*ripple[...,None],colour)
    im = Image.fromarray(np.uint8(np.clip(colour,0,255)))
    d = ImageDraw.Draw(im)
    for trail,colour,width in [(TRAIL,'#797e61',3),(ROAD,'#826345',5)]:
        points=[(x*4,z*4) for x,z in trail]
        d.line(points,fill=colour,width=width,joint='curve')
        d.line(points,fill='#f2e0b2',width=1)
    village=tomllib.loads((ROOT/"src/reach/areas/village.toml").read_text())
    for group in village["place"]:
        if "cottage" in group["shape"]:
            for x,z,angle,scale in group["instances"]:
                px,py=4*x,4*z
                d.polygon([(px-5,py),(px,py-5),(px+5,py),(px+4,py+4),(px-4,py+4)],fill="#926f50")
    d.arc((309,336,323,350),12,305,fill="#6b6454",width=3)
    d.arc((416,370,432,384),180,360,fill="#635947",width=4)
    server=tomllib.loads((ROOT/"src/zones/reach.cszsrv").read_text())
    ferry, = (row for row in server["warp"] if row["to_zone"]==2)
    fx, fz, _ = ferry["trigger"]["circle"]
    for x,z,label,ox,oy in [(31,39,'The green',-75,14),(48,23,'Lake beds',8,2),(55,60,'Bramble run',-88,8),
                             (76,77,'Watch register',-117,-19),(fx,fz,'Ferry arch',-84,8),(87,89,'Stone hollow',-80,17)]:
        a,b=4*x,4*z
        d.ellipse((a-5,b-5,a+5,b+5),fill='#90513e',outline='#fff3ca',width=2)
        ink(d,(a+ox,b+oy),label,9,'#493627','#eee0b9')
    ink(d,(20,20),'Bellwater',25,'#41382e','#e4d8ad')
    ink(d,(235,23),'The ridge register',11,'#614b36')
    d.line((27,477,107,477),fill='#514833',width=3)
    ink(d,(27,483),'0             20 M',7,'#493c2c')
    for border in (6,10):d.rectangle((border,border,511-border,511-border),outline='#817758')
    return im

def stake():
    im=Image.new('RGBA',(128,128));d=ImageDraw.Draw(im)
    d.rounded_rectangle((3,3,124,124),radius=17,fill='#283b3d',outline='#a99777',width=4)
    d.polygon([(21,108),(35,75),(85,20),(105,13),(99,30),(109,23),(99,47),(55,91)],fill='#aa7850',outline='#452e25',width=4)
    d.line([(32,98),(51,77),(88,36)],fill='#dfb786',width=4)
    for i in range(3):d.line((55+i*5,58-i*5,74+i*5,71-i*5),fill='#463c2e',width=4)
    return im.resize((32,32),Image.Resampling.LANCZOS)

if __name__=='__main__':
    target=ROOT/'package/ui/lower-banks'
    target.mkdir(exist_ok=True)
    chart().save(target/'register.png')
    stake().save(target/'wallow-stake.png')
