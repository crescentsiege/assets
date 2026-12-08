"""Cartography, the three floating journal signs and the drowned-weir painting."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from land import SHEDS,ground,bank,tow
ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'package'
from lettering import ink
def chart():
    yy,xx=np.mgrid[:512,:512];x=(xx+.5)/4;z=(yy+.5)/4;h=ground(x,z)
    water=h<2.55;d=z-bank(x)
    dy,dx=np.gradient(h,.25)
    contours=np.exp(-(np.minimum(h%1.6,1.6-h%1.6)/.057)**2)
    shade=1-.16*dx-.12*dy-.19*contours+.035*np.sin(.085*x+.17*z)
    land=np.array([197,179,134])*shade[...,None]
    stripes=.09*np.cos(d*2)+.035*np.sin(x*1.18+d)
    sea=np.array([75,124,128])*(1+stripes[...,None])
    im=Image.fromarray(np.uint8(np.clip(np.where(water[...,None],sea,land),0,255)))
    draw=ImageDraw.Draw(im)
    path=[(i,round(4*tow(i/4))) for i in range(15,495)]
    draw.line(path,fill='#796547',width=5);draw.line(path,fill='#f4d9a1',width=2)
    def tag(x,z,name,align='lm'):
        px,py=round(4*x),round(4*z)
        draw.ellipse((px-4,py-4,px+4,py+4),fill='#744435',outline='#fbe8b6',width=1)
        ink(draw,(px+7,py-12),name,8,'#392f28','#e2cca3')
    for a,b,_,_ in SHEDS:draw.polygon([(4*a-5,4*b),(4*a,4*b-6),(4*a+6,4*b),(4*a+5,4*b+4),(4*a-4,4*b+4)],fill='#755544')
    tag(25,49,'Rope Landing');tag(62,70,'Boar grounds');tag(89,40,'Last Gauge')
    tag(99,50,'Shard Rise')
    # Sounding notes sit clear of the ferry scale and the existing towpath.
    for x,z,tx,ty,title in [(112,16,331,27,'Chalk freight'),(46,13,127,85,'Far rushes'),(70,87,307,378,'Deep wallows')]:
        px,py=4*x,4*z
        draw.line([(px,py),(tx+5,ty+9)],fill='#71523a',width=2)
        draw.ellipse((px-4,py-4,px+4,py+4),fill='#82503c',outline='#f4ddb0')
        ink(draw,(tx,ty),title,8,'#49372d','#f0deb2')
    ink(draw,(20,22),'Sedge Ferry',24,'#332f29','#dfc99c')
    ink(draw,(22,436),'Soundings of the north bank',10,'#4d4938')
    ink(draw,(60,118),'S E D G E   W A T E R',9,'#eff0d9','#446a68')
    draw.line((27,468,107,468),fill='#393c33',width=3)
    for px in (27,67,107):draw.line((px,464,px,472),fill='#393c33',width=2)
    ink(draw,(27,475),'0              20 M',8,'#393c33')
    draw.rectangle((6,6,505,505),outline='#74664b',width=2);draw.rectangle((10,10,501,501),outline='#978260')
    return im

def marker(name):
    im=Image.new('RGBA',(128,128));d=ImageDraw.Draw(im)
    colour={'available':'#f3c667','active':'#77bec9','ready':'#a3e4a1'}[name]
    d.polygon([(64,7),(103,46),(103,80),(64,118),(25,80),(25,46)],fill='#263b42',outline=colour,width=6)
    if name=='available':
        d.polygon([(56,31),(72,31),(69,68),(59,68)],fill=colour);d.ellipse((58,77,70,89),fill=colour)
    elif name=='active':
        d.line([(41,68),(56,54),(69,63),(87,44)],width=7,fill=colour);d.polygon([(74,43),(88,40),(87,54)],fill=colour)
    else:d.line([(40,64),(58,80),(88,43)],fill=colour,width=10,joint='curve')
    return im

def build():
    ui=PACKAGE/'ui/sedge';ui.mkdir(exist_ok=True,parents=True)
    chart().save(ui/'soundings.png')
    with Image.open(Path(__file__).parent/'paint/drowned-weir.png') as im:
        ImageOps.fit(im.convert('RGB'),(1024,1024),method=Image.Resampling.LANCZOS).save(ui/'drowned-weir.png')
    fx=PACKAGE/'fx/sedge';fx.mkdir(exist_ok=True,parents=True)
    for name in ('available','active','ready'):
        marker(name).save(fx/(name+'.png'))
        (fx/(name+'.effect.toml')).write_text(f'''life = 0
[[part]]
kind = "billboard"
frames = ["fx/sedge/{name}.ktx2"]
blend = ["src_alpha","inv_src_alpha"]
address = "clamp"
offset = [0,2.35,0]
life = 0
fade_in = 0.12
fade_out = 0.1
frame_rate = 0
[part.billboard]
width = 0.46
height = 0.46
board_count = 1
''')
if __name__=='__main__':build()
