"""Salt bloom, runnels and yard fittings for the Weir's working buildings."""
import numpy as np
from PIL import Image
import masonry


def stain(path,seed):
    rng=np.random.default_rng(seed)
    with Image.open(path) as base:
        art=np.asarray(base.resize((1024,1024),Image.Resampling.BICUBIC),dtype=float)
    # The pads and the work yards use different atlas conventions. Both
    # divide into two courses of four panels.
    def cloud(w,h):
        pixels=Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(pixels.resize((256,512),Image.Resampling.BICUBIC))/127.5-1
    v,u=np.mgrid[0:1:512j,0:1:256j]
    for k in range(8):
        i,j=k%4*256,k//4*512
        panel=art[j:j+512,i:i+256]
        salt=cloud(19,13)+.49*cloud(84,118)
        grain=cloud(145,361)+.68*cloud(34,31)
        runoff=cloud(31,6)+.54*cloud(103,14)+.28*grain
        apron=np.clip(4.2*v-3.19+.41*salt+.21*runoff,0,1)
        streak=np.clip(.98-3.16*v+.57*runoff+.13*grain,0,1)
        bloom=np.clip(.73*salt+.35*grain+.23*runoff-.58,0,1)
        panel+=(-47*apron-38*streak+13*grain+12*salt-13)[...,None]
        panel+=np.clip(.76*bloom+.28*apron,0,1)[...,None]*[-46,13,-27]
        panel+=(np.exp(-((v-.77+.11*salt)/.045)**2)*21)[...,None]
    Image.fromarray(np.uint8(art.clip(0,255))).save(path)


def keg(m,x,z,y,oak,band):
    m.loft([(y,x,z,.29,.29),(y+.37,x,z,.37,.37),(y+.81,x,z,.29,.29)],9,oak)
    for h in (.11,.61):
        m.loft([(y+h,x,z,.344,.344),(y+h+.067,x,z,.344,.344)],9,band)


def arrival(m,town,key):
    yield from masonry.shell(m,town,key)
    oak,metal,cap=masonry.WOOD,masonry.METAL,masonry.TRIM
    if key=="gate":
        for x in (-3.72,3.72):
            m.box(x,-.86,0,2.21,1.09,4.18,cap)
            m.box(x,.21,0,2.06,.18,3.94,metal)
            for y in (.82,3.71):
                m.box(x,y,0,1.62,.16,3.31,oak)
            for side in (-1,1):
                for dx in (-.61,.61):
                    m.box(x+dx,.5,side*1.57,.21,4.76,.26,cap)
            m.box(x,4.86,-1.71,1.95,.21,.86,oak)
            masonry.canopy(m,x,5.06,-1.8,2.14,1.05,.58,masonry.ROOF)
            keg(m,x-.36,-1.8,.56,oak,metal)
    else:
        for x in (-2.65,2.65):
            for z in (-1.68,1.68):
                m.box(x,-.42,z,.62,.67,.61,cap)
                m.box(x,.25,z,.48,.14,.47,metal)
        for y,w,d in ((-.36,5.82,.87),(.16,5.62,.68)):
            m.box(0,y,-1.53,w,.52,d,cap)
        for x in np.arange(-2.21,2.23,.54):
            m.box(x,1.14,-1.77,.44,1.19,.12,oak)
        for y in (.96,2.33):
            m.box(0,y,-1.83,5.17,.17,.19,metal)
        for x in (-2.14,-1.43,1.81):
            keg(m,x,-2.29,-.05,oak,metal)
        for i in range(9):
            m.box((i-4)*.64,2.58,1.94,.57,.58,.09,masonry.BANNER)
    yield
