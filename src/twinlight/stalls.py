"""Painted boards on the lane side of Bellrest’s market stalls."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/homelands"))
from masonry import LIGHT, METAL, TRIM, WOOD, Masonry, base_atlas, export, hull
from arcade import decorate
from streetwork import STALLS, awning

GROUP = "stillmere-streets"
PAINT, SHUTTER, SAMPLE = 10, 15, 16
INK, IVORY, GOLD, LEAF = "#241e2a", "#fff1bf", "#ffbf49", "#88c478"
SHOPS = {
    "bread-canopy": "#903f31",
    "fruit-twins": "#17605b",
    "bale-stall": "#6f3859",
    "tea-gables": "#2e5844",
    "blue-kiosk": "#204770",
}


def sheaf(d):
    for x, top in ((79,57),(177,57),(128,39)):
        d.line((128,130,x,top),GOLD,5)
        for i in range(3):
            u = x+(128-x)*i*.14
            v = top+i*13
            for side in (-1,1):
                d.polygon([(u,v+13),(u+side*13,v+7),(u+side*19,v-9),
                           (u+side*6,v-3)],IVORY if i<2 else GOLD)
        d.polygon([(x,top-16),(x+6,top-3),(x,top+7),(x-6,top-3)],IVORY)
    d.polygon([(115,101),(141,101),(157,139),(99,139)],GOLD)
    d.rectangle((109,103,147,115),INK)
    d.rectangle((111,105,145,112),IVORY)


def pears(d):
    d.line([(84,65),(104,43),(141,34),(167,63)],INK,8)
    d.polygon([(131,36),(99,36),(74,24),(111,23)],LEAF)
    d.polygon([(150,45),(178,22),(210,28),(185,43)],LEAF)
    for x,y,c in ((162,93,GOLD),(94,99,IVORY)):
        d.polygon([(x-13,y-36),(x+10,y-39),(x+30,y+5),(x-30,y+5)],c)
        d.ellipse((x-34,y-14,x+34,y+39),c)
        d.ellipse((x-19,y-3,x-8,y+15),"#df8536")
        d.line((x-3,y+30,x+7,y+30),INK,4)


def rolls(d):
    for x,y,c in ((87,109,GOLD),(159,109,IVORY),(123,59,"#8fcbcb")):
        d.polygon([(x-32,y),(x-18,y-31),(x+35,y-31),(x+32,y)],c,INK,3)
        d.ellipse((x-33,y-28,x+33,y+29),c,INK,4)
        d.arc((x-21,y-18,x+22,y+18),65,340,INK,6)
        d.arc((x-9,y-7,x+11,y+9),245,525,INK,5)
        d.line((x+12,y+15,x+43,y+16),c,6)


def teapot(d):
    d.ellipse((145,61,208,117),outline=GOLD,width=10)
    d.polygon([(99,87),(52,54),(34,60),(53,67),(78,111),(100,115)],IVORY)
    d.ellipse((76,57,178,134),IVORY)
    d.rectangle((89,128,164,137),GOLD)
    d.rectangle((83,90,171,103),GOLD)
    d.polygon([(127,78),(144,96),(127,115),(110,96)],"#17605b")
    d.rectangle((88,55,165,66),INK)
    d.polygon([(83,59),(109,42),(145,42),(170,59)],GOLD)
    d.ellipse((117,24,137,47),IVORY)


def quill(d):
    d.polygon([(92,104),(101,61),(146,30),(201,20),(178,57),
               (156,63),(173,65),(138,93)],IVORY)
    d.line((90,119,175,40),"#523427",6)
    d.line((85,118,169,43),GOLD,4)
    d.polygon([(63,137),(60,114),(76,97),(107,97),(124,114),(121,137)],GOLD)
    d.rectangle((71,94,112,102),IVORY)
    d.rectangle((71,116,112,130),INK)


def paint(name, colour):
    board = Image.new("RGB",(256,170),colour)
    d = ImageDraw.Draw(board)
    for inset,width in ((5,5),(14,2)):
        d.rounded_rectangle((inset,inset,255-inset,169-inset),12,outline=GOLD,width=width)
    for x in (30,225):
        d.polygon([(x,67),(x+8,85),(x,103),(x-8,85)],GOLD)
        for y in (40,130):
            d.ellipse((x-4,y-4,x+4,y+4),IVORY)
    motifs = {"bread-canopy":sheaf, "fruit-twins":pears, "bale-stall":rolls,
              "tea-gables":teapot, "blue-kiosk":quill}
    motifs[name](d)
    return board


def boards():
    panel = Image.new("RGB",(512,512),"#47332d")
    for i,(name,colour) in enumerate(SHOPS.items()):
        panel.paste(paint(name,colour),(i%2*256,i//2*170))
    # One shutter and three fabric lengths share the last cell.
    d = ImageDraw.Draw(panel)
    for y in range(346,494,24):
        d.rectangle((260,y,378,y+19),"#34596b")
        d.rectangle((260,y,378,y+5),"#709394")
    for y in (368,465):
        d.rectangle((260,y,378,y+8),"#bd823b")
        for u in (272,360):
            d.ellipse((u,y+1,u+6,y+7),IVORY)
    for i, colour in enumerate(("#972e48","#167878","#482452")):
        x = 384+42*i
        d.rectangle((x,340,x+41,509),colour)
        for offset in (5,36):
            d.line((x+offset,344,x+offset,507),GOLD,3)
        for y in (369,435):
            d.polygon([(x+20,y-19),(x+29,y),(x+20,y+19),(x+11,y)],IVORY)
        for y in (393,400,476,486):
            d.line((x+3,y,x+38,y),GOLD,4)
        d.rectangle((x+2,496,x+39,508),IVORY)
    y,x = np.mgrid[:512,:512]
    rng = np.random.default_rng(413)
    grain = 1+.04*np.sin(.83*x+2*np.cos(.07*y))+.03*np.sin(.33*x+y*.02)
    grain -= .19*(x%64<2)+.11*(x%64==2)
    grain += rng.normal(0,.03,x.shape)
    return Image.fromarray(np.uint8(np.clip(np.asarray(panel)*grain[...,None],0,255)))


class Market(Masonry):
    @staticmethod
    def map_uv(slot,u,v):
        if slot < PAINT:
            s,t = Masonry.map_uv(slot,u,v)
            return .5*s,t
        if slot >= SAMPLE:
            return (899+42*(slot-SAMPLE)+36*u)/1024, (343+164*v)/512
        if slot == SHUTTER:
            return (771+122*u)/1024, (343+164*v)/512
        n = slot-PAINT
        return (512+256*(n%2)+3+250*u)/1024, (170*(n//2)+3+164*v)/512


def rear(m, name):
    # The original rear wall ends at -1.71. Keep the sill inside the
    # existing 4 m collision depth, even at the ends of the counter.
    eave = STALLS[name][2]
    y = .5*(eave+.36)
    m.box(0,-.12,-1.76,5.32,.49,.18,TRIM)
    m.box(0,eave-.27,-1.78,5.38,.24,.20,WOOD)
    for x in (-1.25,1.25):
        m.box(x,.36,-1.78,.15,eave-.60,.20,WOOD)
    m.box(0,y-.81,-1.78,2.42,1.62,.19,WOOD)
    m.box(0,y-.88,-1.83,2.6,.12,.30,TRIM)

    def facing(x,w,h,z,slot):
        a,b = x-w/2,x+w/2
        m.simple_face([(b,y-h/2,z),(a,y-h/2,z),(a,y+h/2,z),(b,y+h/2,z)],slot)

    facing(0,2.22,1.46,-1.90,PAINT+list(SHOPS).index(name))
    # Alternate the shuttered side between single and twin canopies.
    twin = STALLS[name][1]==2
    for side in (-1,1):
        x = side*1.93
        m.box(x,y-.69,-1.77,1.02,1.38,.17,WOOD)
        m.box(x,y-.77,-1.81,1.15,.12,.30,TRIM)
        shutter = side<0 if twin else side>0
        facing(x,.86,1.20,-1.88,SHUTTER if shutter else LIGHT)
        m.box(x,y-.63,-1.88,.067,1.26,.065,WOOD)
        if not shutter:
            m.box(x,y+.21,-1.88,.87,.064,.065,WOOD)
    for x in (-1.25,1.25):
        for v in (y-.72,y+.66):
            m.box(x,v,-1.89,.085,.085,.04,METAL)


def samples(m):
    # Both faces of the narrow boards above the cloth counter are visible
    # from the loop. Hang the longest sample in the middle of each board.
    _,count,eave,rise = STALLS["bale-stall"]
    width = 6.37/count
    for i in range(count):
        x = width*(i+.5)-3.185
        top = eave+rise+(.33 if i==1 else 0)+.54
        m.box(x,top-.66,0,width*.70,.65,.19,WOOD)
        for sign in (-1,1):
            for j in range(3):
                u = x+(j-1)*.63
                low = top-(.78 if j==1 else .64)
                z = sign*.11
                pts = [(u-.28,low,z),(u+.28,low,z),(u+.28,top,z),(u-.28,top,z)]
                m.simple_face(pts if sign>0 else pts[::-1], SAMPLE+(j+i)%3,
                              None if sign>0 else [(0,0),(1,0),(1,1),(0,1)])
            m.box(x,top-.07,sign*.115,width*.68,.07,.055,METAL)


def stall(m, name):
    canopy = awning(m,"stillmere",STALLS[name])
    next(canopy)
    yield
    next(canopy)
    rear(m,name)
    if name=="bale-stall":
        samples(m)
    yield


def build():
    atlas = Image.new("RGB",(1024,512))
    stone = base_atlas("stillmere")
    decorate(stone)
    atlas.paste(stone)
    atlas.paste(boards(),(512,0))
    folder = ROOT / "package/obj/blocking" / GROUP
    folder.mkdir(parents=True, exist_ok=True)
    atlas.save(folder/"market.png")
    for name in SHOPS:
        export(GROUP,name,lambda m:stall(m,name),lambda m:hull(m,"awning","stillmere"),
               f"obj/blocking/{GROUP}/market.ktx2",Market(),always_lods=True)


if __name__ == "__main__":
    build()
