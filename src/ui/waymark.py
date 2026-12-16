"""Contract destination and player key at twice the display resolution."""
from pathlib import Path

from PIL import Image, ImageDraw


def build():
    # NQP-045 centres the rectangle on the world point. Anchor the tip
    # there. Lean the head northwest to clear the player arrow
    # on the short southbound trip from Sen to Pella.
    scale = 4
    atlas = Image.new('RGBA', (256 * scale, 128 * scale))
    draw = ImageDraw.Draw(atlas)

    def polygon(colour, points):
        draw.polygon([(x*scale, y*scale) for x,y in points], colour)

    def bead(colour, radius, x=30, y=30):
        draw.ellipse(tuple(v*scale for v in (x-radius,y-radius,x+radius,y+radius)), colour)

    ink, brass, cream = '#111b32', '#ffca5f', '#fff8db'
    for colour, radius, tip in ((ink,23,65), (brass,19,58), ('#aa253a',16,51)):
        # Tangents from each tip to the disc form the two sloping sides.
        mid = radius**2 / (2*(tip-30))
        spread = (radius**2/2 - mid**2)**0.5
        a,b = 30+mid-spread,30+mid+spread
        polygon(colour, [(a,b), (b,a), (tip,tip)])
        bead(colour,radius)
    polygon('#d73a40', [(16,29),(23,19),(35,17),(43,24),(27,37),(19,36)])
    polygon(cream, [(30,16),(34,26),(42,30),(34,34),(30,44),(26,34),(18,30),(26,26)])
    bead(ink,5,64,64)
    bead(cream,3,64,64)
    # The green arrow follows the current heading on the map.
    polygon(ink, [(137,4),(160,15),(183,4),(160,45)])
    polygon('#00ff00', [(143,10),(160,19),(177,10),(160,40)])
    dest = Path(__file__).resolve().parents[2]/'package/ui/twinlight/waymark.png'
    atlas.resize((256,128), Image.Resampling.LANCZOS).save(dest)


if __name__ == '__main__':
    build()
