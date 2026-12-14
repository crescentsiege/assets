"""Survey sheets for field and basin charts. The origin is the top left corner."""
from pathlib import Path
import tomllib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

P = Path(__file__).resolve().parents[2] / 'package'


# Elevation samples in metres, contour interval and pigment at each sample.
SURVEYS = {
    "reach": ((2, 7, 12, 17, 25), 4,
              ((104,161,148), (162,183,124), (216,207,147), (203,166,113), (136,110,91))),
    "sedge": ((3, 8, 12, 19, 26), 4,
              ((104,147,139), (148,175,142), (195,198,144), (221,194,143), (163,139,98))),
    "chalkbank": ((7, 16, 26, 38, 57), 8,
                  ((126,157,145), (175,185,142), (213,207,158), (231,219,188), (151,143,134))),
    "fen": ((3, 6, 9, 14, 22), 3,
            ((87,133,131), (139,171,145), (179,189,135), (209,187,133), (144,116,94))),
    "copper": ((6, 12, 19, 28, 41), 5,
               ((103,162,154), (149,175,150), (215,185,142), (196,143,105), (136,99,85))),
    "terrace": ((6, 12, 19, 28, 44), 5,
                ((102,155,144), (154,174,135), (217,197,148), (178,137,97), (94,76,68))),
    "stillmere": ((3, 9, 14, 20, 32), 4,
                  ((112,171,160), (173,188,143), (204,205,156), (221,200,158), (125,106,84))),
    "embercut": ((10, 18, 27, 34, 43), 5,
                 ((225,195,135), (243,211,156), (206,155,109), (179,113,89), (116,81,73))),
    "spillway": ((1, 4, 6, 10, 28), 2,
                 ((96,143,132), (201,195,139), (177,179,130), (156,142,106), (101,95,74))),
}


def underlay(zone="terrace"):
    recipe = tomllib.loads((P / f'terrain/{zone}.terrain.toml').read_text())
    height = recipe['height']
    lo, hi = height['range']
    size = (512, 512)
    with Image.open(P / height['image']) as source:
        h = lo + (hi-lo) * np.asarray(source.convert('F').resize(size)) / 65535
    with Image.open(P / recipe['colour_map']['image']) as source:
        tint = source.convert('RGB').resize(size).filter(ImageFilter.GaussianBlur(3))

    # Each tint follows an elevation band. Retain broad changes in vegetation
    # but omit individual tufts and gravel from the surveyor's ink.
    stops, spacing, colours = SURVEYS[zone]
    shade = np.stack([np.interp(h, stops, channel) for channel in zip(*colours)], axis=-1)
    dy, dx = np.gradient(h)
    grade = np.hypot(dx,dy)
    shade = .81*shade + .19*np.asarray(tint)
    shade *= np.clip(1-.26*dx-.18*dy, .72, 1.21)[...,None]
    # Trace contours at a fixed interval for each survey. Let steep contours merge into
    # the hill shading where multiple lines would fall within two pixels.
    distance = abs((h+spacing/2) % spacing-spacing/2) / np.maximum(.01, grade)
    ink = np.exp(-np.square(distance/.72)) * np.clip(grade*12,0,1)
    shade *= 1-.21*ink[...,None]
    paper = Image.fromarray(np.uint8(np.clip(shade,0,255)))

    # The stock pond grids have wavy banks. Follow their actual outer rows
    # and columns instead of using the larger visibility radius.
    draw = ImageDraw.Draw(paper)
    scale = 511 / ((recipe['samples_per_side']-1)*recipe['cell_size'])
    for water in recipe['water']:
        rows, cols = water['rows'], water['columns']
        grid = np.array([v['position'] for v in water['vertices']]).reshape(rows,cols,3)
        rim = np.concatenate((grid[0], grid[1:,-1], grid[-1,-2::-1], grid[-2:0:-1,0]))
        edge = [(round(x*scale), round(z*scale)) for x, _, z in rim]
        if zone == "terrace":
            draw.polygon(edge, fill='#50898c', outline='#365858')
            continue
        # The wider pool grids extend under the banks. Trim to the
        # waterline, then pick out the shallow margin with a pale stroke.
        mask = Image.new("L", size)
        ImageDraw.Draw(mask).polygon(edge, fill=255)
        level = np.median(grid[:,:,1])
        wet = Image.fromarray(np.where(h < level, np.asarray(mask), 0).astype('uint8'))
        paper.paste('#426866', mask=wet.filter(ImageFilter.MaxFilter(3)))
        paper.paste('#a4c6af', mask=wet)
        paper.paste('#488689', mask=wet.filter(ImageFilter.MinFilter(5)))
    return paper
