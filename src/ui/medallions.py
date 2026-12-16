"""Seven Bellrest field shortcuts. Paint four states from the same line drawings."""
from pathlib import Path
from math import cos, sin, tau

from PIL import Image, ImageDraw

SIZE = 40
S = 6
GOLD = '#ffe1a0'
INK = '#0d2032'
SEA = '#69d3c5'


def coin(index, state, gold, teal):
    im = Image.new('RGBA', (SIZE*S, SIZE*S))
    pen = ImageDraw.Draw(im)
    def points(p):
        return [round(v*S) for v in p]
    def disk(x, y, r, fill):
        pen.ellipse(points((x-r, y-r, x+r, y+r)), fill)
    def line(*p, width=1.6, fill=gold):
        pen.line(points(p), fill, round(width*S), joint='curve')
    def face(*p, fill=gold):
        pen.polygon(points(p), fill)

    disk(20,20,19.8,INK)
    disk(20,20,18.8,('#c49752','#754829','#ffe897','#61707b')[state])
    pen.arc(points((1.2,1.2,38.8,38.8)), 200, 326, gold, S)
    disk(20,20,17.5,('#11293d','#081627','#24576b','#1b2833')[state])
    pen.arc(points((4,4,36,36)), 24, 150, teal, S)
    face(17,3,20,1,23,3,20,5,fill=teal)
    if index == 0:  # traveller in a high collar
        disk(20,15,5,gold)
        face(10,28,12,23,17,20,20,24,23,20,28,23,30,28)
        line(17,23,20,28,23,23,fill=teal)
    elif index == 1:  # leather satchel
        line(16,14,17,11,23,11,24,14)
        face(11,14,29,14,29,27,27,29,13,29,11,27)
        line(11,17,16,21,24,21,29,17,fill=INK)
        face(18,19,22,19,22,24,18,24,fill=teal)
    elif index == 2:  # a star kindled above an open hand
        face(21,8,23,15,29,17,23,19,21,25,19,19,13,17,19,15)
        line(10,21,16,27,23,28,30,22,width=2.2,fill=teal)
        disk(13,12,1.4,teal)
    elif index == 3:  # book with a loose ribbon
        face(9,12,15,12,19,14,19,29,15,27,9,27)
        face(21,14,25,12,31,12,31,27,25,27,21,29)
        line(25,12,25,22,width=2.8,fill=teal)
        for y in (17,20,23):
            line(11,y,17,y+1,width=1,fill=INK)
    elif index == 4:  # north needle over the valley
        face(9,15,16,12,23,15,30,12,30,26,23,29,16,26,9,29,fill=teal)
        line(16,12,16,26,width=1,fill=INK)
        line(23,15,23,29,width=1,fill=INK)
        face(11,25,20,15,29,25,fill=INK)
        face(18,22,25,9,23,24)
    elif index == 5:  # party
        for x in (12,28):
            disk(x,17,3,teal)
            disk(x,25,4,teal)
        disk(20,24,7,INK)
        disk(20,14,5,INK)
        disk(20,14,4,gold)
        face(14,28,15,22,20,19,25,22,26,28)
    else:  # settings dial
        for n in range(8):
            x,y = cos(n*tau/8), sin(n*tau/8)
            line(20+6*x,20+6*y,20+11*x,20+11*y,width=3.6)
        disk(20,20,8,gold)
        disk(20,20,5,INK)
        disk(20,20,2.8,teal)
    return im.resize((SIZE,SIZE), Image.Resampling.LANCZOS)


if __name__ == '__main__':
    out = Path(__file__).resolve().parents[2]/'package/ui/twinlight'
    atlas = Image.new('RGBA',(SIZE*7,SIZE*4))
    for state, (gold,teal) in enumerate(((GOLD,SEA),(SEA,'#f2bc65'),('#fff3bb','#b5fff4'),
                                         ('#83929e','#61707b'))):
        for i in range(7):
            atlas.paste(coin(i,state,gold,teal),(i*SIZE,state*SIZE))
    atlas.save(out/'medallions.png')
