"""Assemble the release zone from the area placements and soundscape."""
from pathlib import Path
from math import sin,cos,radians
import shutil,sys,tomllib
from PIL import Image
from landscape import ground
from verges import dress
from canopy import dress as dress_trees
from shallows import dress as dress_shore
from yards import dress as dress_yards
from cover import build as build_cover
from escarpment import dress as dress_slopes
from wayside import dress as dress_paths
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from assetlib import PACKAGE
from zones.boundaries import wall
from zones.hunting import place_markers
from zones.waygates import with_waygates

def write(path,text):
    target=PACKAGE/path
    target.parent.mkdir(exist_ok=True,parents=True)
    target.write_text(text)
def build():
    rows=['terrain = "terrain/reach.csterrain"','ray_top = 48.0','[grid]','sub_cell_size = 2.0','sub_cells_per_cell = 8']
    rows.append(wall(1024, 15))
    for area in sorted((HERE/"areas").glob("*.toml")):
        for item in tomllib.loads(area.read_text()).get("place",[]):
            for x,z,angle,scale in item["instances"]:
                half=radians(angle)/2
                rows.extend(('', '[[objects]]',f'shape = "{item["shape"]}"',
                             f'position = [{x}, {ground(x,z):.5f}, {z}]',
                             f'rotation = [0.0,{sin(half):.8f},0.0,{cos(half):.8f}]',
                             f'scale = [{scale},{scale},{scale}]'))
    place_markers("reach", ground, rows)
    dress(rows, ground)
    build_cover(rows)
    dress_slopes(rows)
    dress_paths(rows)
    dress_trees(rows)
    dress_yards(rows)
    dress_shore(rows)
    if (HERE/"sound-areas.toml").exists(): rows.append((HERE/"sound-areas.toml").read_text().rstrip())
    write("zones/reach.zone.toml",with_waygates('reach', "\n".join(rows)))
    write("environment/reach.csenv",(HERE/"reach.csenv").read_text())
    Image.new("RGBA",(64,64),(255,255,255,0)).save(PACKAGE/"environment/clear.png")
if __name__=="__main__": build()
