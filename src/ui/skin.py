"""Native-pixel interface art: etched brass over midnight enamel, linen and patinated copper."""
from pathlib import Path
from math import sin,cos,pi
import random
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"package/ui/skin"
INK="#172c32"; LIT="#e2c28b"; FLAGS="#527d78"; LINE="#9c8258"; DEEP="#0c1c22"
STATES=("normal","pressed","hover","disabled")
def plate(size,top,bottom):
    from PIL import ImageColor
    w,h=size;y,x=np.mgrid[:h,:w]
    shade=(y/max(1,h-1))[:,:,None]
    grain=(np.sin(.49*x+.97*y)+np.cos(1.23*x-.36*y)+np.sin(x*.06+y*.16))*1.32
    a,b=map(lambda c:np.array(ImageColor.getrgb(c)),(top,bottom))
    return Image.fromarray(np.uint8(np.clip(a*(1-shade)+b*shade+grain[:,:,None],0,255))).convert("RGBA")
def edge(d,w,h,edge,lit,cut=4):
    pts=[(cut,0),(w-cut-1,0),(w-1,cut),(w-1,h-cut-1),(w-cut-1,h-1),(cut,h-1),(0,h-cut-1),(0,cut),(cut,0)]
    d.line(pts,fill=edge,width=2)
    d.line([(2,cut),(cut,2),(w-cut-2,2)],fill=lit)
def crest(d,x,y,r,solar=False):
    if solar:
        for j in range(8):
            a=j*pi/4
            d.line([(x+(r-1)*sin(a),y+(r-1)*cos(a)),(x+r*1.33*sin(a),y+r*1.33*cos(a))],fill=LIT,width=max(1,int(r/10)))
        d.ellipse((x-r*.76,y-r*.76,x+r*.76,y+r*.76),outline=LIT,width=max(1,int(r/6)))
        d.polygon([(x,y-r*.48),(x+r*.48,y),(x,y+r*.48),(x-r*.48,y)],fill=LINE)
    else:
        angles=np.linspace(.47*pi,1.79*pi,25)
        pts=[(x+r*cos(a),y+r*sin(a)) for a in angles]
        pts+=[(x+.28*r+.79*r*cos(a),y-.18*r+.75*r*sin(a)) for a in reversed(angles)]
        d.polygon(pts,fill=LIT)
        d.polygon([(x+r*.50,y-r*.56),(x+r*.60,y-r*.33),(x+r*.83,y-r*.23),(x+r*.57,y-r*.13),(x+r*.48,y+r*.09),(x+r*.38,y-r*.14),(x+r*.17,y-r*.24),(x+r*.41,y-r*.34)],fill=LIT)
