"""Sen's limewashed cottage on the north edge of the market."""
from math import cos, pi, sin

from PIL import Image, ImageDraw
import numpy as np

from building_paint import HERE, SIZE, cottage_atlas, image
from cottage_sign import roundel, signed_cottage
from emblems import bound_reeds
from land import P
from shapes import STONE, WOOD, export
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
    bound_reeds(ImageDraw.Draw(panel))
    return panel


def drying_colours():
    # The house has no canopy. Use its cloth tile for the four materials
    # in the two bundles. Run the fibres up the long axis of the reeds.
    y, x = np.mgrid[:SIZE, :SIZE]
    grain = np.sin(.76*x+.54*np.cos(.045*y)) + .5*np.cos(.33*x+.03*y)
    strip = 1+.052*grain+.06*np.cos(.065*x)+.026*np.sin(.32*y)
    strip *= 1-.27*np.exp(-((y/SIZE-.84)/.09)**2)
    cloth = np.array([[186, 132, 47], [253, 247, 206], [223, 47, 24],
                      [254, 179, 45]])
    return image(strip[..., None]*cloth[x*len(cloth)//SIZE])


def drying_rack(mesh, side):
    # Five stems fan out from the red binding, as on the cottage sign.
    # A pair of pegs under the sill hold the sheaf off the glass.
    centre = side*1.65
    front = 2.32
    for dx in (-.12, .12):
        mesh.box(centre+dx, 1.14, 2.21, .068, .069, .38, WOOD)

    def ring(x, y, z, width, depth):
        return [(x+width*cos(n*pi/3), y, z+depth*sin(n*pi/3))
                for n in range(6)]

    def band(rows, colour):
        left = (colour+.09)/4
        right = (colour+.91)/4
        for i, (low, high) in enumerate(zip(rows, rows[1:])):
            v = .96-.92*i/(len(rows)-1)
            w = .96-.92*(i+1)/(len(rows)-1)
            for n in range(6):
                m = (n+1) % 6
                mesh.simple_face([low[n], high[n], high[m], low[m]], 11,
                                 [(left,v),(left,w),(right,w),(right,v)])
        for edge in (rows[0], rows[-1][::-1]):
            mesh.simple_face(edge, 11, [((left+right)/2, .35)]*6)

    for i, tip in enumerate((1.84, 2.02, 2.12, 2.00, 1.86)):
        lean = (i-2)*side
        x = centre+.176*lean
        z = front+.024*(i % 2)
        band([ring(centre+.071*lean, .93+.022*(i % 3), front, .033, .03),
              ring(centre+.047*lean, 1.30, front, .028, .03),
              ring(x, tip-.285, z, .026, .025)], 0)
        band([ring(x, tip-.32, z, .044, .036),
              ring(x, tip-.255, z, .077, .059),
              ring(x+.016*lean, tip-.065, z, .065, .051),
              ring(x+.021*lean, tip, z, .024, .025)], 1)

    def cord(y):
        return ring(centre, y, front, .195, .101)
    band([cord(1.19), cord(1.35)], 2)
    for y in (1.207, 1.312):
        band([ring(centre, h, front, .202, .109) for h in (y, y+.019)], 3)
    band([ring(centre, 1.20, front+.092, .032, .024),
          ring(centre, 1.26, front+.092, .076, .04),
          ring(centre, 1.34, front+.092, .038, .023)], 2)


def silk_house(mesh):
    walls = signed_cottage(mesh)
    next(walls)
    yield
    next(walls)
    yield
    next(walls)
    for side in (-1, 1):
        drying_rack(mesh, side)
    yield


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
    atlas.paste(drying_colours(), (3*SIZE,2*SIZE))
    atlas.paste(reed_silk(), (3*SIZE,3*SIZE))
    atlas.resize((1024,1024), Image.Resampling.LANCZOS).save(dest/'limewash.png')
    export('reeds','sen-cottage',silk_house,
           cottage_hull,
           'obj/blocking/reeds/limewash.ktx2',VillageSurface(2))
