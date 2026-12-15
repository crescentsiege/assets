"""Ground shade under the standing scenery, independent of sun position."""
from functools import cache
from pathlib import Path
import sys
import tomllib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from assetlib import PACKAGE
sys.path.insert(0, str(PACKAGE.parent / "tools"))
from measure_quality import GLB

# Rasterise the same static silhouettes at three heights above the soil.
# The small near-contact field sits inside the broader, cooler canopy shade.
BANDS = ((.56, .33, .56), (2.4, .78, .32), (12., 1.1, .28))


def resolution(extent):
    # Maintain at least one raster sample per light-map sample.
    # Wide fields use coarser cells and can use a smaller intermediate.
    return 8 if extent <= 256 else 4 if extent <= 512 else 3


@cache
def triangles(path):
    model = GLB(PACKAGE / path)
    root = model.doc["nodes"][0]
    faces = []
    for index in root["children"]:
        node = model.doc["nodes"][index]
        assert "mesh" in node and set(node) <= {"name", "mesh"}
        for primitive in model.doc["meshes"][node["mesh"]]["primitives"]:
            pos = np.asarray(model.array(primitive["attributes"]["POSITION"]))
            indices = np.asarray(model.array(primitive["indices"])).reshape(-1, 3)
            faces.append(pos[indices])
    return np.concatenate(faces)


@cache
def shade(zone, extent, ground):
    rate = resolution(extent)
    edge = (extent+16) * rate
    masks = [Image.new("L", (edge, edge)) for _ in BANDS]
    brushes = [ImageDraw.Draw(mask) for mask in masks]
    places = tomllib.loads((PACKAGE / f"zones/{zone}.zone.toml").read_text())
    for item in sorted(places["objects"], key=lambda r: "/wayside/" not in r["shape"]):
        cx, cy, cz = item["position"]
        if max(cx, cz) > extent + 12:
            continue
        _, y, _, w = item["rotation"]
        c, s = 1 - 2*y*y, 2*y*w
        v = triangles(item["shape"]) * item.get("scale", (1,1,1))
        x = cx + c*v[..., 0] + s*v[..., 2]
        z = cz - s*v[..., 0] + c*v[..., 2]
        projected = np.stack((x, z), axis=2)
        height = cy + v[..., 1].mean(axis=1) - ground(x.mean(axis=1), z.mean(axis=1))
        # Pad the field by 8 m on every side for the blur and guard texels.
        pixels = np.floor((projected+8)*rate).astype(int).reshape(-1, 6)
        # Gravel and scattered leaves let the road show through. Draw
        # these first so their small shadows never erase a nearby wall.
        opacity = 80 if "/wayside/" in item["shape"] else 255
        for (limit, _, _), brush in zip(BANDS, brushes, strict=True):
            for face in pixels[(height >= -.25) & (height < limit)]:
                brush.polygon(face.tolist(), fill=opacity)

    coverage = np.zeros((edge, edge))
    for (_, radius, strength), mask in zip(BANDS, masks, strict=True):
        blurred = mask.filter(ImageFilter.GaussianBlur(radius * rate))
        coverage += (1 - coverage)*strength*(np.asarray(blurred)/255)
    return coverage


def shelter(x, z, zone="reach", extent=128, ground=None):
    # Both terrain maps use world positions. Coincident guard texels must
    # sample identical shade regardless of the tile that owns them.
    out = np.zeros_like(x, dtype=float)
    local = (x < extent) & (z < extent)
    if not local.any():
        return out
    if ground is None:
        from landscape import ground
    image = shade(zone, extent, ground)
    rate = resolution(extent)
    a, b = [(v[local]+8)*rate-.5 for v in (x, z)]
    i, j = a.astype(int), b.astype(int)
    u, v = a-i, b-j
    out[local] = ((1-v)*((1-u)*image[j, i] + u*image[j, i+1]) +
                  v*((1-u)*image[j+1, i] + u*image[j+1, i+1]))
    return out
