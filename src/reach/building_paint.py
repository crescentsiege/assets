"""Bake whole-wall paintings at a consistent scale from the original surface studies."""
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE = 512
V, U = np.mgrid[0:1:512j, 0:1:512j]


def swatch(column, row):
    with Image.open(HERE / "paint/masonry.png") as raw:
        w, h = raw.size
        box = (column*w//2+4, row*h//2+4, (column+1)*w//2-4, (row+1)*h//2-4)
        return np.asarray(raw.convert("RGB").crop(box).resize((SIZE,SIZE),Image.Resampling.LANCZOS))


def sample(paint, u, v):
    # Reflect rather than wrap where the scans end, keeping the boundaries continuous.
    def mirrored(t):
        return np.rint((1-np.abs(t % 2-1))*(SIZE-1)).astype(int)
    return paint[mirrored(v), mirrored(u)].astype(float)


def image(rgb):
    return Image.fromarray(np.uint8(np.rint(np.clip(rgb,0,255))))


def cottage_atlas(original):
    atlas=Image.new("RGB",(2048,2048))
    plaster, stone, timber = swatch(0,0), swatch(1,0), swatch(0,1)
    # Each plaster panel represents 6.4 metres square in building space.
    x,y=(U-.5)*6.4,(1-V)*6.4-.5
    rng=np.random.default_rng(7828)
    def grain(w,h):
        samples=Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(samples.resize((SIZE,SIZE),Image.Resampling.BICUBIC))/127.5-1
    for variant in range(3):
        u=U if variant%2==0 else 1-U
        noise=np.sin(14*U+variant+2*np.cos(9*V))*.045+.027*np.sin(43*U+2*V)
        base=sample(plaster,u*1.12+.39*variant,V+.31*variant)
        wash=((217,203,170),(194,185,153),(212,177,136))[variant]
        base=base*.57+np.array(wash)*.43
        mottling=grain(11,12)*16+grain(29,34)*8+grain(174,163)*7
        plaster_wear=grain(66,10)+.51*grain(124,21)+.18*grain(60,49)
        damage=grain(13,11)+.42*grain(69,58)+.22*grain(181,133)
        for gable in (True,False):
            eave=5.24-.70*np.abs(x) if gable else 3.24
            eave_shadow=np.exp(-np.abs(y-eave+noise)/.32)
            splash=np.exp(-np.maximum(y-.72+noise,0)/.32)
            runoff=np.exp(-np.abs(y-eave+.16+noise)/1.18)*np.clip(plaster_wear+.27,0,1)
            drip=np.zeros_like(x)
            for lip in (-2.33,-1.72,-.94,.97,1.6,2.3):
                stripe=np.exp(-((x-lip+.2*noise)/.079)**2)
                drip+=stripe*np.exp(-np.abs(y-1.28)/.63)*(y<1.41)
            value=1-.46*eave_shadow-.38*splash-.39*runoff-.37*drip
            painted=(base+mottling[...,None])*value[...,None]
            chip=np.clip((damage+.76*splash+.24*eave_shadow-.94)*6,0,1)
            bare=sample(stone,u*2.6,V*2.4)*[.92,.82,.69]
            painted+=chip[...,None]*(bare-painted)
            col,row=variant,(0 if gable else 1)
            atlas.paste(image(painted),(col*SIZE,row*SIZE))
        # A 5.6 m strip of fieldstone, with an irregular damp line at its foot.
        wall=sample(stone,u*1.85+.63*variant,V*.99+.37*variant)
        grey=wall.mean(axis=2,keepdims=True)
        wall=.60*wall+.40*grey
        damp=np.clip((V-.55+noise*1.6+.09*damage)*3.2,0,1)
        moss=damp*np.clip((122-grey[...,0])/65+.25+.25*np.sin(19*U+variant),0,1)
        wall=wall*(1-.42*damp[...,None])*(1-.84*moss[...,None])+np.array([61,77,30])*.84*moss[...,None]
        atlas.paste(image(wall),(variant*SIZE,2*SIZE))
        wood=sample(timber,u*.78+.52*variant,V+.19*variant)
        atlas.paste(image(wood*np.array([.76,.77,.78])),(variant*SIZE,3*SIZE))
    # The last column retains the existing slate, leaded glass, cloth and orchard produce.
    for row,cell in enumerate((2,4,5,7)):
        w,h=original.size
        i,j=cell%3,cell//3
        cell=original.crop((i*w//3+6,j*h//3+6,(i+1)*w//3-6,(j+1)*h//3-6))
        if row==0:
            # Keep slate courses at their original physical scale on the whole-roof panel.
            shingles=cell.resize((176,190),Image.Resampling.LANCZOS)
            panel=Image.new("RGB",(SIZE,SIZE))
            for course in range(3):
                for strip in range(-1,4):
                    panel.paste(shingles,(strip*176+course%2*88,course*174))
        else:
            panel=cell.resize((SIZE,SIZE),Image.Resampling.LANCZOS)
        if row in (0,2):
            fade=grain(17,12)*.11+grain(91,23)*.07
            streak=np.clip((V-.68+grain(42,8)*.21)*2.3,0,1)
            tint=[52,76,38] if row==0 else [128,81,63]
            paint=np.asarray(panel)*(1+fade[...,None])
            panel=image(paint+(tint-paint)*(.52*streak[...,None]))
        atlas.paste(panel,(3*SIZE,row*SIZE))
    return atlas
