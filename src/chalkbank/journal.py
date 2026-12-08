"""The cut reader’s folded survey, inset symbols and the four hand-in tokens."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from basin import ROOT,P,ground,cover,coast,ROUTES
import sys
sys.path.insert(0,str(ROOT/'src/sedge'))
from lettering import ink

def chart():
    z,x=np.mgrid[:512,:512]/2
    h=ground(x,z);w=cover(x,z)
    hues=np.array([(206,198,163),(189,166,122),(236,223,188),(141,169,166),(164,151,135),(186,183,148)])
    # Water and its bank form one continuous wash. Survey contours begin inland.
    bank=z-coast(x)
    rgb=(w@hues)/w.sum(axis=-1,keepdims=True)
    river=np.stack((124+.25*bank,160+.18*bank,163+.12*bank),axis=-1)
    dry=np.clip((bank+1)/2,0,1)[...,None]
    rgb=river*(1-dry)+rgb*dry
    contour=((h%2.5)<.10) & (bank>37) & (z>64)
    rgb-=contour[...,None]*np.array([25,23,19])
    rgb+=np.random.default_rng(598).normal(0,.9,h.shape)[...,None]
    im=Image.fromarray(rgb.clip(0,255).astype('uint8'));d=ImageDraw.Draw(im)
    for i,route in enumerate(ROUTES):
        pts=[(2*a,2*b) for a,b in route]
        d.line(pts,fill='#6a5949',width=7,joint='curve');d.line(pts,fill='#f4dfad' if i!=1 else '#c69463',width=3)
    for xx,zz,tx,ty,label in [(52,43,14,116,'Chalk Wharf'),(84,103,18,201,'Old Datum'),(108,135,91,278,'Spoil Sledge'),(165,109,359,195,'Lime Kiln'),(172,183,355,358,'High Bench'),(184,156,373,305,'Hart Ledge')]:
        a,b=2*xx,2*zz;d.line((a,b,tx+8,ty+7),fill='#584a36',width=2)
        d.ellipse((a-4,b-4,a+4,b+4),fill='#845941',outline='#f6e5bb')
        ink(d,(tx,ty),label,8,'#503f31','#dfd4b6')
    d.rounded_rectangle((15,417,286,442),radius=3,fill='#e5dbbe')
    ink(d,(22,420),'Chalkbank Reach',18,'#443c32')
    ink(d,(24,444),'Two ways to the high bench',10,'#594b3e')
    d.line((25,478,89,478),fill='#584c3b',width=3);d.text((94,471),'32 m',fill='#584c3b')
    d.rectangle((6,6,505,505),outline='#71644d',width=2);return im
def build():
    d=P/'ui/chalkbank';d.mkdir(parents=True,exist_ok=True);chart().save(d/'survey.png')
    for k,name in enumerate(('datum-squeeze','chalk-weight','kiln-tally','step-sling')):
        im=Image.new('RGBA',(128,128));p=ImageDraw.Draw(im)
        p.rounded_rectangle((4,4,123,123),13,fill='#323f40',outline='#bea880',width=4)
        if k in (0,2):
            p.polygon([(20,32),(87,20),(110,90),(44,110)],fill='#daa971' if k else '#d2c9aa',outline='#4d4a40',width=4)
            for y in (38,53,68,83):p.line((37+(y-38)//3,y+5,79+(y-38)//4,y-3),fill='#796e55',width=4)
            if k==2:p.line((41,29,65,105),fill='#934e39',width=9)
        elif k==1:
            p.polygon([(29,85),(42,42),(80,34),(103,80),(74,102)],fill='#cec7a7',outline='#736b56',width=4)
            p.polygon([(42,42),(80,34),(76,60),(34,76)],fill='#eee2bd');p.arc((47,17,76,57),175,360,fill='#c69b54',width=8)
        else:
            p.line([(24,42),(52,81),(88,96),(108,69),(72,86),(38,35)],fill='#c19b65',width=12,joint='curve')
            p.polygon([(38,49),(59,39),(85,70),(67,89)],fill='#839c99',outline='#c2c6ab',width=4)
        im.resize((32,32),Image.Resampling.LANCZOS).save(d/(name+'.png'))
if __name__=='__main__':build()
