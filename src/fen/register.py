"""Folded pool chart, four brass and reed field tokens and the lamp-house story painting."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from mire import P,ROOT,BIND,HOUSE,LAMP,DRY,POOLS,pool_edge,ground
sys.path.insert(0,str(ROOT/'src/sedge'))
from lettering import ink
def chart():
    z,x=np.mgrid[:512,:512]/2;edge=pool_edge(x,z);h=ground(x,z)
    cover=np.clip(.5+edge/4,0,1)
    rgb=np.array([114,151,145])+(np.array([214,205,168])-np.array([114,151,145]))*cover[...,None]
    lines=((h%1.6)<.07)&(edge>5)&(h>5.4);rgb-=lines[...,None]*np.array([34,29,22])
    rgb+=np.random.default_rng(930).normal(0,1.7,x.shape)[...,None]
    im=Image.fromarray(rgb.clip(0,255).astype('uint8'));d=ImageDraw.Draw(im)
    for course,col in ((LAMP,'#f2ce83'),(DRY,'#a4bb8a')):
        pts=[(a*2,b*2) for a,b in course];d.line(pts,fill='#664e3e',width=7,joint='curve');d.line(pts,fill=col,width=3)
    for x,z,tx,ty,label in [(34,46,18,63,'Reed House'),(57,65,125,97,'First Lamp'),(128,115,280,180,'Wick Pool'),
                            (48,148,17,321,'Medicine Isle'),(175,152,325,279,'Shade Pool'),(205,183,367,397,'Lamp House')]:
        a,b=2*x,2*z;d.line((a,b,tx+6,ty+5),fill='#614f3c',width=2);d.ellipse((a-4,b-4,a+4,b+4),fill='#795a39',outline='#f0dcab')
        ink(d,(tx,ty),label,8,'#453d31','#e4d9b6')
    d.rounded_rectangle((16,15,254,49),radius=3,fill='#e7dcbc');ink(d,(25,21),'Lantern Fen',20,'#493f32')
    d.line((22,472,86,472),fill='#574938',width=3);d.text((92,465),'32 m',fill='#574938')
    d.rectangle((6,6,505,505),outline='#74694f',width=2);return im
def build():
    folder=P/'ui/fen';folder.mkdir(exist_ok=True,parents=True);chart().save(folder/'pool-chart.png')
    with Image.open(Path(__file__).parent/'paint/third-light.png') as source:
        ImageOps.fit(source.convert('RGB'),(1024,1024),method=Image.Resampling.LANCZOS).save(folder/'third-light.png')
    for i,key in enumerate(('spacing-stick','wick-shield','island-tonic','last-shade')):
        im=Image.new('RGBA',(128,128));d=ImageDraw.Draw(im)
        d.rounded_rectangle((3,3,124,124),14,fill='#233c3c',outline='#b9a47a',width=4)
        if i==0:
            d.polygon([(21,97),(91,17),(106,29),(36,112)],fill='#c8a777',outline='#685440',width=3)
            for n in range(5):d.line((38+10*n,90-12*n,44+10*n,96-12*n),fill='#534c42',width=4)
        elif i==2:
            d.polygon([(50,25),(77,25),(75,47),(93,64),(89,99),(65,109),(38,99),(35,65),(52,47)],fill='#86b0a0',outline='#d1d2ae',width=4)
            d.rounded_rectangle((47,16,79,34),4,fill='#ad8b60');d.line((46,72,82,76),fill='#466b61',width=6)
        else:
            col='#c8a364' if i==1 else '#899c8e';d.polygon([(25,87),(45,33),(84,24),(105,84),(73,104)],fill=col,outline='#e3ce99',width=5)
            for xx in (42,60,78):d.arc((xx,44,xx+15,80),190,355,fill='#374949',width=5)
            d.line((29,88,73,100,101,85),fill='#685338',width=5)
        im.resize((32,32),Image.Resampling.LANCZOS).save(folder/(key+'.png'))
if __name__=='__main__':build()
