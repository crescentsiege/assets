"""The cut reader’s folded survey, inset symbols and the four hand-in tokens."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from basin import ROOT,P,ground,cover,coast,ROUTES
import sys
sys.path.insert(0,str(ROOT/'src/sedge'))
from lettering import ink

def chart():
    from zones.hunting import field_chart
    return field_chart("chalkbank", (55,45), "Chalkbank Reach", approaches=ROUTES)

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
