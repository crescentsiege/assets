"""Inventory silhouettes, the skill journal lock and the return of Bellrest's bell."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from soundscape import loop, PACKAGE, RATE, TAU


def tokens():
    # Draw at eight times the inventory size for smooth thread and metal edges.
    folder = PACKAGE/'ui/twinlight'
    for item in ('silk','pin','clapper','unlearned'):
        image = Image.new('RGBA',(256,256))
        brush = ImageDraw.Draw(image)
        def coords(values):
            return [round(8*v) for v in values]
        def oval(box,colour,outline=None,width=1):
            brush.ellipse(coords(box),colour,outline,round(8*width))
        def shape(points,colour):
            brush.polygon(coords(points),colour)
        def line(points,colour,width):
            brush.line(coords(points),colour,round(8*width),joint='curve')
        dark,shade,gold,light = '#482329','#ac5325','#efad3c','#fff5ab'
        if item=='silk':
            for i in range(5):
                x = 9+3*i
                line([14,29,x,17,x-3+i,7],dark,2.8)
                line([14,29,x,17,x-3+i,7],'#83bca1',1.25)
                oval([x-5+i,3+i%2*4,x+i,17+i%2],'#d2e1cb','#305675',.8)
                line([x-4+i,9+i%2*3,x-2+i,5+i%2*4],'#fffde3',1.5)
            line([10,21,18,24,24,21],dark,4)
            line([10,21,18,24,24,21],'#eb5c33',2.4)
            line([10,20,15,22],'#ffbe60',.9)
        elif item=='pin':
            line([5,27,21,11],dark,6)
            line([5,27,21,11],shade,4.3)
            line([5,26,21,10],light,1.8)
            oval([12,2,30,20],gold,dark,1.6)
            oval([15.5,5.5,26.5,16.5],(0,0,0,0),shade,1.3)
            line([14,10,16,6,20,4],light,1.5)
            line([6,21,11,26],dark,3.8)
            line([6,21,11,26],gold,2.2)
        elif item=='unlearned':
            # The journal supplies the navy slot. Keep a clear margin
            # around the shackle so the bottom of the slot shows through.
            ink = '#141a26'
            oval([8,3,24,20],'#aac6c9',ink,1.3)
            oval([11.5,6.5,20.5,17],(0,0,0,0),ink,1)
            line([10,10,11,7,14,5],'#fff3ce',1.2)
            shape([5,12,27,12,27,25,23,29,9,29,5,25],ink)
            shape([6.5,13.5,25.5,13.5,25.5,24,22,27.5,10,27.5,6.5,24],'#a16234')
            shape([7,14,25,14,23,23,21,25,10,25,7,23],'#d7a354')
            line([7.5,22,7.5,15,24,15],'#ffe19c',1.3)
            oval([13.4,16.5,18.6,21.5],ink)
            shape([15,19,17,19,18.4,24,13.6,24],ink)
        else:
            oval([11,1,21,11],gold,dark,1.2)
            oval([14,4,18,8],dark)
            shape([11,8,21,8,19,18,25,25,16,31,7,25,13,18],dark)
            shape([12,9,20,9,18,18,23,24,16,29,9,24,14,18],shade)
            oval([7,15,25,29],gold,dark,1.4)
            shape([15,17,23,20,23,24,18,28,13,26,18,23],shade)
            line([13,10,18,10],gold,2)
            line([11,22,12,20,15,18],light,2.2)
            line([9,23,16,25,23,23],dark,1)
        image.resize((32,32),Image.Resampling.LANCZOS).save(folder/(item+'.png'))


def bell():
    # Two pulls. A shorter echo answers across the water after each strike.
    bus = np.zeros((RATE*14,2))
    partials = [(.5,.44,3.8),(1,.92,3.2),(1.191,.37,1.7),(1.502,.24,1.6),
                (2.005,.42,1.45),(2.73,.12,.8),(3.166,.08,.51),(4.13,.07,.22)]
    for at,volume,pan in [(.35,1,-.17),(1.58,.22,.78),(4.52,.95,.13),(5.98,.24,-.76)]:
        start = round(at*RATE)
        t = np.arange(len(bus)-start)/RATE
        ring = np.zeros_like(t)
        for ratio,gain,decay in partials:
            phase = TAU*ratio*293.665*t
            ring += gain*np.exp(-t/decay)*(np.sin(phase)+.32*np.sin(phase*1.0018))
        ring *= volume*np.minimum(1,t*500)*np.minimum(1,(t[-1]-t)/2)
        bus[start:] += ring[:,None]*np.sqrt([1-pan,1+pan])
    loop('music/twinlight','two-pulls',bus,.69)


if __name__=='__main__':
    tokens()
    bell()
