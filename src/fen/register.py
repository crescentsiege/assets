"""Folded pool chart, four brass and reed field tokens and the lamp-house story painting."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from mire import P,ROOT,BIND,HOUSE,LAMP,DRY,POOLS,pool_edge,ground
sys.path.insert(0,str(ROOT/'src/sedge'))
from lettering import ink
def chart():
    from zones.hunting import field_chart
    return field_chart("fen", (55,45), "Lantern Fen", approaches=(LAMP, DRY))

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
