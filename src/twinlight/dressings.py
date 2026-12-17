"""Ves's cottage, with the rolled linen of the field dressing over the door."""
import numpy as np
from PIL import Image, ImageDraw

from building_paint import HERE, SIZE, cottage_atlas, image
from land import P
from cottage_sign import roundel, signed_cottage
from shapes import STONE, export
from village import VillageSurface


def linen():
    # The near end of the roll opens on the lower left, as on the pack icon.
    panel = roundel('#153c43', '#147574', '#10555c')
    brush = ImageDraw.Draw(panel)
    # A folded hem on the far end and a dark spiral in the open end.
    brush.polygon([(101,272),(275,101),(338,108),(399,161),(412,224),
                   (231,404),(134,388)], '#a86837', '#593a27', 10)
    brush.polygon([(110,276),(277,109),(338,115),(173,286)], '#fff5d7')
    brush.polygon([(173,286),(338,115),(394,164),(224,337)], '#ffde99')
    brush.polygon([(224,337),(394,164),(403,220),(230,394)], '#e8ad62')
    brush.line([(244,147),(302,154),(363,204),(371,256)], '#c98148', 9)
    brush.line([(252,139),(310,146),(371,196),(380,248)], '#fff6d7', 9)
    brush.ellipse((85,255,249,412), '#eeb768', '#fff6d7', 16)
    brush.arc((117,286,218,385), 18, 332, '#653b29', 18)
    brush.arc((143,309,207,358), 150, 362, '#ffe8af', 12)
    return panel


def build():
    dest = P / 'obj/blocking/dressings'
    dest.mkdir(exist_ok=True)
    with Image.open(HERE / 'paint/reach.png') as original:
        atlas = cottage_atlas(original.convert('RGB'))
    # Keep the plaster shadows and individual courses of the village roof.
    for row in (0, 1):
        for col in range(3):
            x, y = col*SIZE, row*SIZE
            wall = np.asarray(atlas.crop((x,y,x+SIZE,y+SIZE)), dtype=float)
            wash = wall.mean(axis=2, keepdims=True)
            atlas.paste(image(wash * [.55,1.08,1.03]), (x,y))
    roof = np.asarray(atlas.crop((3*SIZE,0,4*SIZE,SIZE)), dtype=float)
    atlas.paste(image(roof.mean(axis=2, keepdims=True) * [1.58,.76,.52]), (3*SIZE,0))
    atlas.paste(linen(), (3*SIZE,3*SIZE))
    atlas.resize((1024,1024), Image.Resampling.LANCZOS).save(dest/'linen.png')
    export('dressings', 'ves-cottage', signed_cottage,
           lambda m: m.box(0,-.28,0,5.11,3.7,4.13,STONE),
           'obj/blocking/dressings/linen.ktx2', VillageSurface(1))
