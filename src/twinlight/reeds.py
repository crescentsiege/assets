"""Sen's limewashed cottage on the north edge of the market."""
from PIL import Image, ImageDraw
import numpy as np

from building_paint import HERE, SIZE, cottage_atlas, image
from cottage_sign import roundel, signed_cottage
from land import P
from shapes import STONE, export
from village import VillageSurface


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


def reed_silk():
    # As on the silk in the pack, bind five white heads with red thread.
    # Fan them out so the gaps stay green from the market path.
    panel = roundel('#123720', '#89cc5c', '#194c2b')
    brush = ImageDraw.Draw(panel)
    for x, y in [(137, 164), (375, 164), (190, 120), (322, 120), (256, 87)]:
        stem = [(256+(x-256)//7, 399), ((x+256)//2, 296), (x, y+87)]
        brush.line(stem, '#442415', 25)
        brush.line(stem, '#ffcd60', 15)
        brush.ellipse((x-28,y,x+28,y+129), '#fff6be', '#352723', 6)
        brush.ellipse((x-16,y+11,x+5,y+95), '#ffffff')
        brush.arc((x-18,y+11,x+18,y+115), -20, 92, '#e2a445', 9)
    knot = [(195, 306), (253, 330), (317, 306)]
    brush.line(knot, '#401e21', 49, joint='curve')
    brush.line(knot, '#f35129', 33, joint='curve')
    brush.line([(195, 296), (253, 320), (317, 296)], '#ffc05e', 8)
    return panel


def cottage_hull(m):
    # The market camera passes over the front gable. Allow half a metre
    # for the near plane at the bargeboards above the reed sign.
    def corners(a,y,b):
        return [(-a,y,b),(a,y,b),(a,y,-b),(-a,y,-b)]

    base = corners(2.555,-.28,2.065)
    wall = corners(2.555,2.94,2.065)
    skirt = corners(3.05,2.94,2.97)
    eaves = corners(3.05,3.65,2.97)
    m.simple_face(base[::-1],STONE)
    for lower,upper in ((base,wall),(wall,skirt),(skirt,eaves)):
        for i in range(4):
            j = (i+1)%4
            m.simple_face([lower[i],lower[j],upper[j],upper[i]],STONE)
    a,b,c,d = eaves
    front,back = (0,5.84,2.97),(0,5.84,-2.97)
    for face in ([a,b,front],[b,c,back,front],[c,d,back],[d,a,front,back]):
        m.simple_face(face,STONE)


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
    atlas.paste(reed_silk(), (3*SIZE,3*SIZE))
    atlas.resize((1024,1024), Image.Resampling.LANCZOS).save(dest/'limewash.png')
    export('reeds','sen-cottage',signed_cottage,
           cottage_hull,
           'obj/blocking/reeds/limewash.ktx2',VillageSurface(2))
