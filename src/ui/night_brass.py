"""Night Brass, the Bellrest interface. Atlas coordinates are in logical pixels."""
from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageColor, ImageDraw

from skin import OUT, ROOT, STATES, crest, entries as controls

INK = "#091527"
GILT = "#ffdf8b"
EDGE = "#be9357"
TEAL = "#47b7b3"
DEEP = ("#243749", "#112237", "#10192c")
SEA = ("#224c60", "#163446", "#142739")
AMBER = ("#ffde86", "#f4bc59", "#dd9138")
BRASS = ("#8a5430", GILT, "#9a5628", "#f8cd77", "#784727")


def entries():
    yield from controls()
    for state in STATES:
        yield "primary." + state, (138, 36)
    yield "folio", (192, 160)
    yield "dial", (208, 208)
    yield "seal", (72, 72)
    yield "veil", (8, 8)


def regions():
    x = y = 2
    height = 0
    result = {}
    for name, (w, h) in sorted(entries(), key=lambda p: -p[1][1]):
        if x + w + 2 > 1024:
            x, y, height = 2, y + height + 4, 0
        result[name] = (x, y, x+w, y+h)
        x += w+4
        height = max(height, h)
    assert y + height + 2 <= 1024
    return result


def enamel(w, h, colours, horizontal=False):
    y, x = np.mgrid[:h, :w]
    t = x/(w-1) if horizontal else y/(h-1)
    knots = np.linspace(0, 1, len(colours))
    rgb = np.array([ImageColor.getrgb(c) for c in colours])
    grain = 1.2*np.sin(.49*x + 2.6*y) + .85*np.cos(.27*x - .52*y)
    channels = [np.interp(t, knots, channel) + grain for channel in rgb.T]
    return Image.fromarray(np.clip(np.stack(channels, -1), 0, 255).astype('uint8')).convert('RGBA')


def jewel(d, x, y, r, fill, edge=None):
    d.polygon([(x, y-r), (x+r, y), (x, y+r), (x-r, y)], fill, edge)


