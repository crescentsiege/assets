"""Chalkbank counting house, dry-store shelter and the kiln's weathered masonry."""
from math import sin, cos, pi
import numpy as np
from PIL import Image, ImageDraw

from basin import P
from works import Shipyard, spar, OAK, IRON, PAINT, ROPE, SLATE, BRONZE
from shapes import STONE, WOOD, PLASTER, ROOF, WINDOW, CLOTH, export
from village import VillageSurface, BUILDING_ATLAS, roof

TEXTURE = "obj/blocking/weighhouse/down-plaster.ktx2"
TIMBER = "obj/blocking/chalkbank/cut-yard.ktx2"
SEED = 5914


def limewash():
    atlas = Image.open((P/BUILDING_ATLAS).with_suffix(".png")).convert("RGB")
    n = atlas.width//4
    rng = np.random.default_rng(SEED)
    v,u = np.mgrid[:n,:n]/n

    def grain(w,h):
        noise = rng.integers(0,256,(h,w),dtype=np.uint8)
        return np.asarray(Image.fromarray(noise).resize((n,n),Image.Resampling.BICUBIC))/128-1

    def patch(i):
        a,b = i%4*n,i//4*n
        return np.asarray(atlas.crop((a,b,a+n,b+n)),dtype=float)

    def paint(i,rgb):
        im = Image.fromarray(np.uint8(np.clip(rgb,0,255)))
        atlas.paste(im,(i%4*n,i//4*n))

    for i in (0,1,2,4,5,6):
        # Washed plaster with exposed brown daub, long mineral drips
        # below the sill and moss between the courses at the foot.
        white = patch(i)*[.89,.99,1.08]
        weather = grain(14,5)+.43*grain(47,25)+.26*grain(117,96)
        lime = np.clip((v+.19*weather-.62)*3,0,1)
        chip = np.clip(5*(weather+.51*v-1.11),0,1)
        runs = np.clip(.94*grain(76,4)+.63*grain(152,6),0,1)
        mould = lime*(.7+.27*grain(29,9))
        rgb = white*(1-.29*lime-.15*runs)[...,None]
        rgb += mould[...,None]*[-49,-24,-54]
        rgb += chip[...,None]*(np.array([112,91,69])-rgb)
        paint(i,rgb)
    for i in (12,13,14):
        wood = patch(i)
        worn = np.clip((.61*grain(29,5)+.26*grain(51,27)+.25*grain(127,213)-.19)*4,0,1)
        colour = wood.mean(axis=2,keepdims=True)*[.54,1.01,1.04]
        paint(i,colour+worn[...,None]*(wood-colour))
    shingles = patch(3)
    paint(3,shingles*[.75,.96,1.21]+np.clip(grain(18,21)+v-.81,0,1)[...,None]*[21,39,5])
    atlas.save((P/TEXTURE).with_suffix(".png"))


def office(m):
    # A stepped foundation and projecting weigh loft. The front elevation
    # looks west to the landing, the gable down the cart road.
    m.box(0,-.78,0,5.52,1.02,4.53,STONE)
    m.box(0,.24,0,5.37,.31,4.38,STONE)
    m.box(0,.55,0,5.21,.22,4.23,STONE)
    m.box(0,.77,0,5.07,2.18,4.04,PLASTER)
    m.box(0,2.95,0,5.67,1.28,4.51,PLASTER)
    roof(m,3.09,2.53,4.18,5.76,gable_depth=2.24)
    m.box(1.83,4.28,.71,.72,1.77,.69,STONE)
    m.box(1.83,6.02,.71,.87,.21,.83,STONE)
    yield
    for side in (-1,1):
        m.box(side*2.59,.65,0,.18,2.26,4.05,WOOD)
        for z in (-1.46,-.5,.5,1.46):
            x = side*2.693
            m.box(x,1.13,z,.07,1.17,.81,WINDOW)
            m.box(x,2.33,z,.13,.09,.98,WOOD)
            m.box(x,1.04,z,.23,.09,.96,STONE)
            m.box(x,1.64,z,.09,.065,.88,WOOD)
            m.box(x,1.08,z,.094,1.25,.063,WOOD)
        for y in (2.74,3.96):
            m.box(side*2.86,y,0,.17,.19,4.64,WOOD)
            m.box(0,y,2.29*side,5.75,.19,.17,WOOD)
        for z in (-2.18,-1.36,0,1.36,2.18):
            m.box(side*2.69,2.58,z,.61,.31,.16,WOOD)
            m.box(side*2.84,2.89,z,.16,1.31,.16,WOOD)
        for x in (-2.33,-.84,.84,2.33):
            m.box(x,.46,2.04*side,.19,2.32,.14,WOOD)
        m.box(0,.52,side*2.046,1.47,2.12,.13,WOOD)
        for i in range(3):
            m.box(0,-.19,side*(2.91-.32*i),1.94,.43+.16*i,.42,STONE)
        for x in (-1.91,0,1.91):
            m.box(x,3.05,side*2.28,1.23,.77,.11,WINDOW)
            for j in range(3):
                m.box(x+.39*(j-1),3.02,side*2.36,.057,.87,.09,WOOD)
        m.box(0,2.91,side*2.35,5.53,.11,.28,STONE)
        m.box(0,4.23,side*2.32,.89,.88,.17,WOOD)
        for j in range(5):
            m.box(0,4.26+j*.171,2.43*side,1,.071,.13,WOOD)
    yield
    # The goods lift, a brass balance sign and brass-rimmed pendant
    # lanterns make the office legible above the trader's canopy.
    m.box(0,5.08,2.91,.19,.19,2.27,WOOD)
    m.box(0,3.92,3.81,.038,1.16,.038,WOOD)
    m.box(0,3.51,3.81,1.11,.77,.12,CLOTH)
    for side in (-1,1):
        m.box(-2.97,2.37,1.59*side,.78,.11,.13,WOOD)
        m.box(-3.22,1.78,1.59*side,.32,.51,.32,WINDOW)
        for y in (1.71,2.26):
            m.box(-3.22,y,1.59*side,.42,.091,.42,WOOD)
        for z in (-1.68,-.79,.62,1.46):
            m.box(2.87*side,3.18,z,.065,.44,.39,CLOTH)
    yield


def shelter(m):
    # One side of the drying rack is open. Rain is shed away from the
    # stock by a broken run of overlapping boards.
    m.box(0,-1.18,0,3.43,1.44,1.92,SLATE)
    m.box(0,.26,0,3.31,.23,1.81,SLATE)
    for x in (-1.46,1.46):
        for z in (-.69,.69):
            m.box(x,.41,z,.18,2.25-.36*z,.18,OAK)
            m.box(x,.38,z,.27,.51,.27,IRON)
        spar(m,(x,2.94,-.94),(x,2.31,1.03),.126,OAK)
    for j in range(8):
        m.box(0,.5+j*.27,.69,3,.23,.087,OAK)
    for i in range(13):
        x = (i-6)*.29
        side = .12*sin(i*7)
        a = [(x-.16,3.09,-1.14+side),(x+.16,3.09,-1.14+side),
             (x+.16,2.32,1.13),(x-.16,2.32,1.13)]
        for face in (a,a[::-1]):
            m.simple_face(face,PAINT if i%4 else OAK)
    yield
    for i in range(3):
        x = (i-1)*.89
        m.loft([(.47,x,0,.32,.29),(.89,x,0,.4,.36),(1.43,x,0,.34,.3)],8,OAK)
        for y in (.67,1.23):
            m.loft([(y,x,0,.40,.358),(y+.092,x,0,.398,.36)],8,IRON)
        m.box(x,1.43,0,.44,.04,.32,ROPE)
    for x in (-1.46,1.46):
        spar(m,(x,1.72,-.69),(.49*x,2.78,-.69),.074,OAK,5)
    yield


def slaker(m):
    m.box(0,-.35,0,2.2,.59,1.63,SLATE)
    for i in range(3):
        x = (i-1)*.65
        m.box(x,.24,0,.61,.82,1.24,OAK)
        for z in (-.61,.61):
            m.box(x,.52,z,.61,.074,.076,IRON)
            m.box(x,.96,z,.61,.096,.09,PAINT)
        m.box(x,1.06,0,.45,.13,1.26,SLATE)
    yield
    for k in (-1,1):
        m.box(k*.97,.18,0,.15,1.68,.13,OAK)
        m.box(k*.97,1.84,0,.21,.12,.21,BRONZE)
    m.box(0,1.72,0,2.06,.11,.14,OAK)
    for i in range(6):
        x = (i-2.5)*.31
        spar(m,(x,1.75,0),(x+.06,1.05,.31),.031,ROPE,5)
    yield


def stump(m):
    # Weigh tickets are clipped to the outlying mile posts.
    m.box(0,-.37,0,.87,.51,.77,SLATE)
    m.box(0,.14,0,.74,.41,.68,SLATE)
    for side in (-1,1):
        m.box(side*.27,.55,0,.16,1.71,.16,OAK)
        m.box(side*.27,.58,0,.21,.49,.21,IRON)
        m.box(0,1.4,side*.08,1.49,.83,.12,PAINT)
    yield
    m.box(0,2.21,0,1.69,.14,.56,OAK)
    m.box(0,2.35,0,1.41,.09,.34,BRONZE)
    for j in (-1,1):
        for k in range(5):
            m.box(.23*k-.46,1.49+.06*(k%3),.16*j,.17,.57-.07*(k%2),.057,ROPE)
            m.box(.23*k-.46,1.98,.19*j,.06,.06,.04,BRONZE)
    yield


STOCK = {"dry-store":(shelter,3.4,2.8,1.86),"slaking-box":(slaker,2.18,1.68,1.51),
         "ticket-board":(stump,.89,2.29,.74)}


def sites():
    yield from [
        ("dry-store",43.1,36.3,86,.92),("slaking-box",51.8,34.9,160,.91),
        ("ticket-board",54.6,36.1,131,.94),("slaking-box",60.9,46.7,69,1),
        ("ticket-board",57.3,51.4,157,.91),("dry-store",62.1,50.7,69,1),
        ("ticket-board",81.6,102.3,184,.89),("dry-store",79.8,110.7,-34,.87),
        ("slaking-box",103.5,126.4,76,1.14),("ticket-board",104.9,132.1,161,.93),
        ("slaking-box",159.7,106.9,194,.93),("ticket-board",169.8,111.4,184,1),
        ("dry-store",166.1,101.8,169,1.21),("dry-store",175.1,188.3,37,1.06),
        ("ticket-board",180.2,184.3,14,.94),("slaking-box",171.9,188.3,-54,.91),
    ]


def build():
    limewash()
    export("weighhouse","counting-house",office,
           lambda m:m.box(0,-.28,0,5.11,3.7,4.13,STONE),TEXTURE,VillageSurface(1))
    for name,(draw,w,h,d) in STOCK.items():
        export("weighhouse",name,draw,lambda m:m.box(0,-.23,0,w,h+.23,d,STONE),
               TIMBER,Shipyard(),always_lods=True)


if __name__=="__main__":
    build()
