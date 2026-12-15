"""Low meadow, stone ribbons and strand lines under the Bellwater road."""
from math import cos, sin, pi
from meadow_plants import Plants, TEXTURE
from shapes import ATLAS, STONE, Glb, PACKAGE, Surface, material, progressive


def small_shape(name, mesh, stages, texture=ATLAS, group="banks"):
    levels = [(len(mesh.positions),len(mesh.indices)) for _ in stages]
    glb = Glb()
    material(glb,texture)
    primitive = mesh.primitive(glb)
    if len(mesh.indices)>900:
        primitive["extensions"] = {"CS_progressive_mesh":progressive(glb,levels)}
        glb.doc["extensionsUsed"].append("CS_progressive_mesh")
    glb.doc["extensionsUsed"].append("CS_shape")
    glb.doc.update(nodes=[{"children":[1],"extensions":{"CS_shape":{}}},{"mesh":0}],
                   meshes=[{"primitives":[primitive]}],scenes=[{"nodes":[0]}],scene=0)
    glb.write(PACKAGE/f"obj/decor/{group}/{name}.glb")


# Growth habit, blade length and width, then groups of stems (x,z,height,number).
MEADOW = {
    "pearl-buttons": ("clover",.22,.039,[(-.45,.1,.25,5),(.2,0,.34,9),(.6,-.5,.19,4)]),
    "brook-aster": ("daisy",.33,.023,[(-.8,0,.42,5),(-.22,.1,.65,7),(.34,.13,.49,4),(.78,-.05,.24,4)]),
    "sun-cups": ("cup",.35,.056,[(0,0,.7,8),(.6,-.4,.36,4),(-.55,-.23,.31,3)]),
    "spear-dock": ("spike",.42,.085,[(0,0,.95,4),(.55,-.1,.55,3)]),
    "field-oats": ("grain",.38,.018,[(-.51,.12,.71,8),(.13,-.14,.9,10),(.65,.1,.8,6)]),
    "amber-rim": ("cup",.21,.036,[(-.81,-.17,.33,4),(-.38,.25,.38,3),(.07,.37,.41,5),(.48,.1,.34,3),(.69,-.34,.27,4)]),
    "crown-fern": ("fern",.61,.052,[(0,0,.77,9)]),
    "hare-foot": ("clover",.29,.042,[(-.5,0,.44,9),(.5,0,.45,9)]),
    "broom-grass": ("grain",.25,.025,[(-.33,.3,.6,6),(.1,0,1.04,12)]),
    "white-spray": ("daisy",.24,.03,[(-.24,.14,.73,9),(.38,.1,.37,6),(.79,.34,.22,3),(.73,-.33,.17,4)]),
    "ditch-fern": ("fern",.4,.04,[(-.69,-.14,.34,6),(-.24,.12,.63,7),(.48,-.19,.47,5)]),
    "bee-balm": ("spike",.31,.054,[(-.5,0,.65,6),(.1,.4,.46,4),(.49,-.14,.74,6)]),
}
REEDS = {
    "velvet-rush": ("rush",.34,.026,[(-.26,0,1.34,9),(.57,-.12,.78,6)]),
    "water-flags": ("cup",.56,.059,[(-.51,0,.74,6),(.1,.09,1.05,5),(.67,0,.9,5)]),
    "sickle-reed": ("blade",.71,.032,[(0,0,1.4,12)]),
    "fan-sedge": ("blade",.61,.038,[(-.75,.09,.71,5),(-.11,0,.91,7),(.54,-.17,.61,6),(.88,0,.42,4)]),
    "round-rush": ("rush",.5,.022,[(-.5,0,1.12,6),(0,.1,1.72,6),(.47,-.1,1.42,4)]),
    "ochre-panicle": ("grain",.53,.023,[(-.56,0,1.4,7),(.1,.2,1.11,8),(.61,-.1,.71,6)]),
    "wet-dock": ("spike",.6,.079,[(0,0,1.1,5),(.58,-.1,.8,5),(-.47,0,.7,3)]),
    "ferry-lily": ("daisy",.29,.05,[(-.5,0,.45,9),(.26,.03,.53,8)]),
}