def bevel(im, cut, edge, thickness=1, inset=0):
    w, h = im.size
    def corners(a):
        b, r = h-1-a, w-1-a
        k = max(0, cut-a//2)
        return [(a+k,a), (r-k,a), (r,a+k), (r,b-k), (r-k,b), (a+k,b), (a,b-k), (a,a+k)]

    mask = Image.new("L", im.size)
    pen = ImageDraw.Draw(mask)
    pen.polygon(corners(inset), 255)
    if not inset:
        im.putalpha(mask)
    pen.polygon(corners(inset+thickness), 0)
    im.paste(enamel(w,h,BRASS,True) if edge == BRASS else edge, (0,0,w,h), mask)


def frame(w, h, large):
    im = enamel(w, h, DEEP)
    cut = 12 if large else 7
    bevel(im, cut, INK, 2)
    bevel(im, cut, BRASS, 2, 1)
    bevel(im, cut, "#886849", 1, 5)
    d = ImageDraw.Draw(im)
    for x, i in ((0,1), (w-1,-1)):
        for y, j in ((0,1), (h-1,-1)):
            def local(*pts):
                return [(x+i*u,y+j*v) for u,v in pts]
            if large:
                d.polygon(local((2,31),(2,12),(12,2),(32,2),(14,6)), "#dfae63")
                d.polygon(local((5,43),(8,21),(13,13),(22,8),(43,5),
                                (28,12),(19,14),(14,20),(11,28)), "#b78945")
                d.line(local((6,35),(10,21),(21,10),(35,6)), GILT)
                u,v = local((14,14))[0]
                jewel(d,u,v,7,INK,GILT)
                jewel(d,u,v,5,TEAL)
                jewel(d,u,v-2,2,"#acf8dd")
            else:
                d.polygon(local((2,12),(2,7),(7,2),(12,2),(7,5)), GILT)
                jewel(d,*local((9,9))[0],2,TEAL)
    return im


def medallion(size, bell):
    scale = 3
    r = size * scale // 2
    im = Image.new("RGBA", (2*r,2*r))
    d = ImageDraw.Draw(im)
    def circle(radius, edge, fill=None, width=1):
        k = round(radius*r)
        d.ellipse((r-k,r-k,r+k,r+k), fill, edge, width*scale)
    if bell:
        circle(.93, "#956b3b", "#122431", 2)
        circle(.80, GILT, "#215166")
        d.ellipse((r-10,r+35,r+10,r+55), GILT)
        side = [(0,-57),(6,-45),(19,-40),(28,-29),(32,4),(40,20),(51,30),(51,36)]
        d.polygon([(r+x,r+y) for x,y in side] + [(r-x,r+y) for x,y in reversed(side)], GILT)
        d.line((r-43,r+24,r+43,r+24), "#9a5628", scale)
    else:
        for k in (.93,.87,.64):
            circle(k, "#364349")
    for i in range(16):
        a = i*pi/8
        length = .76 if bell else .9
        jewel(d, round(r+length*r*sin(a)), round(r+length*r*cos(a)),
              (4 if i%4==0 else 2)*scale, GILT if bell else EDGE)
    return im.resize((size,size), Image.Resampling.LANCZOS)


def widget(name,w,h):
    kind, _, state = name.partition(".")
    if kind in {"panel","dialog","folio","tooltip","portrait"}:
        return frame(w,h,kind=="folio")
    if kind in {"seal","dial"}:
        return medallion(w,kind=="seal")
    if kind=="veil":
        return Image.new("RGBA",(w,h),(7,15,26,133))
    if kind=="bar":
        colours = {"health":("#fa9380","#d74941","#983336"),
                   "mana":("#8edfee","#32a2c3","#1e6285"),
                   "experience":AMBER, "empty":("#091121","#21384b")}
        im = enamel(w,h,colours[state])
        bevel(im,3,"#966c41" if state=="empty" else "#352110")
        return im
    if kind in {"inset","header_band","track_h","track_v"}:
        if kind=="header_band":
            im = enamel(w,h,("#253d52","#1a3045"))
            ImageDraw.Draw(im).line((0,h-1,w-1,h-1), "#866945")
        else:
            im = enamel(w,h,("#0a1424","#112236"))
            ImageDraw.Draw(im).rectangle((0,0,w-1,h-1), outline="#40586a")
        return im

    im = Image.new("RGBA",(w,h))
    d = ImageDraw.Draw(im)
    x, y = w//2, h//2
    if kind=="cursor":
        if state=="normal":
            d.polygon([(1,1),(8,29),(12,21),(21,30),(26,25),(17,16),(28,14)], GILT, "#130f1d", 2)
            d.polygon([(5,6),(10,20),(12,14),(19,13)], "#146579")
        elif state=="attack":
            for radius,colour in [(12,INK),(10,GILT),(6,TEAL)]:
                d.ellipse((x-radius,y-radius,x+radius,y+radius),outline=colour,width=2)
            for t in range(4):
                i,j = round(cos(t*pi/2)), round(sin(t*pi/2))
                d.line((x+5*i,y+5*j,x+15*i,y+15*j),GILT,2)
        else:
            pts = ([(3,10),(9,14),(9,2),(14,2),(15,10),(26,12),(24,25),(12,29),(5,20)]
                   if state=="click" else [(1,27),(14,12),(14,6),(19,1),(24,1),(19,8),(23,12),
                                          (30,6),(30,13),(24,18),(18,18),(6,31)])
            d.polygon(pts,GILT,INK,2)
            jewel(d,15,17,4,"#146579")
            if state=="repairing":
                d.arc((16,17,30,31),-110,180,TEAL,3)
                d.line((23,20,23,25,27,25),GILT,2)
    elif kind=="emblem":
        crest(d,x,y,17,state=="solar")
        d.arc((3,3,w-3,h-3),-70,235,EDGE,2)
        jewel(d,x+20,y-17,4,TEAL,GILT)
    elif kind=="cooldown":
        d.pieslice((0,0,w-1,h-1),-90,-90+int(state)*90,fill=(7,15,26,186))
    elif kind in {"focus","ghost"}:
        d.rectangle((0,0,w-1,h-1),fill=(71,183,179,84) if kind=="ghost" else None,
                    outline=GILT,width=2)
    elif kind=="selection":
        d.rectangle((0,0,w-1,h-1),fill=(110,199,208,150))
    elif kind=="caret":
        d.line((0,0,0,h-1),GILT)
    elif kind=="separator":
        d.line((0,y,w-1,y),EDGE)
        for dx in (-8,0,8):
            jewel(d,x+dx,y,2 if dx else 3,GILT)
    else:
        colours,edge = {
            "":(SEA,EDGE), "normal":(SEA,EDGE), "hover":(("#3a7486","#184356"),GILT),
            "focused":(SEA,TEAL), "pressed":(("#112237","#2b6670"),GILT),
            "selected":(("#205163","#28606b"),GILT), "disabled":(("#354557","#283447"),"#576676"),
            "valid":(("#226963","#134042"),"#9bf3cf"), "invalid":(("#854149","#432433"),"#ffad92")
        }[state]
        if kind=="primary":
            colours = {"normal":AMBER, "pressed":AMBER[::-1], "hover":("#fff1b5","#ffc966"),
                       "disabled":("#c9b798","#968876")}[state]
            edge = "#fff1b5"
        if kind in {"entry","row"} and state=="normal":
            colours,edge = (INK,"#101e30"),"#765935"
        im = enamel(w,h,colours)
        bevel(im,min(6,h//4),edge,2 if state in ("selected","pressed","focused","valid") else 1)
        d = ImageDraw.Draw(im)
        if kind in {"slot","hotkey"}:
            bevel(im,5,INK,2,2)
            jewel(d,x,y,3,"#2f495b")
            if state=="invalid":
                d.line((6,h-7,w-7,6),edge,2)
        elif kind in {"button","primary","toggle","tab","title"}:
            d.line((8,2,w-9,2),"#fff0bf" if kind=="primary" else "#436477")
            if kind=="primary":
                for u in (10,w-11):
                    jewel(d,u,y,3,"#593616")
        elif kind=="radio" and state=="pressed":
            d.ellipse((5,5,w-6,h-6),fill=GILT)
        elif kind=="check" and state=="pressed":
            d.line([(4,y),(x-1,h-5),(w-4,4)],GILT,3)
        elif kind.startswith("thumb"):
            jewel(d,x,y,4,TEAL,GILT)
        elif kind.startswith("scroll") or kind=="expander":
            a = {"scroll_up":-pi/2,"scroll_down":pi/2,"scroll_left":pi,"scroll_right":0,
                 "expander":pi/2 if state=="pressed" else 0}[kind]
            d.polygon([(x+5*cos(a+i*2*pi/3),y+5*sin(a+i*2*pi/3)) for i in range(3)],GILT)
    return im


if __name__=="__main__":
    atlas = Image.new("RGBA",(1024,1024))
    for key,(x,y,r,b) in regions().items():
        atlas.paste(widget(key,r-x,b-y),(x,y))
    OUT.mkdir(exist_ok=True,parents=True)
    atlas.save(OUT/"night-brass.png")
