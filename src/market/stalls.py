"""The nursery quay, its painted trade signs, fortune deck and soundscape."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'charter'))
from craft import *
from shapes import WOOD,STONE,PLASTER,CLOTH,ROOF
from audio import put,write
GROUP='market'
def canopy(m):
    m.box(0,.79,0,3.15,.19,1.41,WOOD)
    for x in (-1.42,1.42):
        for z in (-.64,.64):m.box(x,-.1,z,.15,2.74,.16,WOOD)
    for side in (-1,1):
        m.face([(-1.83,2.92,0),(1.83,2.92,0),(1.83,2.53,side*1.14),(-1.83,2.53,side*1.14)][::side],CLOTH)
    yield
    m.box(0,1.86,.66,.84,.84,.09,8)
    for i in range(5):
        x=-1.19+i*.56
        m.loft([(.96,x,0,.16,.17),(1.11,x,0,.23,.24),(1.19,x,0,.18,.17)],8,STONE)
    m.box(0,.28,-.5,2.76,.24,.14,WOOD);yield
def nursery(m):
    for x in (-1.26,1.26):m.box(x,-.16,0,.23,.87,2.12,WOOD)
    for z in (-1.0,1.0):m.box(0,-.14,z,2.57,.81,.20,WOOD)
    m.box(0,.23,0,2.35,.1,1.86,ROOF);yield
    for x,z in [(-.7,-.47),(.28,-.61),(.3,.4)]:
        m.loft([(.35,x,z,.16,.17),(.43,x,z,.23,.22),(.65,x,z,.16,.15),(.71,x,z,.04,.04)],8,PLASTER)
    for i in range(8):
        x=-1.05+i*.29;spar(m,(x,.65,-1.02),(x+.06,.95+i%3*.14,-1.01),.031,WOOD,5)
    yield
def board(m):
    for x in (-.89,.89):m.box(x,-.12,0,.19,2.61,.19,WOOD)
    m.box(0,1.05,0,1.99,1.28,.19,WOOD);m.box(0,2.29,0,2.15,.21,.43,ROOF);yield
    for i in range(6):
        x=-.65+i%3*.62;y=1.19+(i//3)*.49
        m.box(x,y,.11,.47,.39,.054,PLASTER);m.box(x+.06,y+.19,.15,.24,.035,.026,WOOD)
    yield
def reading(m):
    m.loft([(.03,0,0,.63,.58),(.16,0,0,.58,.55),(.24,0,0,.23,.21),(.88,0,0,.26,.23),(.91,0,0,.83,.73),(1.02,0,0,.87,.77)],8,WOOD)
    yield
    for i in range(3):m.box(-.34+i*.26,1.026,0,.20,.027,.33,CLOTH)
    m.box(0,1.02,-.53,.11,1.65,.11,WOOD);m.box(0,1.70,-.53,.91,.91,.13,8)
    for x in (-.52,.50):m.loft([(1.023,x,0,.086,.086),(1.22,x,0,.075,.075),(1.30,x,0,.02,.02)],8,PLASTER)
    yield
SIGNS=[('nursery-reed','reed',(45,83,75)),('market-lantern','lamp',(94,56,66))]
def card(name,symbol,base):
    # Lithographic landscape behind each figure: changing sky, banks and their reflection.
    im=emblem(symbol,base,(219,188,121));d=ImageDraw.Draw(im)
    rng=np.random.default_rng(104)
    for y in range(33,222):
        f=(y-33)/189;c=tuple(int(v) for v in np.array(base)*(.64+.55*f))
        d.line((29,y,226,y),fill=c)
    for i in range(31):
        x,y=rng.integers(34,222),rng.integers(38,112);d.point((x,y),fill=(227,208,154))
    for j in range(4):
        pts=[(x,144+j*12+8*math.sin(x*.021+j)+3*math.cos(x*.092-j)) for x in range(29,228,2)]
        d.polygon(pts+[(226,219),(29,219)],fill=tuple(int(c*(1.28-.16*j)) for c in base))
    for i in range(60):
        x=int(rng.integers(34,211));y=int(rng.integers(164,212));d.line((x,y,x+i%11+2,y),fill=tuple(int(c*1.28) for c in base))
    ink=(243,208,137);cut=emblem(symbol,(0,0,0),ink).crop((43,40,214,208)).resize((128,126))
    mask=cut.convert('L').point(lambda x:255 if x>20 else 0)
    im.paste(cut,(64,53),mask)
    for x in (24,231):
        for y in (24,231):d.polygon([(x,y-6),(x+4,y),(x,y+6),(x-4,y)],fill=ink)
    return im
def wick_egg():
    # Paint the existing 32-pixel nursery slot at double size for a clean outline.
    size = 64
    image = Image.new("RGB", (size, size), (43, 64, 59))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((2, 2, 61, 61), 7, outline=(122, 123, 88), width=2)
    pen.ellipse((12, 44, 54, 55), fill=(28, 40, 37))
    for y in range(10, 51):
        height = (y - 30) / 20
        radius = 15 * max(0, 1-height*height)**0.5 * (1 + 0.23*height)
        for x in range(int(31-radius), int(32+radius)):
            side = (x-31) / max(radius, 1)
            light = max(0, 1 - (side+0.30)**2 - (height+0.32)**2*0.49)
            image.putpixel((x, y), tuple(int(dark+light*span) for dark,span in ((86,129),(99,102),(74,78))))
    for x,y,r in ((30,18,1),(37,25,2),(26,32,1),(39,36,1),(34,41,2),(24,38,2)):
        pen.ellipse((x-r,y-r,x+r,y+r),fill=(108,105,78))
    for a,b in (((10,47),(31,54)),((20,51),(49,45)),((14,49),(33,51)),((34,52),(53,46))):
        pen.line((a,b),fill=(185,152,94),width=2)
    return image.resize((32, 32), Image.Resampling.LANCZOS)


def tidecrest_harness():
    image = emblem(None, (35, 65, 72), (178, 170, 126), 128)
    pen = ImageDraw.Draw(image)
    # Stitched leather collar with a wave-cut bronze clasp and two pale crests.
    pen.polygon([(24, 32), (44, 39), (60, 77), (47, 91), (34, 66)], fill=(142, 99, 61))
    pen.polygon([(104, 32), (86, 40), (68, 77), (81, 92), (94, 66)], fill=(178, 127, 75))
    for x, sign in ((31, 1), (98, -1)):
        for y in range(41, 66, 7):
            offset = (y-41)//2
            pen.line((x+sign*offset, y, x+sign*(offset+2), y+3), fill=(237, 211, 153), width=2)
    pen.polygon([(43, 76), (58, 62), (65, 66), (77, 61), (86, 80),
                 (77, 99), (62, 105), (47, 94)], fill=(207, 167, 95), outline=(69, 55, 46), width=3)
    pen.polygon([(51, 79), (58, 71), (62, 77), (73, 69), (79, 78),
                 (71, 92), (61, 96), (53, 89)], fill=(56, 115, 123))
    pen.line([(54, 87), (62, 83), (69, 85), (75, 80)], fill=(198, 222, 199), width=3)
    return image.resize((32, 32), Image.Resampling.LANCZOS)


def build():
    dest=folder('obj/blocking/market');ui=folder('ui/market');icons=folder('ui/icons/market')
    for name,symbol,base in SIGNS:
        atlas=Image.open(PACKAGE/'obj/blocking/village/building-materials.png').convert('RGB').resize((512,512),Image.Resampling.LANCZOS)
        atlas.paste(emblem(symbol,base,(228,194,121),128),(384,384));atlas.save(dest/(name+'.png'))
    for i,(name,fn,dims) in enumerate([('boatside-stall',canopy,(3.3,2.74,1.62)),('hatching-pen',nursery,(2.7,.72,2.12)),('sale-board',board,(2.16,2.5,.34)),('pilots-table',reading,(1.63,1.95,1.48))]):
        w,h,d=dims;tex='obj/blocking/market/'+SIGNS[int(i==3)][0]+'.ktx2'
        export('market',name,fn,lambda m:m.box(0,-.1,0,w,h,d,WOOD),tex,BuildingSurface(),always_lods=True)
    for name,sym,base in [('reed','reed',(56,93,78)),('lantern','lamp',(123,69,52)),('floodgate','gate',(57,74,104))]:
        card(name,sym,base).save(ui/(name+'.png'))
    for i,(name,sym) in enumerate([('wick-egg','seal'),('wick-otter','reed'),('feed-pouch','parcel'),('reed-pannier','bridge'),('quay-pennant','rank'),('sillback','gate'),('release','key'),('lantern-blessing','lamp'),('name-tag','quill'),('tide-stone','wheel')]):
        icon = wick_egg() if name == 'wick-egg' else emblem(sym,[(48,73,69),(76,58,68),(104,70,48)][i%3],(237,203,139),32)
        icon.save(icons/(name+'.png'))
    tidecrest_harness().save(icons/'tidecrest-harness.png')
    for n,notes,dur,grain,dec in [('wick-chirp',[(0,947,.8),(.14,1273,1)],.49,.15,14),('sillback-call',[(0,84,1),(.22,125,.7)],.96,.88,6),('reed-hatch',[(0,352,.82),(.09,829,.35),(.19,520,.77)],.71,1.08,12),('counter-trade',[(0,746,1),(.13,1121,.64)],.89,.10,8),('turn-a-card',[(0,622,.56),(.13,199,.9)],.44,1.32,16),('pannier-rustle',[(0,313,.52),(.13,280,.63),(.24,262,.51)],.67,1.7,14)]:
        cue(GROUP,n,notes,dur,grain,dec)
    n=20*RATE;t=np.arange(n)/RATE;bus=np.zeros((n,2))
    for ch in range(2):bus[:,ch]=band_noise(n,90,1140,248+ch)*(.08+.024*np.cos(TAU*t/10+.58*ch))
    for i,at in enumerate((.61,1.05,3.7,6.9,7.25,9.43,12.46,15.03,16.74,18.05)):
        t=np.arange(RATE)/RATE;hz=(218,107,370,169,942)[i%5]
        put(bus,np.sin(TAU*hz*t+.7*np.sin(TAU*hz*1.45*t))*np.exp(-t*(6+i%4))*np.minimum(1,t*630),at,.68*np.cos(i*1.4),.16)
    write('sound/ambience/market','quayside-barter',bus,.40)
if __name__=='__main__':build()
