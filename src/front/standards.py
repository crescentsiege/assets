"""Three objective emblems woven on undyed, indigo and crimson field cloth."""
from pathlib import Path
import math
import numpy as np
from PIL import Image,ImageDraw

def build():
    dest=Path(__file__).resolve().parents[2]/'package/environment/standards'
    dest.mkdir(parents=True,exist_ok=True)
    for kind,base,thread in [('neutral',(179,162,130),(91,77,54)),('accord',(55,62,113),(229,226,191)),
                             ('dominion',(148,47,42),(242,187,88))]:
        shape=Image.new('L',(256,256));d=ImageDraw.Draw(shape)
        if kind=='neutral':
            d.polygon([(54,125),(75,116),(192,116),(209,125),(188,136),(73,136)],fill=255)
        elif kind=='accord':
            d.ellipse((63,40,207,195),fill=255);d.ellipse((96,27,220,157),fill=0)
        else:
            d.ellipse((95,84,163,152),fill=255)
            for j in range(12):
                a=j*math.pi/6
                d.polygon([(129+42*math.cos(a-.09),118+42*math.sin(a-.09)),
                           (129+68*math.cos(a),118+68*math.sin(a)),
                           (129+42*math.cos(a+.09),118+42*math.sin(a+.09))],fill=255)
        d.rectangle((7,6,248,249),outline=255,width=4)
        y,x=np.mgrid[:256,:256]
        mark=np.asarray(shape)[...,None]/255
        weave=(.95+.095*np.cos(x/24+.4*np.sin(y/48))+.018*np.cos(y*math.pi)+.015*np.sin(x*.91))[...,None]
        rgb=np.uint8(np.clip(((1-mark)*base+mark*thread)*weave,0,255))
        im=Image.fromarray(rgb).convert('RGBA')
        if kind=='accord':
            draw=ImageDraw.Draw(im);draw.polygon([(89,255),(127,199),(165,255)],fill=(0,0,0,0))
        im.save(dest/(kind+'.png'))

if __name__=='__main__':build()