def plants(m, habit, spread, width, groups):
    # Keep every other stem at distance. Restore the rest in two steps,
    # cutting only between complete stems with their flowers and leaves.
    halfway = sum(n//2 for x,z,h,n in groups)//2
    extra = 0
    for phase in (0,1):
        for x,z,height,count in groups:
            for i in range(phase,count,2):
                if phase:
                    if extra == halfway and extra:
                        yield
                    extra += 1
                a = i*2.4+z*3
                h = height*(.83+.17*sin(i*4.1))
                reach = spread*(.9+.27*cos(i*3.6))
                dx,dz = cos(a),sin(a)
                u,v = x+.17*dx,z+.17*dz
                for k in (-1,0,1):
                    m.leaf(u,-.09,v,a+k*.68,reach,width,h*(.6+.17*k),k+1)
                if habit == "blade":
                    m.leaf(u,-.12,v,a,reach*.58,width,h+.2,1)
                    continue
                length = reach if habit == "fern" else reach*.38
                m.leaf(u,-.06,v,a,length,.011,h+.06,7)
                sx,sz = u+length*dx,v+length*dz
                if habit in ("clover","daisy"):
                    m.head(sx,h,sz,a,habit=="clover")
                elif habit == "cup":
                    for k in range(5):
                        m.leaf(sx,h,sz,a+k*2*pi/5,.081,.032,.061,6)
                elif habit == "rush":
                    m.loft([(h-.08,sx,sz,.023,.023),(h+.12,sx,sz,.029,.029),
                            (h+.16,sx,sz,.007,.007)],5,5)
                elif habit == "spike":
                    for k in range(7):
                        m.leaf(sx,h-.015*k,sz,a+k*2.4,.025+.006*k,.024,.07,5)
                else:
                    for k in range(1,6):
                        f = k*.16 if habit=="fern" else .6+.07*k
                        for side in (-1,1):
                            m.leaf(u+dx*length*f,h*f,v+dz*length*f,a+side*1.31,
                                   (.21-.019*k) if habit=="fern" else .044,
                                   .028 if habit=="fern" else .012,.05,2 if habit=="fern" else 4)
        yield


# Each pebble has a broad buried foot, a broken shoulder and an offset top.
# Plan and section are separate so a flake isn't just a scaled round boulder.
STONES = {
    "split-flake": [(-.29,0,.56,.32,.29,5),(.48,.11,.28,.28,.24,5),(.73,-.27,.17,.11,.13,4)],
    "ferry-shingle": [(-.79,0,.24,.31,.17,7),(-.32,.04,.31,.39,.21,6),(.19,-.1,.32,.51,.24,7),(.68,.1,.22,.29,.13,6)],
    "twin-caps": [(-.35,0,.41,.4,.39,7),(.28,.11,.31,.37,.32,8),(.05,-.31,.18,.14,.16,6)],
    "slate-step": [(0,0,.72,.33,.21,5),(.02,.32,.54,.28,.34,4),(-.31,-.38,.42,.22,.11,5)],
    "broken-toe": [(-.12,.05,.32,.46,.42,5),(.29,.06,.21,.27,.28,6),(.63,.13,.14,.19,.2,5),(.87,-.12,.1,.12,.13,5)],
    "stepping-fan": [(-.54,-.27,.31,.23,.17,6),(-.31,.18,.25,.23,.21,5),(.13,.41,.21,.2,.22,6),(.47,.12,.27,.21,.16,5),(.69,-.2,.19,.17,.13,5)],
    "buried-fin": [(0,0,.74,.19,.42,4),(.32,.26,.51,.16,.31,5),(-.5,-.24,.37,.21,.19,5)],
    "vein-chips": [(-.7,0,.16,.13,.22,5),(-.32,.11,.26,.16,.13,4),(.25,0,.44,.27,.32,6),(.54,-.3,.13,.16,.11,5),(.9,.1,.17,.27,.2,4)],
    "low-crown": [(0,0,.44,.56,.4,8),(.41,.37,.24,.31,.25,5),(-.37,.34,.29,.22,.22,6),(.5,-.34,.23,.23,.14,6),(-.44,-.32,.23,.22,.25,5)],
}


def stones(m, group):
    for i,(x,z,w,d,h,n) in enumerate(group):
        m.loft([(-.17,x,z,w*.89,d*.9),(.23*h,x,z,w,d),
                (.79*h,x-.09*w,z+.04*d,.86*w,.81*d),
                (h,x+w*.26*cos(i*3),z-.17*d,.43*w,.44*d)],n,STONE)
    yield


def build():
    for name, layout in (MEADOW | REEDS).items():
        m = Plants()
        small_shape(name,m,plants(m,*layout),TEXTURE)
    for name, group in STONES.items():
        m = Surface()
        small_shape(name,m,stones(m,group))


if __name__ == "__main__":
    build()
