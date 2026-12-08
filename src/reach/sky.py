"""Paint periodic scrolling cloud banks and optical sprites for Bellwater's sky."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from assetlib import PACKAGE
DEST=PACKAGE/"environment/sky"

def rgba(name,rgb,alpha):
    array=np.dstack((*np.broadcast_arrays(*rgb,alpha)[:3],np.clip(alpha,0,255)))
    Image.fromarray(np.uint8(np.clip(array,0,255))).save(DEST/(name+".png"))

def sunlight(name, rgb, brightness):
    # The three optical layers use ONE + ONE. Put the falloff in RGB so
    # texels outside the disc contribute no light at any camera angle.
    falloff = np.clip(brightness / 255, 0, 1)
    rgba(name, tuple(channel * falloff for channel in rgb), brightness)

def field(freq,seed,stretch):
    # Bicubic interpolation across a periodic lattice keeps the dome's wrap clean.
    rng=np.random.default_rng(seed)
    nx,ny=freq,max(2,round(freq/stretch))
    grid=rng.integers(0,256,(ny,nx),dtype=np.uint8)
    mosaic=Image.fromarray(np.tile(grid,(3,3))).resize((768,768),Image.Resampling.BICUBIC)
    return np.asarray(mosaic.crop((256,256,512,512)),dtype=float)/255

def clouds(name,seed,stretch,threshold,opacity):
    v=sum(w*field(k,seed+k,stretch) for w,k in ((.48,5),(.26,11),(.17,22),(.09,46)))
    mass=np.clip((v-threshold)*3.6,0,1)
    edge=np.clip((v-np.roll(v,4,axis=0))*1.8+.48,0,1)
    if name=="storm":
        rgb=(77+86*edge,87+91*edge,108+92*edge)
    else:
        rgb=(173+78*edge,182+65*edge,201+44*edge)
    rgba(name,rgb,mass*opacity)

def main():
    DEST.mkdir(exist_ok=True,parents=True)
    clouds("mare-tails",131,2.8,.38,170)
    clouds("silver-cumulus",211,1.38,.40,224)
    clouds("storm",351,1.9,.24,240)
    y,x=np.mgrid[-1:1:128j,-1:1:128j]
    r=np.hypot(x,y)
    sunlight("sun",(255,245-35*r,198-45*r),255*np.clip((.82-r)*17,0,1))
    sunlight("halo",(255,210-18*r,159-20*r),190*np.maximum(0,1-r)**2.1)
    sunlight("flare",(255,231,192),145*np.maximum(0,1-r)**3+
         55*np.exp(-((r-.70)/.066)**2))
    phases=Image.new("RGBA",(512,256))
    cut=np.sqrt(np.maximum(0,1-(x/.86)**2-(y/.86)**2))
    crater=np.ones_like(r)
    for cx,cy,rad in ((-.26,.23,.14),(.21,-.31,.20),(-.37,-.20,.08),(.34,.32,.12),(.04,.09,.07)):
        edge=np.hypot(x-cx,y-cy)/rad
        crater-=.17*np.exp(-edge**4)
        crater+=.12*np.exp(-((edge-.96)/.14)**2)
    for i in range(8):
        phase=(i+1)*np.pi/4
        light=np.clip(4*((x/.86)*np.sin(phase)+cut*(-np.cos(phase))),0,1)
        lum=(.19+.81*light)*crater
        pixels=np.dstack((214*lum,222*lum,239*lum,np.clip((.86-r)*65,0,1)*252))
        phases.paste(Image.fromarray(np.uint8(np.clip(pixels,0,255))),((i%4)*128,(i//4)*128))
    phases.save(DEST/"moon-phases.png")
    flake=Image.new("RGBA",(128,128));pen=ImageDraw.Draw(flake)
    for a in range(6):
        angle=a*np.pi/3
        def point(d,off=0):
            return (64+d*np.cos(angle)-off*np.sin(angle),64+d*np.sin(angle)+off*np.cos(angle))
        pen.line((point(0),point(56)),fill=(220,234,248,225),width=4)
        for d in (21,36):
            for sign in (-1,1):pen.line((point(d),point(d+10,sign*9)),fill=(209,225,246,213),width=3)
    flake.resize((64,64),Image.Resampling.LANCZOS).save(DEST/"snow.png")
if __name__=="__main__": main()
