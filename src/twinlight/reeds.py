"""Sen's limewashed cottage on the north edge of the market."""
from PIL import Image, ImageDraw
import numpy as np

from building_paint import HERE, SIZE, cottage_atlas, image
from land import P
from shapes import STONE, export
from village import VillageSurface, cottage


def cross_stitch(panel):
    # The centre post splits the gable. Mirror the reed heads on the two
    # sides of the post, above the lintel and below the sloping boards.
    d = ImageDraw.Draw(panel)
    for side in (-1, 1):
        def point(x, y):
            return (256+side*x, y)

        d.line([point(10, 229), point(184, 229)], '#f6c567', 4)
        for x in range(23, 166, 22):
            d.polygon([point(x, 223), point(x+7, 228), point(x, 233),
                       point(x-7, 228)], '#ffe4a1')
        for x, tip in [(36, 149), (69, 172), (102, 196)]:
            d.line([point(x, 216), point(x, tip)], '#e7b85e', 4)
            d.polygon([point(x, tip-7), point(x+6, tip+5), point(x, tip+15),
                       point(x-6, tip+5)], '#ffebbe')
            for direction in (-1, 1):
                d.polygon([point(x, 215), point(x+direction*13, 198),
                           point(x+direction*10, 212)], '#ffd078')


def build():
    dest = P / 'obj/blocking/reeds'
    dest.mkdir(exist_ok=True)
    # Preserve the village plaster wear, eave shadows and slate courses.
    with Image.open(HERE / 'paint/reach.png') as original:
        atlas = cottage_atlas(original.convert('RGB'))
    for row in (0, 1):
        for col in range(3):
            x, y = col*SIZE, row*SIZE
            plaster = np.asarray(atlas.crop((x,y,x+SIZE,y+SIZE)), dtype=float)
            wash = image(plaster.mean(axis=2, keepdims=True)*[.60, .925, .55])
            if row == 0:
                cross_stitch(wash)
            atlas.paste(wash, (x,y))
    roof = np.asarray(atlas.crop((3*SIZE,0,4*SIZE,SIZE)), dtype=float)
    atlas.paste(image(roof*[.68, 1.08, .60]), (3*SIZE,0))
    atlas.resize((1024,1024), Image.Resampling.LANCZOS).save(dest/'limewash.png')
    export('reeds','sen-cottage',cottage,
           lambda m:m.box(0,-.28,0,5.11,3.7,4.13,STONE),
           'obj/blocking/reeds/limewash.ktx2',VillageSurface(2))
