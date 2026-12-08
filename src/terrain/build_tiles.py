"""Bake twelve periodic terrain paintings and build optional viewer swatches."""
import argparse
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assetlib import Glb, Mesh, PACKAGE, material

ASSET_DIR = "terrain/tiles"
SIZE = 256
PAINTED = ("meadow-grass", "lake-grass", "packed-dirt", "root-dirt",
         "pale-road", "moss-road", "slate-rock", "scree-rock",
         "forest-floor", "lake-sand", "wet-mud", "upland-grass")

TILES = (*PAINTED, "snow-edge")

def join_edges(pixels):
    """Quilt overlapping ends on a low-error path through the painted strokes."""
    height, width, _ = pixels.shape
    overlap = width - SIZE
    first, last = pixels[:, :overlap], pixels[:, SIZE:]
    cost = ((first - last)**2).mean(axis=2)
    cost[:, :3] = cost[:, -3:] = 1e9
    total = cost[0].copy()
    parent = np.zeros((height, overlap), dtype=int)
    columns = np.arange(overlap)
    for y in range(1, height):
        padded = np.pad(total, 1, constant_values=1e12)
        choices = np.stack([padded[i:i+overlap] for i in range(3)])
        parent[y] = columns + choices.argmin(axis=0) - 1
        total = cost[y] + choices.min(axis=0)
    seam = np.empty(height, dtype=int)
    seam[-1] = total.argmin()
    for y in range(height-1, 0, -1):
        seam[y-1] = parent[y, seam[y]]
    weight = np.clip((columns - seam[:, None] + 2) / 4, 0, 1)[:, :, None]
    out = pixels[:, :SIZE].copy()
    out[:, :overlap] = first * weight + last * (1 - weight)
    return out


def bake():
    source = Image.open(Path(__file__).with_name("study.png")).convert("RGB")
    for index, name in enumerate(PAINTED):
        x, y = index % 4, index // 4
        box = (x*source.width//4+2, y*source.height//3+2,
               (x+1)*source.width//4-2, (y+1)*source.height//3-2)
        cell = source.crop(box).resize((304, 304), Image.Resampling.LANCZOS)
        pixels = join_edges(np.asarray(cell, dtype=float))
        pixels = join_edges(pixels.transpose(1, 0, 2)).transpose(1, 0, 2)
        pixels = np.roll(pixels, (89, 117), axis=(0, 1))
        pixels[:, 0] = pixels[:, -1] = (pixels[:, 0] + pixels[:, -1])/2
        pixels[0] = pixels[-1] = (pixels[0] + pixels[-1])/2
        Image.fromarray(np.rint(pixels).astype(np.uint8)).save(PACKAGE / ASSET_DIR / f"{name}.png")

    # Wind leaves exposed slate ridges amid pale deposits in the hollows.
    slate = np.asarray(Image.open(PACKAGE / ASSET_DIR / "slate-rock.png"), dtype=float)
    sand = np.asarray(Image.open(PACKAGE / ASSET_DIR / "lake-sand.png"), dtype=float)
    cover = np.clip((sand.mean(axis=2) - .35*slate.mean(axis=2) - 69)/28, 0, 1)[:, :, None]
    snow = np.clip(150 + .36*sand + .14*slate + np.array([0, 5, 14]), 0, 255)
    Image.fromarray(np.rint(slate*(1-cover)+snow*cover).astype(np.uint8)).save(
        PACKAGE / ASSET_DIR / "snow-edge.png")


def preview(folder):
    # Preview the actual package tile sources on repeating swatches in cs-viewer.
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "package.toml").write_text('name = "crescent.tile-review"\nversion = "0.1.0"\n')
    for name in TILES:
        image = Path(ASSET_DIR) / f"{name}.png"
        target = folder / image
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PACKAGE / image, target)
        glb = Glb()
        mesh = Mesh()
        for point, uv in zip(((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)),
                             ((0, 2), (2, 2), (2, 0), (0, 0))):
            mesh.vertex(point, (0, 0, 1), uv)
        mesh.indices.extend((0, 1, 2, 0, 2, 3))
        material(glb, str(image.with_suffix(".ktx2")))
        glb.doc.update(nodes=[{"mesh": 0}], scenes=[{"nodes": [0]}], scene=0,
                       meshes=[{"primitives": [mesh.primitive(glb)]}])
        glb.write(folder / "swatches" / f"{name}.glb")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="write a temporary viewer package of repeating swatches")
    args = parser.parse_args()
    if args.preview:
        preview(args.preview)
    else:
        bake()


if __name__ == "__main__":
    main()
