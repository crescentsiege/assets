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
    axis=np.arange(129,dtype=float)
    heights=np.array([[ground(x,z) for x in axis] for z in axis])
    Image.fromarray(np.rint(heights/32*65535).clip(0,65535).astype(np.uint16)).save(data/"height.png")
    textures,materials=make(PACKAGE,data,axis)
    Image.fromarray(far_colour(materials)).save(data/"far-colour.png")
    light_map().save(data/"meadow-light.png")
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
patches_per_record = 4
[light_map]
image = "terrain/data/reach/meadow-light.png"
texels_per_cell = 8
used_texels = 6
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
    lines=['','[[water]]','kind = "pond"','rows = 9','columns = 13',
           'texture = "environment/water/lake.ktx2"','centre = [88,1.34,24]',
           'radius = 33.0','ceiling = 1.35','ripple_limit = 0.0005','vertices = [']
    for j in range(9):
        for i in range(13):
            x,z=64+i*4,42-j*4.5
            lines.append(f'{{position=[{x},1.34,{z}],colour=4294967295,uv=[{i*.5},{j*.5}]}},')
    lines.append(']')
    with (PACKAGE/"terrain/reach.terrain.toml").open("a") as f:f.write("\n".join(lines)+"\n")

if __name__=="__main__": build()
