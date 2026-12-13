"""Bellwater's transported goods, broken parapets, garden rails and rooflines."""
from math import cos, sin
from banks import small_shape
from shapes import BARK, CLOTH, LEAF, PLASTER, ROOF, STONE, WINDOW, WOOD, Surface, export
from tower import ATLAS_ID, RuinSurface
from village import BUILDING_ATLAS, VillageSurface, cottage, market

# Cuts in the rampart. The upper courses sit on the blocks drawn below them.
# (centre x, centre z, width, depth, bottom, height).
RUINS = {
    "key-course": [(-.5,0,1.03,1.2,-.21,.59),(.5,.04,.94,1.1,-.23,.71),(.5,.04,.67,.93,.48,.21)],
    "split-buttress": [(0,0,2.04,1.28,-.21,.46),(-.6,0,.79,1.04,.25,.47),(.31,.09,.88,.77,.25,.26)],
    "fallen-jamb": [(0,-.27,2.03,.61,-.17,.71),(-.52,.38,1.01,.57,-.19,.59),(.16,.42,.29,.44,-.2,.44)],
    "pier-foot": [(0,0,2.09,1.33,-.23,.53),(0,0,1.82,.96,.3,.21),(0,0,.99,.83,.51,.24)],
    "parapet-teeth": [(0,0,2.04,1.21,-.27,.56),(-.72,0,.56,1.1,.29,.35),(.71,0,.52,1.15,.29,.43)],
    "arch-stop": [(-.48,0,1,1.24,-.23,1.04),(.42,.26,.76,.82,-.22,.68),(.79,-.42,.44,.51,-.2,.46)],
    "cross-sill": [(0,0,.69,1.36,-.28,.92),(-.68,0,.63,.85,-.2,.68),(.67,0,.59,.88,-.28,.67)],
    "coping": [(0,0,1.61,.86,-.27,.65),(0,0,2.1,1.31,.38,.15),(0,0,1.96,1.15,.53,.12)],
    "arrow-slit": [(-.56,0,.87,1.2,-.22,.83),(.59,0,.81,1.22,-.18,.76),(0,-.44,.35,.35,-.19,.52)],
    "broken-stair": [(0,0,2.1,1.36,-.19,.37),(-.32,0,1.42,1.34,.18,.21),(-.69,0,.69,1.34,.39,.21)],
    "watch-drum": [(0,0,2.04,1.28,-.19,.55)],
    "ring-seat": [(-.33,0,1.34,1.2,-.28,.65),(.71,.14,.67,.97,-.22,.81)],
}


def masonry(m, name):
    for x,z,w,d,y,h in RUINS[name]:
        m.box(x,y,z,w,h,d,STONE)
    if name in ("watch-drum","ring-seat"):
        x = 0 if name=="watch-drum" else -.33
        m.loft([(.34,x,0,.6,.59),(.45,x,0,.6,.59),(.5,x,0,.47,.47),
                (.83,x,0,.43,.44)],10,STONE)
    yield
    for x,z,w,d,y,h in RUINS[name]:
        # Thin spalls on the exposed ends.
        for side in (-1,1):
            u,v = x+side*.31*w,z+side*.34*d
            m.loft([(y+h-.03,u,v,.12,.095),(y+h+.047,u+.02,v,.057,.07)],5,STONE)
    yield


LOADS = ("linen-bales","lamp-crate","twine-tubs","folded-bolts","dyers-jars",
         "slatted-case","stake-bundle","tile-hod")


