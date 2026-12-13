"""Paint local journal maps from the hosted terrain survey and placed buildings."""
from pathlib import Path
import math
import sys
import tomllib

import numpy as np
from PIL import Image, ImageDraw

PACKAGE = Path(__file__).resolve().parents[2] / "package"


def mark_country(image, zone_name, width):
    import country
    sys.path.insert(0, str(PACKAGE.parent / "src/sedge"))
    from lettering import ink
    road = country.ROADS[zone_name]
    stops = {
        "embercut": [(45, 60, "WELL APRON"), (321, 188, "ASH SURVEY"),
                     (565, 428, "KILN ROAD"), (896, 823, "PASS WATCH")],
        "stillmere": [(40, 87, "LISTENING QUAY"), (318, 219, "WILLOW ROAD"),
                      (518, 492, "REED FERRY"), (864, 814, "LAST POOL")],
    }
    draw = ImageDraw.Draw(image)
    def point(x, z):
        return round(511*x/width), round(511*z/width)
    path = [point(x,z) for x,z in road]
    draw.line(path, fill="#694932", width=4, joint="curve")
    draw.line(path, fill="#ecd39a", width=2, joint="curve")
    for x,z,name in stops[zone_name]:
        a,b = point(x,z)
        draw.ellipse((a-3,b-3,a+3,b+3),fill="#934f27",outline="#fff0bd")
        ink(draw,(a+6,b-10),name,9,"#44382b","#e9dab8")
    draw.rectangle((5,5,506,506),outline="#756647",width=2)
    ink(draw,(17,451),zone_name,19,"#41382d","#e9daba")
    draw.line((20,484,20+round(200*511/width),484),fill="#584b36",width=3)
    ink(draw,(20,487),"200 M",8,"#41382d","#e9daba")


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
        if not obj["shape"].startswith((f"obj/blocking/{zone_name}/", f"obj/blocking/{zone_name}-streets/")):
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
    if width > 192 and zone_name in ("embercut", "stillmere"):
        mark_country(image, zone_name, width)
    image.save(PACKAGE / f"ui/reach/{zone_name}-map.png")


if __name__ == "__main__":
    for zone_name in ("embercut", "stillmere", "spillway"):
        build(zone_name)
