"""Paint local journal maps from the hosted terrain survey and placed buildings."""
from pathlib import Path
import math
import sys
import tomllib

from PIL import ImageDraw

PACKAGE = Path(__file__).resolve().parents[2] / "package"


sys.path.insert(0, str(PACKAGE.parent / "src"))
sys.path.insert(0, str(PACKAGE.parent / "src/sedge"))
from lettering import ink
from terrace.relief import underlay
from weir.paths import LOWER_TRACKS


def mark_crossings(image, zone, width):
    draw = ImageDraw.Draw(image)
    def point(x, z):
        return round(x*511/width), round(z*511/width)
    for route in LOWER_TRACKS:
        path = [point(x, z) for x, z in route]
        draw.line(path, fill="#584736", width=9, joint="curve")
        draw.line(path, fill="#efd69e", width=6, joint="curve")

    server = tomllib.loads((PACKAGE.parent / "src/zones/spillway.cszsrv").read_text())
    pilot = next(row for row in server["spawn"] if row["template"] == 213)
    x, _, z = pilot["position"]
    a, b = point(x, z)
    draw.ellipse((a-4,b-4,a+4,b+4),fill="#934f27",outline="#fff0bd")

    # Use each landing's current origin, including the surveyed river bends.
    for item in zone["objects"]:
        if not item["shape"].startswith("obj/blocking/landings/"):
            continue
        x, _, z = item["position"]
        a, b = point(x, z)
        landmark = Path(item["shape"]).stem
        if landmark in ("lamplight-span", "timber-hall"):
            draw.rectangle((a-8,b-20,a+8,b+20),fill="#dfba7a",outline="#533d2e",width=2)
            for offset in range(-16,17,4):
                draw.line((a-6,b+offset,a+6,b+offset),fill="#987347")
        elif landmark in ("reed-mill", "hoist", "shift-clock"):
            draw.ellipse((a-4,b-4,a+4,b+4),fill="#934f27",outline="#fff0bd")
    for pos, name in (((81,143),"PILOT"), ((61,359),"REED MILL"),
                      ((262,350),"HOIST"), ((364,362),"CLOCK")):
        ink(draw,pos,name,11,"#44382b","#e9dab8")
    draw.rectangle((5,5,506,506),outline="#756647",width=2)
    ink(draw,(17,451),"LOWER SPILLWAY",18,"#41382d","#e9daba")
    draw.line((20,484,20+round(20*511/width),484),fill="#ecd39a",width=5)
    draw.line((20,484,20+round(20*511/width),484),fill="#584b36",width=3)
    ink(draw,(20,488),"20 M",8,"#41382d","#e9daba")


def mark_country(image, zone_name, width):
    import country
    road = country.ROADS[zone_name]
    stops = {
        "embercut": [(45, 60, "WELL APRON"), (321, 188, "ASH SURVEY"),
                     (562, 426, "KILN ROAD"), (896, 823, "PASS WATCH")],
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
        # The live landing flag and nearby NPCs occupy the northwest
        # square when the minimap centres on the city.
        left = max(a+7, 64) if x < 100 else a+7
        ink(draw,(left,b-14),name,10,"#44382b","#e9dab8")
    draw.rectangle((5,5,506,506),outline="#756647",width=2)
    ink(draw,(17,451),zone_name,19,"#41382d","#e9daba")
    draw.line((20,484,20+round(200*511/width),484),fill="#584b36",width=3)
    ink(draw,(20,487),"200 M",8,"#41382d","#e9daba")


def build(zone_name="embercut"):
    terrain = tomllib.loads((PACKAGE / f"terrain/{zone_name}.terrain.toml").read_text())
    width = (terrain["samples_per_side"] - 1) * terrain["cell_size"]
    image = underlay(zone_name)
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
    if zone_name == "spillway":
        mark_crossings(image, zone, width)
    image.save(PACKAGE / f"ui/reach/{zone_name}-map.png")


if __name__ == "__main__":
    for zone_name in ("embercut", "stillmere", "spillway"):
        build(zone_name)