def cargo(m, name):
    m.box(0,-.08,0,1.06,.19,.62,WOOD)
    if name == "linen-bales":
        for x,h in ((-.25,.56),(.25,.42)):
            m.loft([(.11,x,0,.22,.26),(h-.08,x,0,.25,.31),(h,x,0,.18,.18)],8,PLASTER)
            m.box(x,.1,0,.05,h-.08,.62,WOOD)
    elif name == "lamp-crate":
        m.box(0,.1,0,.97,.36,.55,WOOD)
        for x in (-.31,0,.31):
            m.box(x,.46,0,.21,.18,.22,WINDOW)
            m.loft([(.64,x,0,.18,.17),(.74,x,0,.05,.05)],6,ROOF)
    elif name == "twine-tubs":
        for x,h in ((-.27,.53),(.26,.72)):
            m.loft([(.1,x,0,.19,.18),(h,x,0,.26,.26)],10,WOOD)
            for y in (.19,h-.12):
                r=.21+.055*(y-.1)/(h-.1)
                m.loft([(y,x,0,r,r),(y+.045,x,0,r+.01,r+.01)],10,BARK)
    elif name == "folded-bolts":
        for i in range(6):
            m.box(.035*(i%2),.11+i*.09,0,1-.056*i,.089,.56,CLOTH if i%2 else PLASTER)
    elif name == "dyers-jars":
        for x,h in ((-.32,.45),(0,.67),(.32,.5)):
            m.loft([(.1,x,0,.11,.14),(.31,x,0,.16,.2),(h-.1,x,0,.14,.17),
                    (h-.05,x,0,.063,.08),(h,x,0,.078,.085)],8,CLOTH)
    elif name == "slatted-case":
        for x in (-.46,.46):
            for z in (-.24,.24):
                m.box(x,.11,z,.09,.51,.09,BARK)
        for z in (-.29,.29):
            for i in range(3):
                m.box(0,.13+i*.17,z,1.04,.12,.045,WOOD)
        m.box(0,.62,0,1.1,.07,.65,WOOD)
    elif name == "stake-bundle":
        for i in range(6):
            for z in (-.13,.1):
                x = -.41+i*.16
                h = .49+.19*sin(i*3+z*9)
                m.loft([(.11,x,z,.073,.08),(h,x,z,.08,.07),(h+.12,x,z,.015,.02)],6,BARK)
        m.box(0,.25,0,1.04,.075,.46,CLOTH)
    else:
        for i in range(8):
            m.box(-.36+i*.103,.11,0,.099,.39+.1*cos(i*.5),.47,ROOF)
    yield
    for x in (-.45,.45):
        m.box(x,.06,0,.09,.18,.65,WOOD)
    yield


# Field borders are low hurdle remnants with buried feet. Leave the gaps open.
BORDERS = {
    "three-rail": ([-1,0,1],[.16,.31,.46],False),
    "stile-foot": ([-.9,-.2,.82],[.19,.32],True),
    "fruit-edging": ([-.75,.75],[.21],True),
    "flood-hurdle": ([-1.15,-.76,.44,1.12],[.12,.24,.37],False),
    "split-pale": ([-.89,-.67,.48,.76],[.17,.34],True),
    "hazel-bind": ([-1.04,-.52,0,.52,1.04],[.13,.22,.31,.4],False),
    "sagging-rail": ([-1.17,.12,1.01],[.26],False),
    "white-posts": ([-.76,0,.76],[.23,.42],True),
}


def hurdle(m, posts, rails, boards):
    for i,x in enumerate(posts):
        h = rails[-1]+.075+.06*sin(i*2)
        m.loft([(-.25,x,0,.078,.079),(h,x,0,.068,.063),(h+.05,x,0,.024,.027)],6,BARK)
    for i,h in enumerate(rails):
        m.box((posts[0]+posts[-1])/2,h,.06*(-1)**i,posts[-1]-posts[0]+.17,.063,.05,WOOD)
    yield
    if boards:
        n = int((posts[-1]-posts[0])/.21)
        for i in range(n):
            x = posts[0]+(posts[-1]-posts[0])*(i+.5)/n
            m.box(x,-.085,.11,.145,rails[-1]+.13+.09*cos(i*1.5),.048,PLASTER)
    else:
        for x in posts:
            m.loft([(rails[-1]-.03,x,0,.11,.11),(rails[-1]+.04,x,0,.11,.11)],6,WOOD)
    yield


