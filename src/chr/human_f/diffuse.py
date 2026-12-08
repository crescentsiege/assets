"""Project the original painted studies onto the tailoring and anatomy UV islands."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from sculpt import ISLANDS

SOURCE = Path(__file__).with_name("paint")
SIZE = 512
SWATCHES = ("quilt", "strap", "plate", "forest", "brocade", "velvet", "boot", "mail", "hair")
STYLES = ("base", "sentinel", "pathfinder", "vigil")


@lru_cache
def library():
    def read(name):
        return np.asarray(Image.open(SOURCE / name).convert("RGB"), dtype=np.float32)
    def cut(image, divisions, index):
        height,width = image.shape[:2]
        row,col = divmod(index,divisions)
        # Bleed between the painted panels is outside the usable island.
        return image[round(height*row/divisions)+3:round(height*(row+1)/divisions)-3,
                     round(width*col/divisions)+3:round(width*(col+1)/divisions)-3]
    material = read("materials.png")
    garments = read("garments.png")
    return {"face": read("face.png"),
            **{name:cut(material,3,i) for i,name in enumerate(SWATCHES)},
            **{name:cut(garments,2,i) for i,name in enumerate(STYLES)}}


def sample(key,u,v):
    src=library()[key]
    x=np.clip(u,0,1)*(src.shape[1]-1)
    y=np.clip(v,0,1)*(src.shape[0]-1)
    i,j=x.astype(int),y.astype(int)
    right=np.minimum(i+1,src.shape[1]-1)
    below=np.minimum(j+1,src.shape[0]-1)
    fx,fy=(x-i)[...,None],(y-j)[...,None]
    return (src[j,i]*(1-fx)+src[j,right]*fx)*(1-fy)+(src[below,i]*(1-fx)+src[below,right]*fx)*fy


def mix(a,b,amount):
    t=np.clip(amount,0,1)[...,None]
    return a*(1-t)+b*t


def paint_island(slot,island,style,u,v):
    wraps = island in {"face","bodice"}
    turn = np.interp(u,[0,.1,.9,1],[0,.25,.75,1]) if wraps else u
    a = (turn*2-1)*np.pi
    side = np.sin(a)
    forward = np.cos(a)
    # Wrapped source samples meet continuously at the hidden centre-back seam.
    horizontal = .5 + .485*np.sin(a)
    vertical = np.clip(v,.003,.997)
    facing = np.clip(forward*2.8,0,1)
    diffuse = .84 + .13*np.cos(a+.40) + .055*(1-v)
    cloth = dict(base="quilt",sentinel="mail",pathfinder="forest",vigil="velvet")[style]
    if island=="face":
        y=1.786-v*(1.786-1.528)
        face_v=np.interp(y,[1.528,1.55,1.582,1.621,1.664,1.699,1.731,1.786],
                            [.951,.91,.733,.604,.399,.22,.077,.003])
        width=np.interp(y,[1.528,1.548,1.579,1.621,1.663,1.716,1.755,1.786],
                        [.030,.058,.072,.085,.088,.091,.084,.046])
        portrait=sample("face",.502+.391*side*width/.088,face_v)
        temple=sample("face",.30+.025*np.sin(5*a),.59+.028*np.cos(3*a+v*9))
        temple*= (.88+.14*np.clip(forward,0,1))[...,None]
        return mix(temple,portrait,np.clip((forward+.02)*3.2,0,1))*(.97+.035*forward)[...,None]
    if island in {"neck","ear"}:
        if island=="ear":
            return sample("face",.069+.088*horizontal,.36+.25*v)*diffuse[...,None]
        skin=sample("face",.29+.045*horizontal,.59+.04*v)
        muscle=1+.07*np.exp(-((np.abs(side)-(.62-.30*v))/.14)**2)
        return skin*((.75+.14*forward+.12*v)*muscle)[...,None]
    if island=="bodice":
        front=sample(style,horizontal,vertical)
        back=sample(cloth,horizontal,vertical)
        belt=(v>.677)&(v<.818)
        belt_paint=sample("strap",horizontal,.16+(v-.67)*1.2)
        back=np.where(belt[...,None],belt_paint,back)
        if style in {"base","pathfinder"}:
            diagonal=np.abs((1-horizontal)-(.16+.56*v))
            back=mix(back,sample("strap",vertical,.65+diagonal),np.clip((.07-diagonal)*180,0,1))
        return mix(back,front,facing)*diffuse[...,None]
    if slot=="hair":
        colour=sample("hair",horizontal,vertical)
        ridges = (1+.065*np.cos(22*a+v*(13 if island=="lock" else 3)))
        colour*=ridges[...,None]
        if island=="lock":
            colour=mix(colour,sample("strap",horizontal,.22+v*.20),((v>.78)&(v<.86)).astype(float))
        return colour*(.77*diffuse)[...,None]
    swatch = {
        "sleeve":cloth, "accent":{"base":"strap","sentinel":"plate","pathfinder":"strap","vigil":"brocade"}[style],
        "mantle":"forest", "leg":{"base":"boot","sentinel":"mail","pathfinder":"boot","vigil":"quilt"}[style],
        "skirt":{"base":"quilt","sentinel":"plate","pathfinder":"forest","vigil":"velvet"}[style],
        "palm":"boot","finger":"boot","cuff":"plate",
        "boot":{"base":"strap","sentinel":"plate","pathfinder":"strap","vigil":"velvet"}[style],
        "toe":"plate" if style=="sentinel" else "boot","welt":"boot",
        "crown":{"base":"hair","sentinel":"plate","pathfinder":"forest","vigil":"velvet"}[style],
        "trim":"plate","fall":"plate" if style=="sentinel" else "brocade" if style=="vigil" else "forest",
    }[island]
    # Choose the repeat length to match the circumference of each garment piece.
    repeats={"skirt":4 if style!="vigil" else 2,"palm":1,"toe":1,
             "sleeve":1,"crown":2,"accent":2,"leg":1,"fall":2}
    if island in repeats:
        horizontal=.5+.489*np.sin(a*repeats[island]+.27)
    if island=="mantle":
        horizontal=u
    if island=="toe":
        # A toe-to-heel UV axis lets grain follow the last and leaves a rounded, rubbed toe.
        horizontal=.06+.88*(.5+.5*np.sin(a))
        vertical=.10+.79*(.68*v+.32*(.5+.5*np.cos(a)))
    colour=sample(swatch,horizontal,vertical)
    if island=="palm" and style=="sentinel":
        colour=mix(colour,sample("plate",horizontal,.46+.32*vertical),
                   np.clip((.87-v)*30,0,1)*np.clip((forward+.12)*4,0,1))
    if island=="palm":
        seam=np.exp(-((np.abs(side)-.64)/.08)**2)
        colour*= (.82+.12*(1-v))[...,None]
        colour+=seam[...,None]*np.array([34,25,16])
    if island=="finger" and style in {"base","pathfinder"}:
        skin=sample("face",.32+.06*horizontal,.60+.047*vertical)
        skin*= (.80+.15*forward+.05*(1-v))[...,None]
        skin+=np.exp(-((v-.56)/.035)**2)[...,None]*12
        nail=np.clip((1-((v-.86)/.095)**2-(side/.55)**2)*4,0,1)*np.clip(5*forward,0,1)
        skin=mix(skin,np.array([164,106,86]),nail*.66)
        colour=mix(colour,skin,np.clip((v-.31)*45,0,1))
    if island=="leg":
        # Unarmoured trousers use a cool desaturated leather over blue-grey wool.
        if style in {"base","pathfinder"}:
            colour=mix(colour, sample("quilt",horizontal,vertical),np.full_like(v,.40))
        knee=np.exp(-((v-.62)/.12)**2)
        colour*=(1+.10*knee*forward)[...,None]
    elif island=="skirt" and style=="vigil":
        border=np.abs(side)
        stripe=.24+.16*v
        colour=mix(colour,sample("brocade",horizontal,vertical),
                   np.clip((stripe-border)*90,0,1)*(forward>0))
    elif island in {"boot","toe","palm","finger","welt"}:
        if island=="boot":
            if style!="sentinel":
                ground=sample("boot",horizontal,.12+.73*v)
                for centre in (.18,.73):
                    ground=mix(ground,sample("strap",horizontal,np.clip(.19+(v-centre)*.52,0,1)),
                               np.clip((.066-np.abs(v-centre))*95,0,1))
                colour=ground
            colour+=(np.exp(-((v-.06)/.015)**2)*25)[...,None]
        elif island=="welt":
            colour*=.50
            colour+=np.exp(-((v-.29)/.10)**2)[...,None]*32
        elif island=="finger":
            colour*=.70
            colour+=(np.exp(-((v-.50)/.04)**2)*16)[...,None]
        elif island=="toe":
            colour+=(24*(1-v)**2-8*v)[...,None]
            seam=np.exp(-((v-.55-.15*np.cos(a))/.020)**2)
            colour+=seam[...,None]*np.array([42,32,22])
    elif island in {"skirt","sleeve","mantle","crown","fall"}:
        piping=(np.exp(-((v-.905)/.012)**2)+np.exp(-((v-.96)/.008)**2))
        colour+=piping[...,None]*np.array([44,37,26])
    return colour*diffuse[...,None]


def bake(path,slot,style):
    result=np.zeros((SIZE,SIZE,3),dtype=np.uint8)
    for name,(x0,y0,x1,y1) in ISLANDS[slot].items():
        left,top,right,bottom=[round(c*SIZE) for c in (x0,y0,x1,y1)]
        yy,xx=np.mgrid[top:bottom,left:right]
        u=np.clip(((xx+.5)/SIZE-x0-.002)/(x1-x0-.004),0,1)
        v=np.clip(((yy+.5)/SIZE-y0-.002)/(y1-y0-.004),0,1)
        colour=paint_island(slot,name,style,u,v)
        result[top:bottom,left:right]=np.clip(np.rint(colour),0,255).astype(np.uint8)
    Image.fromarray(result).save(path,compress_level=9)
