"""Draw the Bellwater minimap in the terrain's 0–128 m x/z frame."""
from pathlib import Path
import sys
import tomllib
import numpy as np
from PIL import Image, ImageDraw
from landscape import ROAD, TRAIL

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "package"


def build():
    folder = PACKAGE / "terrain/data/reach"
    ground = Image.open(folder / "far-colour.png").convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    heights = Image.open(folder / "height.png").convert("F").resize(ground.size, Image.Resampling.BILINEAR)
    relief = np.asarray(heights) * (32 / 65535)
    dz, dx = np.gradient(relief)
    colour = np.asarray(ground, dtype=float)
    colour *= np.clip(1 - 1.4 * dx - .9 * dz, .73, 1.23)[:,:,None]
    y, x = np.indices(relief.shape)/4
    pond = (x>=64) & (x<=112) & (y>=6) & (y<=42) & (relief<=1.34)
    colour[pond] = [58, 111, 123]
    chart = Image.fromarray(colour.clip(0,255).astype(np.uint8))
    pen = ImageDraw.Draw(chart)
    for line, width, ink in [(ROAD,9,"#9e9273"),(ROAD,6,"#d8ca9f"),(TRAIL,3,"#bbaa80")]:
        pen.line([(round(x*4),round(z*4)) for x,z in line], fill=ink, width=width, joint="curve")
    for obj in tomllib.loads((PACKAGE/"zones/reach.zone.toml").read_text())["objects"]:
        name=Path(obj["shape"]).stem
        if not ("cottage" in name or name in {"covered-well","dyers-stall","broken-stair","slate-cleft"}):
            continue
        x,_,z=obj["position"]
        _,s,_,c=obj["rotation"]
        points=[]
        for a,b in ((-2,-1.5),(2,-1.5),(2,1.5),(-2,1.5)):
            points.append((4*(x+(1-2*s*s)*a+2*s*c*b),4*(z-2*s*c*a+(1-2*s*s)*b)))
        pen.polygon(points, fill="#695f59", outline="#e3d1a2")
    dest=PACKAGE/"ui/reach"
    dest.mkdir(exist_ok=True)
    chart.save(dest/"bellwater-map.png")


if __name__ == "__main__":
    build()
