"""Dry oat heads and blue-green tussocks that take root in the Bellglass gravel."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/reach'))
from meadow_plants import Plants
from shapes import Glb, PACKAGE, material, progressive

FOLDER = PACKAGE/'obj/decor/bellglass'
TEXTURE = 'obj/decor/bellglass/saltgrass.ktx2'


def atlas():
    colours = [((59,72,47),(177,170,106)), ((48,67,55),(139,169,125)),
               ((77,78,48),(210,183,107)), ((64,76,58),(159,175,125)),
               ((103,83,48),(225,188,117)), ((91,82,56),(214,198,154)),
               ((83,72,55),(191,157,108)), ((64,69,40),(162,146,76))]
    image = Image.new('RGB', (256,256))
    v,u = np.mgrid[0:1:128j, 0:1:64j]
    for slot, (root, tip) in enumerate(colours):
        fade = .18 + .67*(1-v) + .15*np.exp(-((u-.45)*14)**2)
        dye = np.array(root) + (np.array(tip)-root)*fade[...,None]
        image.paste(Image.fromarray(dye.astype('uint8')), (64*(slot%4),128*(slot//4)))
    image.save(FOLDER/'saltgrass.png')


def build():
    FOLDER.mkdir(parents=True,exist_ok=True)
    atlas()
    mesh = Plants()
    rng = np.random.default_rng(577)
    levels = []
    # Each refinement adds small satellite tussocks, keeping complete plants at distance.
    for phase, groups in enumerate((4, 4, 6)):
        for index in range(groups):
            angle = 2*pi*(index/groups + phase*.21)
            radius = (.32 + phase*.66)*rng.uniform(.65,1.15)
            x, z = radius*cos(angle), radius*sin(angle)*.62
            for n in range(6):
                a = angle + n*pi/3
                mesh.leaf(x,-.075,z,a,rng.uniform(.17,.38),rng.uniform(.020,.035),
                          rng.uniform(.24,.49),n%4)
            a = angle + .5
            h = rng.uniform(.42,.69)
            mesh.leaf(x,-.06,z,a,.12,.013,h,7)
            for n in range(5):
                h0 = h-.17+n*.026
                along = .12*(h0+.06)/h
                mesh.leaf(x+along*cos(a),h0,z+along*sin(a),a+(-1)**n,
                          .085,.018,.070,4+(n%3))
        levels.append((len(mesh.positions),len(mesh.indices)))
    glb = Glb()
    material(glb,TEXTURE)
    primitive = mesh.primitive(glb)
    primitive['extensions'] = {'CS_progressive_mesh':progressive(glb,levels)}
    glb.doc['extensionsUsed'].extend(('CS_shape','CS_progressive_mesh'))
    glb.doc.update(nodes=[{'children':[1],'extensions':{'CS_shape':{}}},{'mesh':0}],
                   meshes=[{'primitives':[primitive]}],scenes=[{'nodes':[0]}],scene=0)
    glb.write(FOLDER/'oat-tussocks.glb')


if __name__ == '__main__':
    build()
