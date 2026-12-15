"""Fans of chipped chalk, marl, shingle and ore around the work stations."""
from math import cos, sin, pi
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src/reach"))
from banks import small_shape
from shapes import Surface, PACKAGE

SEED = 41987


class Shale(Surface):
    @staticmethod
    def map_uv(mat,u,v):
        return ((mat%2+.04+.92*u)/2,(mat//2+.04+.92*v)/2)


def flecks(path,tints):
    rng = np.random.default_rng(SEED)
    atlas = Image.new("RGB",(256,256))
    y,x = np.mgrid[:128,:128]
    for i,base in enumerate(tints):
        grain = x*.09+y*.39+1.3*np.sin(x*.04)
        tone = .98+.047*np.sin(grain)+.086*np.cos(x*.04-y*.07)+rng.normal(0,.046,y.shape)
        # Ochre wash near the foot. Leave the broken upper plane dry.
        tone -= .37*(y/127)**2
        patch = Image.fromarray(np.uint8(np.clip(np.array(base)*tone[...,None],0,255)))
        draw = ImageDraw.Draw(patch)
        for _ in range(160):
            u,v = map(int,rng.integers(0,128,2))
            tint = np.array(patch.getpixel((u,v)))*rng.uniform(.61,1.3)
            draw.line((u,v,u+int(rng.integers(1,9)),v-1),tuple(map(int,tint)))
        atlas.paste(patch,(128*(i%2),128*(i//2)))
    atlas.save(path)


def split(m,rng,x,z,w,d,h,slot):
    # An oblique fracture across the top of each fragment. The skirt
    # continues down into the turf on the low side of a sloping shoulder.
    angle = rng.random()*2*pi
    n = rng.randrange(4,7)
    rim,foot,top = [],[],[]
    for i in range(n):
        a = angle+i*2*pi/n
        dx,dz = w*sin(a),d*cos(a)
        foot.append((x+.87*dx,-.44,z+.87*dz))
        rim.append((x+dx,.24*h,z+dz))
        cut = rng.uniform(.56,.86)
        top.append((x+cut*dx+.08*w,h*(.75+.25*sin(a)),z+cut*dz))
    for i in range(n):
        j = (i+1)%n
        for low,high,v,t in ((foot,rim,1,.51),(rim,top,.51,.16)):
            m.simple_face([low[i],low[j],high[j],high[i]],slot,[(0,v),(1,v),(1,t),(0,t)])
        m.simple_face([(x,h,z),top[i],top[j]],slot,[(.5,.16),(.04,.33),(.96,.33)])
        m.simple_face([(x,-.44,z),foot[j],foot[i]],slot)


def fan(m,band,index):
    rng = Random(SEED+band*13+index)
    centres = [(0,0)]
    count = (11,7,4,2)[band]
    while len(centres)<count:
        x,z = rng.uniform(-1.65,1.65),rng.uniform(-1.02,1.02)
        if all((x-a)**2+(z-b)**2>.33 for a,b in centres):
            centres.append((x,z))
    for i,(x,z) in enumerate(centres):
        if i==4:
            yield
        size = 1 if i==0 else rng.uniform(.38,.89)
        split(m,rng,x,z,.39*size,rng.uniform(.22,.37)*size,
              (.37 if not i else .31*size),rng.randrange(4))
    yield


def build(zone):
    palette = {
        "chalkbank": [(173,162,138),(149,144,127),(126,119,105),(185,175,151)],
        "copper": [(149,81,49),(83,69,64),(153,102,65),(65,105,82)],
        "fen": [(108,114,101),(129,127,105),(99,100,89),(140,141,122)],
        "sedge": [(135,132,112),(116,116,98),(151,143,123),(112,105,94)],
    }
    group = zone+"-spalls"
    path = PACKAGE/"obj/decor"/group
    path.mkdir(exist_ok=True)
    flecks(path/"seams.png",palette[zone])
    for band in range(4):
        for index in range(4):
            m = Shale()
            name = f"fan-{band}-{index}"
            small_shape(name,m,fan(m,band,index),f"obj/decor/{group}/seams.ktx2",group)


if __name__ == "__main__":
    build(sys.argv[1])