def widget(name,w,h):
    im=Image.new("RGBA",(w,h));d=ImageDraw.Draw(im)
    kind,_,state=name.partition(".")
    if kind in {"button","toggle","tab","check","radio","expander","scroll_up","scroll_down","scroll_left","scroll_right","slot","row","entry","panel","title","tooltip","dialog","track_h","track_v","thumb_h","thumb_v","portrait","hotkey"}:
        colors={"normal":("#3d6661","#213d40",LINE),"pressed":("#986d42","#503d30",LIT),"hover":("#60867b","#355b58",LIT),"disabled":("#455152","#303c3f","#64706a")}
        a,b,line=colors.get(state,colors["normal"])
        if kind in {"panel","tooltip","dialog","slot","hotkey","portrait","entry","row","track_h","track_v"}:
            a,b,line=("#263b40","#192a30","#766e52")
            if state in {"selected","focused","valid","hover"}:a,b,line="#426758","#2d4949",LIT
            if state=="invalid":a,b,line="#754a40","#493638","#d89678"
            if state=="disabled":a,b,line="#343f40","#283234","#5b6664"
        im=plate((w,h),a,b);d=ImageDraw.Draw(im)
        edge(d,w,h,line,"#b39c71" if state!="disabled" else "#677371",min(5,h//3))
        if kind in {"panel","dialog","tooltip","portrait"}:
            d.rectangle((5,5,w-6,h-6),outline="#475653")
            for x in (9,w-10):
                for y in (9,h-10):d.polygon([(x-3,y),(x,y-3),(x+3,y),(x,y+3)],fill=LIT)
        if kind=="title":
            for x in (11,w-12):crest(d,x,h/2,6)
        if kind in {"check","radio"} and state in {"pressed","selected"}:
            if kind=="check":d.line([(4,h//2),(w//2-1,h-5),(w-4,4)],fill="#fbe8b8",width=3)
            else:d.ellipse((5,5,w-6,h-6),fill=LIT)
        if kind in {"expander","scroll_up","scroll_down","scroll_left","scroll_right"}:
            x,y=w/2,h/2
            ang={"scroll_up":-pi/2,"scroll_down":pi/2,"scroll_left":pi,"scroll_right":0,"expander":pi/2 if state=="pressed" else 0}[kind]
            d.polygon([(x+5*cos(ang+j*2*pi/3),y+5*sin(ang+j*2*pi/3)) for j in range(3)],fill=LIT)
        if kind.startswith("thumb"):d.line((w*.4,h*.4,w*.6,h*.6),fill=LIT,width=2)
    elif kind in {"header_band", "inset"}:
        # Broad enamel tones stay quiet behind small text and between inventory cells.
        top, bottom = ("#405958", "#31484a") if kind == "header_band" else ("#14282c", "#1b3033")
        im = Image.new("RGBA", (w, h))
        ramp = Image.linear_gradient("L").resize((1, h))
        im.paste(Image.composite(Image.new("RGB", (w, h), bottom),
                                 Image.new("RGB", (w, h), top), ramp.resize((w, h))))
        d = ImageDraw.Draw(im)
        if kind == "header_band":
            d.line((0, 0, w-1, 0), fill="#516866")
            d.line((0, h-1, w-1, h-1), fill="#586761")
        else:
            d.rectangle((0, 0, w-1, h-1), outline="#425250")
            d.line([(1,h-2),(1,1),(w-2,1)], fill="#101f24")
    elif kind=="bar":
        a,b={"health":("#c0745b","#813c33"),"mana":("#68b3c4","#347085"),"experience":("#dfc083","#aa823e"),"empty":("#23383b","#18292d")}[state]
        im=plate((w,h),a,b);d=ImageDraw.Draw(im);d.rectangle((0,0,w-1,h-1),outline="#938163")
        d.line((2,2,w-3,2),fill="#ddd2a5")
    elif kind=="cursor":
        shape={"normal":[(2,1),(5,24),(10,17),(15,28),(19,25),(14,15),(23,14)],
               "click":[(3,9),(8,11),(8,4),(12,2),(14,12),(21,9),(26,13),(23,24),(13,28),(7,22)],
               "attack":[(4,27),(8,20),(6,17),(9,15),(12,17),(23,4),(28,2),(26,10),(15,21),(17,24),(14,26),(11,23),(6,29)],
               "repair":[(3,28),(4,23),(15,12),(14,7),(18,2),(23,1),(20,7),(23,10),(30,6),(28,13),(22,17),(18,16),(8,28)],
               "repairing":[(3,28),(3,24),(14,13),(12,8),(16,3),(21,1),(18,8),(21,10),(27,6),(25,13),(20,16),(16,16),(7,29)]}[state]
        d.polygon(shape,fill=LIT,outline=DEEP);d.line(shape[:2],fill="white",width=2)
        if state=="repairing":
            d.arc((16,17,30,31),-110,170,fill="#aad8c4",width=3)
            d.line((23,20,23,25,27,25),fill="#f3e5b8",width=2)
    elif kind=="emblem":crest(d,w/2,h/2,min(w,h)*.33,state=="solar")
    elif kind=="cooldown":
        d.pieslice((0,0,w-1,h-1),-90,-90+int(state)*90,fill=(11,21,29,186))
    elif kind=="ghost":d.rectangle((1,1,w-2,h-2),fill=(123,173,155,84),outline=LIT,width=2)
    elif kind=="focus":d.rectangle((0,0,w-1,h-1),outline=LIT,width=2)
    elif kind=="selection":d.rectangle((0,0,w-1,h-1),fill=(216,230,224,169))
    elif kind=="caret":d.line((0,0,0,h-1),fill="#eee6cd")
    elif kind=="separator":
        d.line((0,h//2,w-1,h//2),fill=LINE)
        x=w/2;y=h/2;d.polygon([(x-5,y),(x,y-3),(x+5,y),(x,y+3)],fill=LIT)
    return im

def entries():
    for name,size in [("button",(138,36)),("toggle",(95,32)),("tab",(91,28)),("check",(19,19)),("radio",(19,19)),("expander",(18,18)),
                      ("scroll_up",(18,18)),("scroll_down",(18,18)),("scroll_left",(18,18)),("scroll_right",(18,18))]:
        for s in STATES:yield name+"."+s,size
    for name,size,states in [("row",(156,22),("normal","hover","selected","disabled")),("entry",(169,32),("normal","focused","disabled")),
                ("slot",(42,42),("normal","hover","valid","invalid","disabled")),("hotkey",(44,44),("normal","pressed")),
                ("cursor",(32,32),("normal","click","attack","repair","repairing")),("bar",(112,12),("health","mana","experience","empty")),
                ("emblem",(58,58),("lunar","solar")),("cooldown",(40,40),("1","2","3","4"))]:
        for s in states:yield name+"."+s,size
    for k,size in [("panel",(174,130)),("title",(174,34)),("dialog",(150,110)),("tooltip",(132,70)),("portrait",(80,80)),
                   ("track_h",(92,8)),("track_v",(8,92)),("thumb_h",(18,15)),("thumb_v",(15,18)),("ghost",(42,42)),
                   ("caret",(2,18)),("selection",(60,18)),("focus",(58,24)),("separator",(152,7)),
                   ("header_band",(160,48)),("inset",(128,64))]:yield k,size

def regions():
    x=y=height=2;result={}
    for name,(w,h) in entries():
        if x+w+2>1024:x=2;y+=height+4;height=0
        result[name]=(x,y,x+w,y+h)
        x+=w+4;height=max(height,h)
    assert y+height<1024
    return result

def panorama():
    rng=random.Random(6179);w,h=1024,1024
    im=plate((w,h),"#19313d","#d4b286");d=ImageDraw.Draw(im)
    for _ in range(430):
        x=rng.randrange(w);y=rng.randrange(360)
        if rng.random()>(y/410)**1.5:
            d.point((x,y),fill=rng.choice(["#83958d","#aab4a0","#c3bea0"]))
    # Engraved orbital lines and a pale moon break above the western escarpment.
    for r in (86,92,158):
        d.arc((290-r,163-r,290+r,163+r),185,343,fill="#799493",width=1)
    d.ellipse((236,109,344,217),fill="#e0ca9b")
    for _ in range(2600):
        x=rng.randrange(237,343);y=rng.randrange(110,216)
        if (x-290)**2+(y-163)**2<2600:d.point((x,y),fill=rng.choice(["#d0ba93","#e5d0a3"]))
    def ridge(base,amp,freq,color,phase):
        pts=[]
        for x in range(-4,w+5,3):
            y=base+amp*(.54*sin(x/freq+phase)+.27*sin(x/(freq*.46)+2.21*phase)+.16*sin(x/(freq*.14)+.6*phase))
            pts.append((x,int(y)))
        d.polygon(pts+[(w,h),(0,h)],fill=color)
        return pts
    ridge(352,74,139,"#82928a",2.9);ridge(390,69,97,"#637c77",.4)
    ridge(413,43,99,"#4b6965",1.8)
    # The riverside tower has a broken crown and a low arch cut away in the shadow.
    tx,ty=331,396
    d.polygon([(tx-24,ty),(tx-21,ty-74),(tx-16,ty-77),(tx-15,ty-85),(tx-9,ty-83),(tx-8,ty-77),
               (tx-2,ty-76),(tx,ty-70),(tx+5,ty-66),(tx+8,ty-77),(tx+17,ty-78),(tx+21,ty)],fill="#4a605c")
    for y in range(ty-64,ty,7):
        for x in range(tx-17,tx+17,9):
            if rng.random()<.54:d.line((x+(y%2)*3,y,x+5,y-1),fill="#758780")
    d.rounded_rectangle((tx-3,ty-56,tx+3,ty-45),radius=3,fill="#b5b799")
    d.polygon([(0,480),(330,442),(596,449),(736,433),(1024,455),(1024,545),(0,590)],fill="#8e9f91")
    for _ in range(940):
        x=rng.randrange(w);y=rng.randrange(450,549);l=rng.randrange(2,17);d.line((x,y,x+l,y),fill=rng.choice(["#98aa99","#a7ae96","#859b90"]))
    ridge(540,62,106,"#3d5d56",.6)
    for x in range(25,224,22):
        y=int(527+12*sin(x*.019));ww=rng.randint(13,23)
        d.polygon([(x,y),(x,y-11),(x+ww//2,y-22),(x+ww,y-12),(x+ww,y)],fill="#536b5e")
        d.polygon([(x-3,y-10),(x+ww//2,y-23),(x+ww+3,y-12),(x+ww-5,y-12),(x+ww//2,y-18),(x+4,y-9)],fill="#354e48")
        d.rectangle((x+5,y-9,x+7,y-6),fill="#d9b37a")
    for x in range(-8,1050,6):
        y=578+int(56*sin(x/188+.8)+18*cos(x/44));ht=rng.randint(9,54)
        for f in (1,.78,.55):
            a=int(ht*f);d.polygon([(x,y-a),(x-ht*.19*f,y-a*.28),(x+ht*.19*f,y-a*.29)],fill="#304f48")
    ridge(640,65,140,"#26453f",.9)
    for _ in range(3800):
        x=rng.randrange(w);y=rng.randrange(642,817)
        if y<652+38*sin(x/120):continue
        d.line((x,y,x+rng.randrange(-2,4),y-rng.randrange(2,12)),fill=rng.choice(["#34564b","#435e4f","#29483f"]))
    # A near bank carries individual reed heads and arching stems.
    for x in list(range(0,88,5))+list(range(503,568,8))+list(range(916,1024,4)):
        y=737+rng.randrange(-15,24);dx=rng.randrange(-20,21);dy=rng.randrange(28,94)
        d.line([(x,y),(x+dx*.25,y-dy*.52),(x+dx,y-dy)],fill="#203b36",width=2)
        d.ellipse((x+dx-2,y-dy-10,x+dx+2,y-dy+2),fill="#5d6951")
    return im

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    atlas=Image.new("RGBA",(1024,1024))
    for n,(x,y,r,b) in regions().items():atlas.paste(widget(n,r-x,b-y),(x,y))
    atlas.save(OUT/"enamel.png")
    scene=panorama()
    with Image.open(ROOT/"archive/package/terrain/data/reach/far-colour.png") as terrain:
        inset=terrain.convert("RGB").resize((240,240),Image.Resampling.LANCZOS)
    scene.paste(inset,(2,780))
    scene.save(OUT/"bellwater.png")

if __name__=="__main__":build()
