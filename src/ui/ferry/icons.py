"""Paint miniature enamel cameos on a 32 px grid with supersampled edges."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from assetlib import PACKAGE

TOOLS=('towline-hanger','osier-bow','plumb-staff','sounding-mace')
GARMENTS=('sounder-upper','sounder-lower','kilnwright-upper','kilnwright-lower')
S=6


def paint(name,proof=False):
    im=Image.new('RGBA',(32*S,32*S))
    d=ImageDraw.Draw(im)
    def coords(points):
        return [(int(x*S),int(y*S)) for x,y in points]
    def poly(points,fill):
        d.polygon(coords(points),fill)
    def stroke(points,fill,width=1):
        d.line(coords(points),fill,width=round(S*width),joint='curve')
    def oval(box,fill):
        d.ellipse(tuple(int(n*S) for n in box),fill)
    gold='#cf9c5f'; light='#ffdc9a'; silver='#d9e8e2'; dark='#302e34'
    border=[(3,1),(27,1),(31,5),(31,27),(27,31),(4,31),(1,28),(1,4)]
    poly(border,'#8d7c60')
    poly([(4,2),(26,2),(30,6),(30,26),(26,30),(5,30),(2,27),(2,5)],'#253841')
    stroke([(4,26),(4,7),(7,4),(25,4)],'#354954',.75)
    if name==TOOLS[0]:
        poly([(10,22),(12,17),(19,12),(26,4),(26,10),(22,16),(14,21)],'#86a6ac')
        stroke([(11,21),(20,15),(25,9),(26,4)],silver,1.45)
        stroke([(5,27),(12,18)],'#a77756',2.9)
        stroke([(7,17),(10,16),(15,22),(18,21)],gold,2)
        oval((3,24,8.3,29),gold);oval((4.5,25.4,7,27.8),dark)
    elif name==TOOLS[1]:
        stroke([(5,26),(10,16),(17,10),(26,5)],'#8b6449',3.1)
        stroke([(4,26),(9,16),(17,9),(26,4)],'#e0c586',1.8)
        stroke([(5,26),(21,22),(26,5)],'#d1cdb3',1)
        stroke([(10,16),(15,11.7)],'#5b453a',3)
        stroke([(5,25),(7,21)],light,1.9);stroke([(22,6),(26,4)],light,1.9)
    elif name==TOOLS[2]:
        stroke([(5,28),(20,12)],'#624d3c',3.6);stroke([(4,27),(19,11)],'#b39765',1.6)
        stroke([(18,14),(17,8),(21,4),(27,4),(27,10),(24,15),(18,14)],gold,1.7)
        poly([(24,6),(25,10),(19,12),(21,7)],'#53bdb6')
        stroke([(24,6),(21,7),(19,12)],'#d2fff1')
    elif name==TOOLS[3]:
        stroke([(5,27),(19,13)],'#96694c',3)
        poly([(15,14),(15,9),(19,5),(25,4),(28,8),(25,15),(20,18)],gold)
        stroke([(15,13),(17,8),(22,5),(25,5)],light,1.4)
        for x,y in ((18,10),(23,8),(22,13)):
            oval((x-1.1,y-1.3,x+1,y+1.7),'#4c403a')
    elif name in GARMENTS:
        solar=name.startswith('kiln')
        cloth,shade,trim=('#d4b17c','#926948','#e7a667') if solar else ('#7b8cad','#414e76','#c9d5ca')
        if name.endswith('upper'):
            poly([(11,5),(15,7),(20,5),(25,9),(28,15),(24,17),(21,14),(23,26),(17,25),(14,27),(8,26),(10,14),(7,17),(4,14),(7,8)],cloth)
            poly([(15,8),(18,10),(17,24),(14,26)],shade)
            stroke([(10,21),(17,22),(22,21)],trim,1.2)
            stroke([(11,6),(14,9),(16,9),(20,6)],shade,1.4)
            if solar:
                poly([(20,6),(24,8),(26,11),(23,14),(19,10)],gold)
                stroke([(20,6),(24,8),(26,11)],light)
            else:
                for y in (13,16,19):stroke([(11,y),(13,y)],silver)
        else:
            poly([(8,5),(23,5),(24,13),(22,26),(17,28),(16,17),(14,17),(12,27),(7,26),(7,16)],cloth)
            stroke([(8,8),(23,8)],'#58483e',2.1)
            for x in (10,20):
                for y in (13,16.5,20,23.5):
                    stroke([(x-2,y+1.2),(x+2,y-.6 if solar else y+1.2)],trim,1.15)
            stroke([(16,12),(16,17),(14,20)],shade,1.3)
    else:
        poly([(6,15),(17,6),(26,11),(25,19),(14,27),(6,23)],'#a46542')
        poly([(6,15),(17,6),(26,11),(14,20)],'#e1a571')
        poly([(10,14),(17,9),(22,11.5),(14,17)],'#543f36')
        stroke([(6,15),(14,20),(26,11)],light,1.3)
        stroke([(14,21),(14,26)],'#cca075',1.6)
    if proof:
        oval((19,19,30,30),'#213139');oval((20,20,29,29),'#d3e0cc')
        stroke([(22,24),(24,26),(27,22)],'#395951',1.45)
    return im.resize((32,32),Image.Resampling.LANCZOS)


if __name__=='__main__':
    dest=PACKAGE/'ui/icons/ferry'
    dest.mkdir(exist_ok=True,parents=True)
    for name in (*TOOLS,*GARMENTS,'copper-ferrule'):
        paint(name).save(dest/(name+'.png'))
        if name in TOOLS:
            paint(name,True).save(dest/('proofed-'+name+'.png'))
