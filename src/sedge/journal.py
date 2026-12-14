"""Cartography, the three floating journal signs and the drowned-weir painting."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from land import SHEDS,ground,bank,tow
ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'package'
from lettering import ink
def chart():
    from zones.hunting import field_chart
    towpath = [(x, tow(x)) for x in range(12, 121, 4)]
    return field_chart("sedge", (25,49), "Sedge Ferry", approaches=(towpath,))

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
