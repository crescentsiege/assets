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
    from zones.hunting import field_chart
    return field_chart("reach", (31,39), "Bellwater Reach", approaches=(ROAD, TRAIL))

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
