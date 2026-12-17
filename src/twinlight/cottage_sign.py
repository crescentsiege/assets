"""The brass rim and timber backing shared by the two cottage signs."""
from math import cos, pi, sin

from PIL import Image, ImageDraw

from building_paint import SIZE
from shapes import WOOD
from village import cottage


def roundel(edge, field, centre):
    panel = Image.new('RGB', (SIZE, SIZE), '#6b4121')
    brush = ImageDraw.Draw(panel)
    for inset, colour in [(2,'#ffdd87'), (16,'#a66330'), (23,'#ffdb7e'),
                          (30,edge), (39,field), (48,centre)]:
        brush.ellipse((inset, inset, SIZE-inset, SIZE-inset), colour)
    for i in range(12):
        angle = i * pi/6
        x, y = 256 + 223*cos(angle), 256 + 223*sin(angle)
        brush.ellipse((x-5,y-5,x+5,y+5), '#fff1b2')
    return panel


def signed_cottage(mesh):
    walls = cottage(mesh)
    next(walls)
    # Fit the board under the bargeboards, proud of the central post.
    # Include it at every distance. The cottage does not use leaf tile 15.
    def point(i, depth):
        angle = i * pi/8
        return (.84*cos(angle), 3.88+.84*sin(angle), depth)

    def texel(i):
        angle = i * pi/8
        return (.5+.5*cos(angle), .5-.5*sin(angle))

    for i in range(16):
        a, b = point(i, 2.29), point(i+1, 2.29)
        mesh.simple_face([(0,3.88,2.29),a,b], 15, [(.5,.5),texel(i),texel(i+1)])
        mesh.face([a, point(i,2.03), point(i+1,2.03), b], WOOD)
    yield
    yield from walls
