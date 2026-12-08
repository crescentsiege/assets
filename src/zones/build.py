"""Publish the authored server zones and encode their walk masks (SVD-020)."""
import shutil
import struct
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image

from waygates import block_piers

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src/zones"
DEST = ROOT / "package/zones"


def walk_grid(recipe, zone):
    with Image.open(ROOT / "src" / recipe["image"]) as image:
        if image.mode != "L":
            raise ValueError(f"{recipe['image']} must be an 8-bit greyscale image")
        columns, rows = image.size
        mask = (np.asarray(image) != 0).astype(np.uint8)
        if "bounds" in recipe:
            left, top, right, bottom = recipe["bounds"]
            mask[:top] = mask[bottom:] = 0
            mask[:, :left] = mask[:, right:] = 0
        if zone is not None:
            block_piers(mask, zone, recipe["origin"], recipe["cell"])
        cells = mask.tobytes()
    header = struct.pack("<3f3I", *recipe["origin"], recipe["cell"], columns, rows,
                         int(recipe["z_high_closed"]))
    # PKG-100 directory and sections are little-endian and eight-byte aligned.
    directory = struct.pack("<4sHHI4sII4sII", b"CSBW", 1, 0, 2,
                            b"HEAD", 40, len(header), b"CELL", 64, len(cells))
    return directory.ljust(40, b"\0") + header + cells + bytes(-len(cells) % 8)


def build():
    for source in sorted(SOURCE.glob("*.cszsrv")):
        server = tomllib.loads(source.read_text())
        recipe = tomllib.loads((ROOT / "src" / server["walk_grid"]).with_suffix(".walk.toml").read_text())
        (ROOT / "package" / server["walk_grid"]).write_bytes(walk_grid(recipe, source.stem if server.get("warp") else None))
        shutil.copyfile(source, DEST / source.name)


if __name__ == "__main__":
    build()
