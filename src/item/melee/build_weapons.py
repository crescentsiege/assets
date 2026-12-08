"""Build the Accord's Crescent Blade and Moon Censer melee plugs."""
from math import cos, pi, sin
from pathlib import Path
import sys

from PIL import Image, ImageEnhance

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from assetlib import Glb, Mesh, PACKAGE, material

FOLDER = "item/melee"
OUT = PACKAGE / FOLDER


def paint_texture(name):
    source = Image.open(Path(__file__).with_name("study.png")).convert("RGB")
    w,h = source.size
    atlas = Image.new("RGB",(256,256))
    for i in range(4):
        x,y = i%2*w//2,i//2*h//2
        tile = source.crop((x+4,y+4,x+w//2-4,y+h//2-4)).resize((64,256),Image.Resampling.LANCZOS)
        if i==1 and name=="moon-censer":
            tile=ImageEnhance.Color(tile).enhance(.72)
        atlas.paste(tile,(i*64,0))
    atlas.save(OUT / f"{name}.png")


def collar(mesh, y, radius, band):
    mesh.rings([(y-.009,0,0,radius*.83,radius*.83),
                (y,0,0,radius,radius), (y+.011,0,0,radius*.91,radius*.91)],6,band)


def blade(mesh):
    # The recessed centre ridge and bright outer bevel have separate UV strips.
    mesh.rings([(-.162,0,0,.014,.014),(-.143,0,0,.034,.028),
                (-.118,0,0,.038,.029),(-.102,0,0,.020,.020)],8,(.25,.50))
    mesh.rings([(-.108,0,0,.021,.020),(-.074,0,0,.026,.023),
                (.023,0,0,.021,.019),(.060,0,0,.024,.022)],10,(0,.25))
    collar(mesh,.045,.033,(.25,.50))
    for sign in (-1,1):
        mesh.rings([(.041,sign*.031,0,.039,.018),(.060,sign*.064,0,.048,.019),
                    (.085,sign*.090,0,.036,.015),(.120,sign*.108,0,.017,.010),
                    (.146,sign*.102,0,.005,.005)],6,(.25,.50))
    mesh.rings([(.058,0,0,.037,.021),(.115,-.002,0,.051,.016),
                (.205,-.012,0,.041,.014),(.408,-.010,0,.042,.013),
                (.608,.012,0,.052,.012),(.752,.055,0,.061,.010),
                (.841,.102,0,.041,.007),(.934,.163,0,.002,.002)],6,(.50,.75))


def censer(mesh):
    mesh.rings([(-.144,0,0,.011,.013),(-.116,0,0,.039,.033),
                (-.077,0,0,.022,.022),(.121,0,0,.025,.022),
                (.153,0,0,.029,.025)],8,(0,.25))
    mesh.rings([(.135,0,0,.031,.031),(.168,0,0,.038,.035),
                (.199,0,0,.022,.022),(.370,0,0,.020,.020),
                (.42,0,0,.054,.054),(.455,0,0,.072,.072)],6,(.25,.50))
    # Floating enamel core inside four bowed silver ribs.
    mesh.rings([(.431,0,0,.045,.045),(.478,0,0,.063,.063),
                (.555,0,0,.078,.078),(.630,0,0,.056,.056),
                (.674,0,0,.035,.035)],8,(.75,1))
    for i in range(4):
        a=pi*i/2+pi/4
        mesh.rings([(y,cos(a)*r,sin(a)*r,w,w) for y,r,w in
                    ((.438,.041,.018),(.484,.093,.023),(.558,.122,.019),
                     (.622,.101,.015),(.679,.031,.016))],3,(.25,.50))
    mesh.rings([(.651,0,0,.037,.037),(.675,0,0,.061,.061),
                (.694,0,0,.039,.039),(.751,0,0,.010,.010)],6,(.25,.50))


def build(name, geometry, trail):
    mesh = Mesh()
    geometry(mesh)
    glb = Glb()
    texture = f"{FOLDER}/{name}.ktx2"
    material(glb, texture)
    glb.doc.update(nodes=[{"mesh": 0}], scenes=[{"nodes": [0]}], scene=0,
                   meshes=[{"primitives": [mesh.primitive(glb)]}])
    glb.write(OUT / f"{name}.glb")
    paint_texture(name)
    (OUT / f"{name}.csplug").write_text(f'''mesh = "{FOLDER}/{name}.glb"
joint = "hand_r"
offset = [-0.074, -0.024, -0.010]
rotation = [0.7071067812, 0.0, 0.0, 0.7071067812]

[material]
texture = "{texture}"
colour_op = "texture"

[trail]
steps = 8
point_a = {trail[0]}
point_b = {trail[1]}
colour = [175, 201, 243, 205]
''')


if __name__ == "__main__":
    build("crescent-blade", blade, (.205, .934))
    build("moon-censer", censer, (.42, .751))
