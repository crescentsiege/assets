"""Small shoals of wet river stones exposed by the drawdown."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'charter'))
import numpy as np
from PIL import Image
from craft import FullSheet, folder
from assetlib import Glb, material


def build():
    dest = folder('obj/decor/spillway')
    y, x = np.mgrid[0:1:128j, 0:1:128j]
    rng = np.random.default_rng(641)
    light = .72 + .31*(1-y) + .09*np.cos(2*np.pi*x)
    colour = light[..., None]*[75, 86, 86]
    # A broken sky reflection follows the shoulder above the dark wet tideline.
    lip = .29 + .06*np.cos(2*np.pi*x) + .019*np.sin(6*np.pi*x)
    shine = np.exp(-((y-lip)/.029)**2)*(.46+.54*np.cos(3*np.pi*x)**2)
    colour += shine[..., None]*[47, 55, 54] + rng.normal(0, 1.8, y.shape)[..., None]
    Image.fromarray(np.uint8(np.clip(colour, 0, 255))).save(dest/'wet-slate.png')

    mesh = FullSheet()
    # Asymmetric crowns and flat undersides. The low stones clear walking feet.
    for cx, cz, r, h in [(-.53,.13,.54,.27),(.32,-.16,.63,.34),
                         (.82,.39,.29,.17),(-.12,.53,.35,.19),(-.86,-.39,.21,.12)]:
        mesh.loft([(-.19,cx,cz,r*.79,r*.56),(.045,cx,cz,r,r*.72),
                   (.76*h,cx+.07,cz-.03,r*.84,r*.57),
                   (h,cx+.11,cz-.02,r*.46,r*.34)], 7, 0)
    glb = Glb()
    material(glb,'obj/decor/spillway/wet-slate.ktx2')
    glb.doc['extensionsUsed'].append('CS_shape')
    glb.doc.update(nodes=[{'children':[1],'extensions':{'CS_shape':{}}},{'mesh':0}],
                   meshes=[{'primitives':[mesh.primitive(glb)]}],scenes=[{'nodes':[0]}],scene=0)
    glb.write(dest/'river-stones.glb')


if __name__ == "__main__":
    build()
