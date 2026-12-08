"""The outlet journal, field tokens and the caption painting's square master."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from banks import ROOT,P,ground,shore,WEST,EAST
sys.path.insert(0,str(ROOT/'src/sedge'));from lettering import ink
TOKENS=('flood-ledger','west-float','silt-pennon','outlet-proof')
def build():
    folder=P/'ui/terrace';folder.mkdir(parents=True,exist_ok=True)
    z,x=np.mgrid[:512,:512]*(192/512);bank=shore(x,z);height=ground(x,z)
    land=np.array([205,204,180])*(.99+.016*np.cos(x/23))[...,None]
    land-=(((height%2.1)<.064)&(bank>6))[...,None]*np.array([29,26,21])
    t=np.clip(bank+.5,0,1)[...,None];rgb=land*t+np.array([103,148,150])*(1-t)
    im=Image.fromarray(np.uint8(rgb+np.random.default_rng(991).normal(0,.9,z.shape)[...,None]));d=ImageDraw.Draw(im)
    scale=512/192
    for road,col in ((WEST,'#eacb93'),(EAST,'#a5c697')):
        pts=[(round(a*scale),round(b*scale)) for a,b in road];d.line(pts,fill='#655746',width=7,joint='curve');d.line(pts,fill=col,width=3)
    for a,b,tx,ty,title in [(23,34,19,59,'Camp'),(48,50,111,107,'Twin Datums'),(63,80,79,218,'West Float'),
                            (111,119,269,284,'East Wire'),(158,145,341,410,'Old Outlet')]:
        cx=a*scale;cz=b*scale;d.line((cx,cz,tx+4,ty+4),fill='#69533b',width=2)
        d.ellipse((cx-4,cz-4,cx+4,cz+4),fill='#73593e');ink(d,(tx,ty),title,8,'#4c4135','#e6ddc3')
    ink(d,(23,455),'Siltglass Terrace',18,'#49463a');d.rectangle((6,6,505,505),outline='#7b7160',width=2);im.save(folder/'datum-chart.png')
    with Image.open(Path(__file__).parent/'paint/common-warning.png') as raw:ImageOps.fit(raw.convert('RGB'),(1024,1024),method=Image.Resampling.LANCZOS).save(folder/'common-warning.png')
    for i,k in enumerate(TOKENS):
        icon=Image.new('RGBA',(128,128));d=ImageDraw.Draw(icon);d.rounded_rectangle((3,3,124,124),14,fill='#293b3d',outline='#c6ac79',width=5)
        if i==0:
            d.polygon([(22,42),(72,27),(103,41),(104,96),(57,108),(24,91)],fill='#c9b792',outline='#80694e',width=4)
            d.line((66,33,58,102),fill='#826c4e',width=4)
            for j in range(3):d.line((32,55+j*10,52,51+j*10),fill='#79705a',width=3)
        elif i==1:
            d.ellipse((31,43,98,96),fill='#cdb56e',outline='#ede4b6',width=4)
            d.arc((30,46,99,85),4,178,fill='#8a633e',width=8);d.line((68,45,76,21),fill='#b3b4a0',width=5);d.line((63,95,50,113),fill='#a28964',width=4)
        elif i==2:
            d.polygon([(33,97),(37,56),(62,36),(96,20),(86,64),(67,85)],fill='#a8b9af',outline='#d8dec7',width=4)
            d.line((27,111,88,32),fill='#645d50',width=5)
            for j in range(4):d.line((45+9*j,83-12*j,66+7*j,74-11*j),fill='#778d89',width=3)
        else:
            d.polygon([(21,65),(50,28),(88,31),(109,64),(78,99),(44,101)],fill='#b18a51',outline='#ead294',width=5)
            d.arc((44,43,85,84),180,360,fill='#574c3b',width=7);d.line((43,76,86,76),fill='#574c3b',width=7);d.ellipse((59,77,70,87),fill='#574c3b')
        icon.resize((32,32),Image.Resampling.LANCZOS).save(folder/(k+'.png'))
if __name__=='__main__':build()
