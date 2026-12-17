"""Enna's storage counter. A gold key above the doors and on each approach."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/homelands'))
from masonry import BANNER, METAL, Masonry, base_atlas, export, hull, shapes
from arcade import decorate


class Inn(Masonry):
    @staticmethod
    def map_uv(mat, u, v):
        if mat == BANNER:
            return (3 + 122*u)/512, (259 + 196*v)/512
        if mat == 'key':
            return (3 + 122*u)/512, (466 + 42*v)/512
        return Masonry.map_uv(mat, u, v)


def paint():
    # The sign takes the foot of the cloth tile. Keep a gutter around
    # each motif for filtering at the far end of the market lane.
    tile = Image.new('RGB', (128, 256), '#421c41')
    ink, trim, gold, light = '#331533', '#c8833e', '#ffbe44', '#fff1b4'
    d = ImageDraw.Draw(tile)
    d.rectangle((13,0,114,202), '#822856')
    for x in (8,18,109,119):
        d.line((x,0,x,202), gold, 3)
    for y in (28,147,157):
        d.line((0,y,127,y), trim, 4)
    d.ellipse((24,44,104,129), light)
    d.ellipse((46,36,111,110), '#822856')
    d.polygon([(76,52),(82,70),(96,77),(82,84),(76,100),(70,84),(56,77),(70,70)], gold)
    d.polygon([(39,168),(89,168),(64,190)], gold)
    # Long bow, shoulder and two teeth. Leave a dark opening in the
    # bow so the key reads on both the sunlit and shaded walls.
    d.rectangle((0,207,127,255), ink)
    d.rounded_rectangle((4,211,124,251), 8, outline=trim, width=2)
    d.rectangle((40,226,101,232), gold)
    d.rectangle((40,226,101,227), light)
    for x in (79,94):
        d.rectangle((x,232,x+6,242), gold)
    d.rectangle((52,222,58,236), gold)
    d.ellipse((19,215,48,244), gold)
    d.ellipse((26,222,41,237), ink)
    d.arc((19,215,48,244), 188, 338, light, 3)
    for x in (11,115):
        d.ellipse((x-2,229,x+2,233), light)
    y,x = np.mgrid[:256,:128]
    folds = .92 + .09*np.cos(x/9+.63*np.sin(y/47)) + .022*np.sin(y*2.4)
    folds[207:] = 1
    return Image.fromarray(np.uint8(np.clip(np.asarray(tile)*folds[...,None], 0, 255)))


def inn(mesh):
    building = shapes(mesh, 'stillmere', 'bank')
    next(building)
    # Local +Z faces Enna. The side boards sit above the shutters.
    for x in (-1.32,1.32):
        mesh.box(x,5.04,4.76,.2,.74,.58,METAL)
    for side in (0,-1,1):
        def point(u, v, depth):
            if side:
                return (side*(6+depth), 4.25+v, -.45-side*u)
            return (u, 5.51+v, 5.02+depth)
        profile = [(-1.72,-.62),(1.72,-.62),(1.88,-.46),(1.88,.46),
                   (1.72,.62),(-1.72,.62),(-1.88,.46),(-1.88,-.46)]
        back = [point(x,y,-.04) for x,y in profile]
        face = [point(x,y,.43 if not side else .22) for x,y in profile]
        for i in range(len(face)):
            mesh.face([face[i-1],back[i-1],back[i],face[i]], METAL)
        mesh.face(back[::-1], METAL, [(.5-x/3.76,.5-y/1.24) for x,y in profile[::-1]])
        mesh.simple_face(face, 'key', [(.5+x/3.76,.5-y/1.24) for x,y in profile])
    yield
    yield from building


def build():
    folder = ROOT / 'package/obj/blocking/stillmere'
    folder.mkdir(parents=True, exist_ok=True)
    atlas = base_atlas('stillmere')
    decorate(atlas)
    atlas.paste(paint(), (0,256))
    atlas.save(folder / 'inn.png')
    export('stillmere', 'bank', inn, lambda m: hull(m,'bank','stillmere'),
           'obj/blocking/stillmere/inn.ktx2', Inn(), always_lods=True)


if __name__ == '__main__':
    build()
