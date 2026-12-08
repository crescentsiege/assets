"""Paint local journal maps from the hosted terrain survey and placed buildings."""
from pathlib import Path
import math
import tomllib

import numpy as np
from PIL import Image, ImageDraw

PACKAGE = Path(__file__).resolve().parents[2] / "package"


def build(zone_name="embercut"):
    terrain = tomllib.loads((PACKAGE / f"terrain/{zone_name}.terrain.toml").read_text())
    width = (terrain["samples_per_side"] - 1) * terrain["cell_size"]
    height = terrain["height"]
    elevation = Image.open(PACKAGE / height["image"]).convert("F").resize((512, 512), Image.Resampling.BILINEAR)
    dz, dx = np.gradient(np.asarray(elevation) * (height["range"][1] - height["range"][0]) / 65535)
    underlay = Image.open(PACKAGE / terrain["colour_map"]["image"]).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    rgb = np.asarray(underlay) * np.clip(1 - dx - dz, .72, 1.23)[:, :, None]
    image = Image.fromarray(rgb.clip(0, 255).astype("uint8"))
    pen = ImageDraw.Draw(image)
    zone = tomllib.loads((PACKAGE / f"zones/{zone_name}.zone.toml").read_text())
    for obj in zone["objects"]:
        if not obj["shape"].startswith(f"obj/blocking/{zone_name}/"):
            continue
        x, _, z = obj["position"]
        angle = 2 * math.atan2(obj["rotation"][1], obj["rotation"][3])
        sx, _, sz = obj["scale"]
        points = []
        for u, v in [(-2,-1.5),(2,-1.5),(2,1.5),(-2,1.5)]:
            xx = x + sx*u*math.cos(angle) + sz*v*math.sin(angle)
            zz = z - sx*u*math.sin(angle) + sz*v*math.cos(angle)
            points.append((xx*512/width, zz*512/width))
        pen.polygon(points, fill="#64747c" if zone_name == "stillmere" else "#814c39", outline="#e4c994")
    image.save(PACKAGE / f"ui/reach/{zone_name}-map.png")


if __name__ == "__main__":
    for zone_name in ("embercut", "stillmere", "spillway"):
        build(zone_name)
