"""Place signed travel arches using the server trigger as the source of position."""
from functools import cache
import math
from pathlib import Path
import tomllib

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "package"


def read(path):
    return tomllib.loads(path.read_text())


@cache
def zone_rows():
    return {row["id"]: row for row in read(ROOT / "src/tables/zones.toml")["row"]}


def gate_model(warp):
    name = Path(zone_rows()[warp["to_zone"]]["server"]).stem
    nation = tuple(warp.get("nations", []))
    suffix = {(): "", (1,): "-accord", (2,): "-dominion"}[nation]
    return name + suffix


@cache
def surface(zone):
    terrain = read(P / f"terrain/{zone}.terrain.toml")
    lo, hi = terrain["height"]["range"]
    with Image.open(P / terrain["height"]["image"]) as im:
        heights = lo + np.asarray(im, dtype=float) * ((hi-lo)/65535)
    return terrain["cell_size"], heights


def ground(zone, x, z):
    cell, heights = surface(zone)
    i, j = int(x/cell), int(z/cell)
    u, v = x/cell-i, z/cell-j
    a, b = heights[j, i:i+2]
    c, d = heights[j+1, i:i+2]
    if (i+j) % 2 == 0:
        y = a+(b-a)*u+(d-b)*v if u >= v else a+(d-c)*u+(c-a)*v
    else:
        y = a+(b-a)*u+(c-a)*v if u+v <= 1 else d+(c-d)*(1-u)+(b-d)*(1-v)
    return round(float(y), 5)


def gates(zone):
    angles = read(ROOT / "src/zones/gate-facings.toml")[zone]
    warps = read(ROOT / f"src/zones/{zone}.cszsrv")["warp"]
    if {int(k) for k in angles} != {w["id"] for w in warps}:
        raise ValueError(f"{zone}: provide one approach bearing per warp")
    for warp in warps:
        x, z, _ = warp["trigger"]["circle"]
        yield warp, x, z, math.radians(angles[str(warp["id"])])


def with_waygates(zone, existing):
    rows = []
    first = len(tomllib.loads(existing).get("objects", []))
    for index, (warp, x, z, angle) in enumerate(gates(zone), start=first):
        y = ground(zone, x, z)
        rows += ["", "[[objects]]", f'shape = "obj/blocking/waygates/{gate_model(warp)}.glb"',
                 f"position = [{x}, {y}, {z}]",
                 f"rotation = [0, {math.sin(angle/2):.8f}, 0, {math.cos(angle/2):.8f}]",
                 "", "[[object_effects]]", f"object = {index}",
                 'effect = "fx/travel/threshold.cseffect"', "offset = [0, 1.65, 0]",
                 "", "[[lights]]", f"position = [{x}, {y+2.35:.5f}, {z}]",
                 "diffuse = [0.25, 0.85, 0.80, 1]", "range = 4.0", "attenuation = [1, 0.4, 0.30]"]
    return existing + "\n" + "\n".join(rows) + "\n"


def block_piers(mask, zone, origin, cell):
    """Rasterise the two post footings, preserving the passage between them."""
    for _, x, z, angle in gates(zone):
        sine, cosine = math.sin(angle), math.cos(angle)
        for side in (-1, 1):
            cx, cz = x+side*1.65*cosine, z-side*1.65*sine
            i, j = int((cx-origin[0])/cell), int((cz-origin[1])/cell)
            for row in range(max(0,j-1), min(mask.shape[0],j+2)):
                for col in range(max(0,i-1), min(mask.shape[1],i+2)):
                    dx, dz = origin[0]+(col+.5)*cell-cx, origin[1]+(row+.5)*cell-cz
                    if abs(dx*cosine-dz*sine) <= .62 and abs(dx*sine+dz*cosine) <= .68:
                        mask[row,col] = 0
