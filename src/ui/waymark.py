"""Contract destination and player key at twice the display resolution."""
from pathlib import Path

from PIL import Image, ImageDraw


def build():
    # NQP-045 centres the rectangle on the world point. Anchor the tip
    # there and leave the lower half clear so roads stay visible.
    scale = 4
    atlas = Image.new('RGBA', (128 * scale, 128 * scale))
    draw = ImageDraw.Draw(atlas)

    def polygon(colour, points):
        draw.polygon([(x*scale, y*scale) for x,y in points], colour)

    def bead(colour, radius, x=32, y=25):
        draw.ellipse(tuple(v*scale for v in (x-radius,y-radius,x+radius,y+radius)), colour)

    ink, brass, cream = '#111b32', '#ffca5f', '#fff8db'
    for colour, radius, tip in ((ink,23,60), (brass,19,55), ('#aa253a',16,50)):
        width = radius-4
        polygon(colour, [(32-width,35), (32+width,35), (32,tip)])
        bead(colour,radius)
    polygon('#d73a40', [(18,24),(25,14),(37,12),(45,19),(29,32),(21,31)])
    polygon(cream, [(32,11),(36,21),(44,25),(36,29),(32,39),(28,29),(20,25),(28,21)])
    bead(ink,4,32,56)
    bead(cream,2,32,56)
    # The green arrow follows the current heading on the map.
    polygon(ink, [(73,4),(96,15),(119,4),(96,45)])
    polygon('#00ff00', [(79,10),(96,19),(113,10),(96,40)])
    dest = Path(__file__).resolve().parents[2]/'package/ui/twinlight/waymark.png'
    atlas.resize((128,128), Image.Resampling.LANCZOS).save(dest)


if __name__ == '__main__':
    build()
