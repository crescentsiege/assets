"""Loft the ferry issue tools in plug-local space, with the grip at the origin."""
from importlib import import_module
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from assetlib import Glb, Mesh, PACKAGE, material

HIDE, ALLOY, EDGE, WOOD = [(i / 4 + .006, (i + 1) / 4 - .006) for i in range(4)]


def stock(mesh, low, high, radius, band):
    mesh.rings([(low, 0, 0, radius*.84, radius*.84),
                (low+.016, 0, 0, radius, radius),
                (high-.016, 0, 0, radius*.95, radius*.95),
                (high, 0, 0, radius*.80, radius*.80)], 7, band)


def eye(mesh, x, y, rx, ry, radius):
    """Open cast ring seen from either face."""
    start = len(mesh.positions)
    for i in range(13):
        a = 2*np.pi*i/12
        for j in range(5):
            b = 2*np.pi*j/4
            n = np.array([np.cos(a)*np.cos(b), np.sin(a)*np.cos(b), np.sin(b)])
            mesh.vertex((x+(rx+radius*np.cos(b))*np.cos(a),
                         y+(ry+radius*np.cos(b))*np.sin(a), radius*np.sin(b)),
                        n, (ALLOY[0]+(ALLOY[1]-ALLOY[0])*i/12, j/4))
    for i in range(12):
        for j in range(4):
            k = start+i*5+j
            mesh.indices.extend((k, k+5, k+6, k, k+6, k+1))


def atlas(path, colours):
    # Four charts: diagonally bound hide, burnished alloy, cutting edge or
    # translucent weight, and grain following the shaft or limb.
    y,x = np.mgrid[:256,:64]
    u,v = x/63,y/255
    scratches = np.sin(73*u+16*v)*np.sin(31*u-35*v)
    thread = (v*13+.7*u)%1
    layers = [
        .80+.12*np.cos(2*np.pi*thread)-.32*np.exp(-((thread-.1)/.055)**2)
        +.17*np.exp(-((thread-.20)/.065)**2),
        .90+.24*np.cos(2*np.pi*(u-.21))+.17*np.exp(-((u-.30)/.055)**2)+.047*scratches,
        .80+.43*np.abs(np.cos(2*np.pi*u))+.30*np.exp(-((u-.48)/.045)**2),
        .96+.11*np.cos(32*u+1.3*np.sin(7*v))+.065*np.sin(78*u+2*np.cos(9*v))
    ]
    rgb = [np.clip(value[...,None]*colour,0,255).astype('uint8')
           for value,colour in zip(layers,colours)]
    Image.fromarray(np.concatenate(rgb,axis=1)).save(path)


def build(name):
    tool = import_module(name.replace('-', '_'))
    group = 'bows' if tool.LEFT else 'melee'
    prefix = f'item/{group}/ferry/{name}'
    out = PACKAGE/prefix
    out.mkdir(parents=True,exist_ok=True)
    mesh = Mesh()
    trail = tool.sculpt(mesh)
    count = len(mesh.indices)//3
    if not 180 <= count <= 380:
        raise ValueError(f'{name}: {count} triangles')
    asset = f'{prefix}/{name}'
    glb = Glb()
    material(glb, asset+'.ktx2')
    glb.doc.update(nodes=[{'mesh':0}],scenes=[{'nodes':[0]}],scene=0,
                   meshes=[{'primitives':[mesh.primitive(glb)]}])
    glb.write(out/(name+'.glb'))
    atlas(out/(name+'.png'),tool.COLOURS)
    joint, dx = ('l', .012) if tool.LEFT else ('r', -.012)
    plug = (f'mesh = "{asset}.glb"\njoint = "hand_{joint}"\n'
            f'offset = [{dx}, -0.081, 0.016]\nrotation = [0.70710678, 0, 0, 0.70710678]\n'
            f'[material]\ntexture = "{asset}.ktx2"\ncolour_op = "texture"\n')
    if trail:
        plug += (f'[trail]\nsteps = 9\npoint_a = {trail[0]}\npoint_b = {trail[1]}\n'
                 'colour = [189, 215, 212, 192]\n')
    (out/(name+'.csplug')).write_text(plug)


if __name__ == '__main__':
    build(sys.argv[1])
