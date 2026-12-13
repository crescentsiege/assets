"""Encode the relief, ground cover and far-colour records of the Reach."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from landscape import ground
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from assetlib import PACKAGE

from groundcover import far_colour
from transitions import make
from meadow import light_map

def build():
    data=PACKAGE/"terrain/data/reach"
    data.mkdir(parents=True,exist_ok=True)
    axis=np.arange(1025,dtype=float)
    x,z = np.meshgrid(axis,axis)
    heights=ground(x,z)
    Image.fromarray(np.rint(heights/32*65535).clip(0,65535).astype(np.uint16)).save(data/"height.png")
    textures,materials=make(PACKAGE,data,axis)
    Image.fromarray(far_colour(materials)).save(data/"far-colour.png")
    meadow = light_map()
    light = Image.new("RGBA", (4096,4096))
    light.paste(meadow, (0,0))
    light.save(data/"meadow-light.png")
    names=", ".join(f'"{t}"' for t in textures)
    (PACKAGE/"terrain/reach.terrain.toml").write_text(f'''samples_per_side = {len(axis)}
cell_size = 1.0
origin = [0.0, 0.0]
layer_blend = "over"
tile_image = "terrain/data/reach/cells.png"
tile_textures = [{names}]
[height]
image = "terrain/data/reach/height.png"
range = [0.0, 32.0]
[colour_map]
image = "terrain/data/reach/far-colour.png"
patches_per_record = 32
[light_map]
image = "terrain/data/reach/meadow-light.png"
texels_per_cell = 4
used_texels = 2
darkness = 1.0
''')

    water=PACKAGE/"environment/water"
    water.mkdir(parents=True,exist_ok=True)
    v,u=np.indices((256,256))*2*np.pi/256
    glints=np.maximum(0,np.sin(8*v+2*np.sin(3*u)+np.sin(2*v+u)))**9
    ripples=np.sin(4*u+3*v)*.5+.5
    rgba=np.stack((41+32*glints+8*ripples,88+40*glints+10*ripples,
                   103+40*glints+12*ripples,220+20*ripples),axis=2)
    Image.fromarray(rgba.astype(np.uint8)).save(water/"lake.png")
    from shallows import pond
    lines=pond(water)
    with (PACKAGE/"terrain/reach.terrain.toml").open("a") as f:f.write("\n".join(lines)+"\n")

if __name__=="__main__": build()
