"""Survey sheets for the ash terraces. The origin is the top left corner."""
from pathlib import Path
import tomllib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

P = Path(__file__).resolve().parents[2] / 'package'


def underlay():
    recipe = tomllib.loads((P / 'terrain/terrace.terrain.toml').read_text())
    height = recipe['height']
    lo, hi = height['range']
    size = (512, 512)
    with Image.open(P / height['image']) as source:
        h = lo + (hi-lo) * np.asarray(source.convert('F').resize(size)) / 65535
    with Image.open(P / recipe['colour_map']['image']) as source:
        tint = source.convert('RGB').resize(size).filter(ImageFilter.GaussianBlur(3))

    # Each tint follows an elevation band. Retain broad changes in vegetation
    # but omit individual tufts and gravel from the surveyor's ink.
    stops = (6, 12, 19, 28, 44)
    colours = ((102,155,144), (154,174,135), (217,197,148), (178,137,97), (94,76,68))
    shade = np.stack([np.interp(h, stops, channel) for channel in zip(*colours)], axis=-1)
    dy, dx = np.gradient(h)
    grade = np.hypot(dx,dy)
    shade = .81*shade + .19*np.asarray(tint)
    shade *= np.clip(1-.26*dx-.18*dy, .72, 1.21)[...,None]
    # One pencil line every five metres. Let steep contours merge into
    # the hill shading where multiple lines would fall within two pixels.
    distance = abs((h+2.5) % 5-2.5) / np.maximum(.01, grade)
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
        draw.polygon([(round(x*scale), round(z*scale)) for x, _, z in rim],
                     fill='#50898c', outline='#365858')
    return paper
