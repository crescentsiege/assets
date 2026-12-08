"""Bronze survey arches with twin lamps and a double-sided enamel destination board."""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from waygates import P, ROOT, gate_model, read, zone_rows

sys.path.insert(0, str(ROOT/'src/reach'))
sys.path.insert(0, str(ROOT/'src/sedge'))
from shapes import Surface, export
from lettering import ink

GROUP = "waygates"
OUT = P/"obj/blocking"/GROUP
TEXTURE = "obj/blocking/waygates/enamel.ktx2"
# Upper atlas rows hold the destination and access legends. Lower swatches cover
# the post faces, bright bevels, overhanging caps and the leaded lamp glass.
SWATCHES = [(8,378,122,501), (138,378,244,501), (262,378,372,501), (389,378,500,501)]


def atlas(legends):
    im = Image.new("RGB", (512,512), "#273b3b")
    draw = ImageDraw.Draw(im)
    rects = {}
    for n, legend in enumerate(legends):
        top = n*24
        draw.rectangle((0,top,511,top+23), fill="#193536")
        draw.line((4,top+2,507,top+2), fill="#99a789")
        draw.line((4,top+21,507,top+21), fill="#aa9467")
        scale = 16
        width = sum((2.6 if c==' ' else 4.1)*scale/5 for c in legend)
        ink(draw, ((512-width)/2,top+4), legend, scale, (255,239,187))
        # Crop each sign to its inscription; short words retain the same weight.
        half = min(253, max(width/2+12, 35))
        rects[legend] = (256-half, top+.5, 256+half, top+23)
    rng = np.random.default_rng(7031)
    for k, (left,top,right,bottom) in enumerate(SWATCHES):
        yy,xx = np.mgrid[0:bottom-top+1,0:right-left+1]
        base = np.array([(88,102,95),(146,111,67),(60,74,72),(75,215,192)][k])
        shade = 1+.09*np.cos(xx/15)+.06*np.sin(yy/29)+rng.normal(0,.025,xx.shape)
        if k==3: shade = .72+.65*np.exp(-((xx-54)/31)**2)+.10*np.cos((xx+yy)/12)
        im.paste(Image.fromarray(np.uint8(np.clip(shade[...,None]*base,0,255))),(left,top))
        if k==0:
            for j in (31,73,109):
                draw.line((left,top+j,right,top+j+1),fill="#3f514f",width=2)
                draw.line((left,top+j+2,right,top+j+3),fill="#808579")
        elif k==1:
            for x in (left+5,right-5):draw.line((x,top,x,bottom),fill="#e2c195",width=2)
    im.save(OUT/"enamel.png")
    return rects


class Arch(Surface):
    face = Surface.simple_face

    def __init__(self, sign, badge):
        super().__init__()
        self.rects = [*SWATCHES, sign, badge]

    def map_uv(self, mat, u, v):
        x,y,r,b = self.rects[mat]
        return ((x+(r-x)*u)/512, (y+(b-y)*v)/512)


def board(m, y, width, height, mat):
    m.box(0,y-.04,0,width+.13,height+.08,.80,1)
    for side in (-1,1):
        z = side*.408
        a = side*width/2
        m.face([(-a,y,z),(a,y,z),(a,y+height,z),(-a,y+height,z)], mat)


def arch(m, badge):
    # Footings key into slopes. Only the piers collide, leaving the doorway clear.
    for x in (-1.65,1.65):
        m.box(x,-.85,0,.74,1.13,.86,0)
        m.box(x,.28,0,.48,2.62,.55,0)
        m.box(x,.42,0,.57,.13,.65,1)
        m.box(x,2.49,0,.65,.16,.75,1)
        m.box(x,2.65,0,.52,.43,.58,3)
        m.box(x,3.08,0,.72,.14,.76,1)
        for z in (-.281,.281):
            m.box(x,.66,z,.105,1.65,.035,3)
    # Segmented vault flares its crown over the passage.
    for i in range(7):
        a,b = (math.pi*j/7 for j in (i,i+1))
        cross = [(r*math.cos(t), 2.9+h*math.sin(t)) for r,h,t in
                 ((1.41,.75,a),(1.91,1.13,a),(1.91,1.13,b),(1.41,.75,b))]
        front=[(x,y,.30) for x,y in cross]
        back=[(x,y,-.30) for x,y in cross]
        m.face(front,1 if i%2 else 0)
        m.face(list(reversed(back)),1 if i%2 else 0)
        for j in range(4):
            k=(j+1)%4
            m.face([front[j],back[j],back[k],front[k]],3 if j==3 else 1)
    yield
    board(m,4.02,3.98,.53,4)
    if badge: board(m,3.70,1.80,.23,5)
    yield


def hull(m):
    for x in (-1.65,1.65):
        m.box(x,-.85,0,.74,4.07,.86,0)


def portal_light():
    folder = P/"fx/travel"
    folder.mkdir(parents=True, exist_ok=True)
    y,x = (np.mgrid[:128,:128]+.5)/64-1
    # An open corona with a dim centre leaves the far side of the threshold visible.
    radius = np.sqrt((x/.73)**2+(y/.85)**2)
    rim = np.exp(-((radius-.94)/.034)**2)
    halo = np.exp(-((radius-.91)/.135)**2)
    glint = np.cos(4*np.arctan2(y,x))**10
    alpha = np.uint8(np.clip(145*rim+68*halo+32*halo*glint,0,255))
    rgba = np.stack([64+65*rim, 160+80*rim, 163+85*rim, alpha],axis=-1).astype(np.uint8)
    Image.fromarray(rgba).save(folder/"threshold.png")
    (folder/"threshold.effect.toml").write_text('''life = 0
[[part]]
kind = "billboard"
frames = ["fx/travel/threshold.ktx2"]
blend = ["src_alpha", "one"]
address = "clamp"
life = 0
[part.billboard]
width = 3.45
height = 3.55
board_count = 1
''')


def build():
    OUT.mkdir(exist_ok=True,parents=True)
    portal_light()
    names = read(P/"strings/en/zone.toml")
    models = {}
    for row in zone_rows().values():
        for warp in read(ROOT/"src"/row["server"]).get("warp",[]):
            label = names[zone_rows()[warp['to_zone']]['name']]
            restriction = {(): "",(1,): "Accord only",(2,): "Dominion only"}[tuple(warp.get("nations",[]))]
            models[gate_model(warp)] = (label,restriction)
    rects = atlas(sorted({text for pair in models.values() for text in pair if text}))
    for key, (label, badge) in models.items():
        mesh = Arch(rects[label],rects.get(badge,rects[label]))
        export(GROUP,key,lambda m: arch(m,badge),hull,TEXTURE,mesh=mesh)


if __name__ == "__main__":
    build()