HOUSES = ("loft-house","smokehouse","clock-house","herb-house","glass-house")


def roofline(m, name):
    body = cottage(m)
    next(body)
    if name == "loft-house":
        m.box(0,3.54,1.91,1.72,1.62,1.23,PLASTER)
        m.box(0,5.16,1.91,2,.23,1.5,ROOF)
        m.box(0,3.62,2.55,1.12,1.34,.1,WOOD)
        m.box(0,5.03,2.86,.14,.16,1.34,WOOD)
        m.box(0,4.24,3.37,.038,.8,.038,WOOD)
    elif name == "smokehouse":
        for x,h in ((-1.8,6.38),(-1.06,5.91)):
            m.box(x,3.5,.72,.59,h-3.5,.65,STONE)
            m.box(x,h,.72,.73,.17,.79,STONE)
        for x in (-1.8,-1.06,1.65):
            m.box(x,3.59,2.04,.3,.42,.075,WOOD)
    elif name == "clock-house":
        m.box(0,4.53,0,1.67,1.74,1.64,PLASTER)
        for sign in (-1,1):
            m.box(0,5.24,sign*.85,.78,.85,.11,WINDOW)
            m.box(sign*.85,5.24,0,.11,.85,.78,WINDOW)
        m.box(0,6.27,0,2.08,.16,2.1,ROOF)
        m.loft([(6.43,0,0,1.25,1.25),(7.76,0,0,.07,.07)],8,WOOD)
    elif name == "herb-house":
        for x in (-1.32,1.32):
            m.box(x,2.58,2.39,1.83,.14,.86,CLOTH)
            m.box(x,1.04,2.34,1.58,.27,.42,WOOD)
            for i in (-1,0,1):
                u = x+i*.45
                m.loft([(1.3,u,2.37,.16,.18),(1.54,u,2.37,.24,.22),
                        (1.76,u,2.37,.06,.1)],6,LEAF)
        m.box(0,4.8,-.76,1.14,.77,.97,WOOD)
        m.box(0,5.57,-.76,1.4,.17,1.25,ROOF)
    else:
        for x in (-1.76,1.76):
            m.box(x,3.1,1.31,1.47,1.24,1.49,PLASTER)
            m.box(x,4.34,1.31,1.64,.16,1.71,ROOF)
            m.box(x,3.27,2.08,.94,.93,.12,WINDOW)
    yield
    yield from body


def cloth_hall(m):
    stand = market(m)
    next(stand)
    for x in (-2.29,2.29):
        m.box(x,1.08,0,.12,1.73,2.72,CLOTH)
        m.box(x,3,0,.14,1.31,.14,WOOD)
        m.box(x,3.86,0,.81,.48,.06,CLOTH)
    yield
    yield from stand


def build():
    for name in RUINS:
        export("roadwork",name,lambda m: masonry(m,name),
               lambda m: m.box(0,-.18,0,2.12,.64,1.38,STONE),ATLAS_ID,RuinSurface())
    for name in LOADS:
        export("roadwork",name,lambda m: cargo(m,name),
               lambda m: m.box(0,0,0,1.06,.65,.62,STONE))
    for name, pattern in BORDERS.items():
        m = Surface()
        small_shape(name,m,hurdle(m,*pattern),group="hurdles")
    for i,name in enumerate(HOUSES):
        export("roadwork",name,lambda m: roofline(m,name),
               lambda m: m.box(0,-.28,0,5.11,3.7,4.13,STONE),BUILDING_ATLAS,VillageSurface(i%3))

    def stalls(m):
        for x in (-2.3,2.3):
            for z in (-1.45,1.45):
                m.box(x,-.22,z,.15,3.28,.15,WOOD)
        m.box(0,0,.58,3.94,1.0,1.07,WOOD)

    export("roadwork","cloth-hall",cloth_hall,stalls,BUILDING_ATLAS,VillageSurface(2))


if __name__ == "__main__":
    build()
