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
def orchards(rows):
    """Keep space for the trees already on the bends and reserve room for their crowns."""
    import numpy as np
    from zones.roadside import plant
    from copse import LOGS, STORES, ROCKS, BRAMBLES
    from banks import MEADOW
    from woodlot import BEECH, COPSE
    from wayside import GRAVEL
    sys.path.insert(0,str(HERE.parents[1]/"tools"))
    # The final walk mask is derived from the completed scene in walk.py.
    # Start with clearances around the existing trunks and stone piles.
    clear=np.ones((1024,1024),bool)
    for obj in tomllib.loads("\n".join(rows))["objects"]:
        x,_,z=map(round,obj["position"])
        if max(x,z)>128 and "/blocking/" in obj["shape"]:
            clear[z-3:z+4,x-3:x+4]=False
    plant("reach",rows,clear,ground,{
        "goods":("blocking/copse",tuple(STORES)),
        "spoil":("blocking/copse",tuple(ROCKS)),
        "tree":("blocking/woodlot",tuple(BEECH)+tuple(COPSE)),
        "log":("blocking/copse",tuple(LOGS)),
        "brush":("decor/thickets",tuple(BRAMBLES)),
        "herbs":("decor/banks",tuple(MEADOW)),
        "chips":("decor/wayside",GRAVEL),
    })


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
    orchards(rows)
    # Fill gaps against the final woodlots without displacing any of
    # the original canopies, root groups or roadside stock.
    from cover import field
    field(rows,seed=27582,count=55)
    if (HERE/"sound-areas.toml").exists(): rows.append((HERE/"sound-areas.toml").read_text().rstrip())
    write("zones/reach.zone.toml",with_waygates('reach', "\n".join(rows)))
    write("environment/reach.csenv",(HERE/"reach.csenv").read_text())
    Image.new("RGBA",(64,64),(255,255,255,0)).save(PACKAGE/"environment/clear.png")
if __name__=="__main__": build()
