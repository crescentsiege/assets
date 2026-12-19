"""Bellrest's east forge, with Orin's anvil worked into the canopy."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/homelands'))
from masonry import BANNER, LIGHT, TRIM, Masonry, base_atlas, export, shapes
from arcade import decorate


class Forge(Masonry):
    @staticmethod
    def map_uv(mat, u, v):
        if mat == BANNER:
            # Run the 5.8 m eave down the long axis of the cloth tile.
            # A tall UV span would force a blurry mip on the shallow slope.
            return (18 + 80*v)/512, (504 - 240*u)/512
        return Masonry.map_uv(mat, u, v)


def smiths_cloth():
    cloth = Image.new('RGB', (256, 128), '#80291d')
    brush = ImageDraw.Draw(cloth)
    cream, gold, ink = '#ffedaf', '#ffb442', '#191d32'
    brush.rectangle((16, 0, 239, 127), '#ab351d')
    for edge in (15, 22, 233, 240):
        brush.line((edge, 0, edge, 127), gold, 3)
    for y in (21, 94):
        brush.line((16, y, 239, y), gold, 2)
    for x in (57, 199):
        brush.polygon([(x, 37), (x+11, 58), (x, 79), (x-11, 58)], gold)
        brush.polygon([(x, 43), (x+7, 58), (x, 73), (x-7, 58)], ink)
        brush.polygon([(x, 51), (x+3, 58), (x, 65), (x-3, 58)], cream)
    # The anvil has a tapered horn, a squared heel and a flared foot.
    brush.polygon([(87, 37), (111, 37), (111, 26), (164, 26),
                   (164, 53), (147, 62), (147, 70), (160, 78),
                   (160, 89), (103, 89), (103, 78), (116, 70),
                   (116, 62), (102, 57)], ink)
    brush.rectangle((116, 30, 159, 38), cream)
    brush.polygon([(97, 42), (159, 42), (159, 50), (142, 59),
                   (142, 71), (121, 71), (121, 59), (105, 53)], gold)
    brush.polygon([(108, 82), (121, 72), (142, 72), (155, 82),
                   (155, 85), (108, 85)], cream)
    y, x = np.mgrid[:128, :256]
    folds = .93 + .10*np.cos(x/11 + .4*np.sin(y/28)) + .025*np.cos(y*2.5)
    weave = Image.fromarray(np.uint8(np.clip(np.asarray(cloth)*folds[...,None], 0, 255)))
    return weave.transpose(Image.Transpose.ROTATE_90)


def kiln_brick():
    # Two metres per wall panel. Return the running bond through both
    # UV insets, with half a joint on either edge of a course.
    y, x = np.mgrid[:256, :128]
    u = ((x+.5)/128-.015)/.97*4
    v = ((y+.5)/256-.008)/.984*8
    row = np.floor(v).astype(int) % 8
    u += .5*(row % 2)
    col = np.floor(u).astype(int) % 4
    s, t = u % 1, v % 1
    rng = np.random.default_rng(448)
    # Alternate iron-rich red clay and darker overfired faces. Let the
    # pick marks and the broken arris catch a little warm light.
    clay = np.array([[132, 63, 44], [116, 62, 50], [146, 75, 51],
                     [96, 55, 48], [128, 70, 55], [112, 66, 59]])
    face = clay[rng.integers(len(clay), size=(8, 4))[row, col]]
    fleck = rng.normal(0, 1, x.shape)
    ripple = np.cos(23*s + .7*np.cos(17*t)) + np.sin(9*t + 5*row)
    d = np.minimum(np.minimum(s, 1-s)*2, np.minimum(t, 1-t))
    joint = np.clip((d+.012*fleck+.009*ripple-.024)*19, 0, 1)
    lip = 24*np.exp(-((t-.08)/.034)**2)-19*np.exp(-((t-.92)/.059)**2)
    brick = face + (lip + 3*ripple + 6*fleck)[..., None]
    mortar = np.array([64, 52, 49]) + (3*fleck)[..., None]
    colour = mortar + joint[..., None]*(brick-mortar)
    return Image.fromarray(np.uint8(np.clip(colour, 0, 255)))


def firelight(atlas):
    # Hold the red canopy clear of the blue-grey arch. The diamond
    # lattice stays in shadow against the copper glow in the panes.
    atlas.paste(kiln_brick(), (0, 0))
    for slot, tint in [(TRIM, (.76, .73, .74)), (LIGHT, (.93, .57, .41))]:
        x, y = 128*(slot % 4), 256*(slot // 4)
        tile = np.asarray(atlas.crop((x, y, x+128, y+256)), dtype=float)*tint
        atlas.paste(Image.fromarray(np.uint8(tile)), (x, y))


def forge_hull(m):
    # Carry the walls up to the hips without extending the blocked ground
    # under the projecting eaves. The ridge follows the slate roof.
    bottom = [(x,-.7,z) for x,z in ((-5,4),(5,4),(5,-4),(-5,-4))]
    # Camera hits in the last metre do not shorten the view (ZON-046).
    # Allow the half-metre near plane around the projecting slate lip.
    wall = [(x,4.36,z) for x,_,z in bottom]
    skirt = [(x*1.23,4.36,z*1.275) for x,_,z in bottom]
    eaves = [(x,5.36,z) for x,_,z in skirt]
    left, right = (-3.212,7.76,0), (3.212,7.76,0)
    m.simple_face(bottom[::-1],TRIM)
    for i in range(4):
        j = (i+1)%4
        m.simple_face([bottom[i],bottom[j],wall[j],wall[i]],TRIM)
        m.simple_face([wall[i],wall[j],skirt[j],skirt[i]],TRIM)
        m.simple_face([skirt[i],skirt[j],eaves[j],eaves[i]],TRIM)
    a,b,c,d = eaves
    for side in ([a,b,right,left],[b,c,right],[c,d,left,right],[d,a,left]):
        m.simple_face(side,TRIM)
    # The canopy over the apron projects another 1.65 m beyond the
    # roof. Catch the camera above the player when turning back north,
    # including the near plane. Keep the ground under the cloth open.
    m.box(2.8, 2.13, 5.53, 7.0, 2.08, 3.92, TRIM)


def build():
    atlas = base_atlas('stillmere')
    decorate(atlas)
    firelight(atlas)
    atlas.paste(smiths_cloth(), (128*(BANNER % 4), 256*(BANNER // 4)))
    folder = ROOT / 'package/obj/blocking/stillmere'
    folder.mkdir(parents=True, exist_ok=True)
    atlas.save(folder / 'forge.png')
    export('stillmere', 'forge', lambda m: shapes(m, 'stillmere', 'forge'),
           forge_hull,
           'obj/blocking/stillmere/forge.ktx2', Forge(), always_lods=True)


if __name__ == '__main__':
    build()
