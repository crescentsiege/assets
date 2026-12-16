"""A dial around the selected traveller's feet, bent to the terrain by HUD-060."""
from math import cos, sin, tau
from pathlib import Path
import sys

from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from assetlib import Glb, Mesh, PACKAGE, material


def dial():
    size = 256
    art = Image.new("RGBA",(size,size))
    brush = ImageDraw.Draw(art)
    for radius, width, colour in ((109, 12, "#081420c0"), (106, 6, "#ffd786"),
                                  (94, 3, "#81e5d7"), (88, 1, "#ffeabd99")):
        brush.ellipse((128-radius,128-radius,128+radius,128+radius), outline=colour, width=width)
    for i in range(16):
        a = tau*i/16
        def point(length,offset=0):
            return (128+length*cos(a)-offset*sin(a),128+length*sin(a)+offset*cos(a))
        if i%4 == 0:
            brush.polygon([point(124), point(103,17), point(75), point(103,-17)], "#091832", "#ffda8a", 3)
            brush.polygon([point(115), point(103,8), point(87), point(103,-8)], "#82f4e7")
        else:
            brush.line([point(94),point(115)], "#ffe9a9", 4)
    return art


def build():
    out = PACKAGE/"ui/twinlight"
    dial().save(out/"focus.png")
    shape = Glb()
    material(shape,"ui/twinlight/focus.ktx2")
    shape.doc["materials"][0]["extensions"]["CS_material"].update(
        blend={"src":"src_alpha","dst":"inv_src_alpha"}, depth_write=False,
        two_sided=True, lit=False, address="clamp")
    # A single part with four vertices gives a separate ground height at each corner.
    mesh = Mesh()
    for x,z in ((-1,1),(1,1),(1,-1),(-1,-1)):
        mesh.vertex((x*.5,0,z*.5),(0,1,0),((x+1)/2,(1-z)/2))
    mesh.indices = [0,1,2,0,2,3]
    shape.doc["extensionsUsed"].append("CS_shape")
    shape.doc.update(nodes=[{"children":[1],"extensions":{"CS_shape":{}}},{"mesh":0}],
                     meshes=[{"primitives":[mesh.primitive(shape)]}], scenes=[{"nodes":[0]}], scene=0)
    shape.write(out/"focus.glb")


if __name__ == "__main__":
    build()
