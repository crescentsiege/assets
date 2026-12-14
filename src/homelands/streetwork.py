"""Retaining walls, shop roofs and the different trades along the home streets."""
from math import sin, cos
import sys
from land import ground
from masonry import (Masonry, STONE, TRIM, METAL, LIGHT, BANNER, WOOD, ROOF,
                     canopy, pennant, shapes, hull, export)
from verges import FAMILIES, distribute, palette, place
from banks import REEDS

# Harbour caps. Each design gives the treatment between posts and its sequence
# of heights, reading left to right from the water.
QUAY = {
    "stone-saddle": ("cap",[(-1.94,.56),(0,.79),(1.94,.56)]),
    "boat-rings": ("ring",[(-1.63,.83),(1.63,.83)]),
    "plank-drop": ("beam",[(-2,.79),(-.83,.77),(1.93,.54)]),
    "spill-tooth": ("cap",[(-1.87,.74),(-1.11,.78),(.46,.53),(1.83,.81)]),
    "wharf-step": ("step",[(-1.81,.91),(-.47,.74),(.64,.62),(1.8,.49)]),
    "stone-flutes": ("ring",[(-1.93,.71),(-.64,.87),(.64,.87),(1.93,.71)]),
    "wind-marks": ("cap",[(-2.12,.81),(-.52,.47),(.52,.47),(2.12,.81)]),
    "watch-stoop": ("step",[(-1.72,.59),(-.4,.91),(.4,.91),(1.72,.59)]),
    "chain-bay": ("beam",[(-1.88,.87),(0,.68),(1.88,.88)]),
    "landing-break": ("ring",[(-2.04,.52),(-1.45,.53),(1.42,.55),(2.04,.51)]),
    "quay-blocks": ("step",[(-1.87,.64),(-.9,.45),(0,.61),(.9,.45),(1.87,.64)]),
    "high-ledge": ("beam",[(-2,.54),(-1,.77),(1,.77),(2,.54)]),
}

# Ridge cap, number of tent sections, heights at the cornice and pitch.
STALLS = {
    "bread-canopy": ("sign",1,2.81,1.07),
    "tea-gables": ("bell",2,2.69,1.12),
    "parcel-eaves": ("board",1,3.34,.73),
    "potter-stall": ("shade",3,2.93,.85),
    "fruit-twins": ("shade",2,3.12,.65),
    "blue-kiosk": ("bell",1,3.03,1.29),
    "cloth-sails": ("sign",3,3.06,1.15),
    "bale-stall": ("board",2,3.27,.97),
}

SHOPS = ("twin-stacks","ridge-louvre","hooded-skylight","annex-caps","vent-row")
BANKS = ("bell-corners","loggia","watch-dome")


def coping(m,town,design):
    style, spans = design
    yield from shapes(m,town,"parapet")
    for x,h in spans:
        m.box(x,.28,0,.42,h-.27,.88,TRIM)
        if style == "ring":
            m.loft([(h,x,0,.31,.32),(h+.11,x,0,.23,.27),
                    (h+.18,x,0,.29,.31)],8,METAL)
        else:
            m.box(x,h,0,.59,.12,1.03,STONE)
    for (a,h),(b,k) in zip(spans,spans[1:]):
        if style == "step":
            m.box((a+b)*.5,.32,0,b-a,(h+k)*.5-.32,.81,STONE)
        elif style == "beam":
            m.box((a+b)*.5,min(h,k)-.09,0,b-a,.17,.28,WOOD)
    yield


def awning(m,town,design):
    style,n,eave,rise = design
    w = 6.37/n
    for x in (-2.65,2.65):
        for z in (-1.68,1.68):
            m.box(x,-.39,z,.26,eave+.43,.26,WOOD)
    m.box(0,eave-.14,0,5.91,.18,.29,WOOD)
    for i in range(n):
        x = w*(i+.5)-3.185
        peak = rise+(.33 if i==1 else 0)
        canopy(m,x,eave,0,w,4.6,peak,BANNER)
        if style=="bell":
            m.loft([(eave+peak-.16,x,0,.43,.43),(eave+peak+.5,x,0,.32,.32),
                    (eave+peak+1,x,0,.04,.04)],8,METAL)
        elif style=="board":
            m.box(x,eave+peak-.13,0,w*.68,.67,.16,TRIM)
        elif style=="sign":
            m.box(x,eave-.56,2.19,w*.67,.63,.12,WOOD)
            m.box(x,eave-.48,2.26,w*.58,.46,.08,METAL)
        else:
            pennant(m,x,eave,2.26,w*.89,.66)
    yield
    from arcade import lamp, valance
    valance(m,6.37,eave,2.3,9+n)
    lamp(m,-2.65,eave-1.07,1.94)
    if town=="embercut":
        from brickwork import stall
        stall(m,eave)
    # Counter, rear wall and pots are below the eaves. Build the counter to
    # the new shop width, leaving an open aisle on either side.
    m.box(0,1.03,0,4,.22,1.5,WOOD)
    m.box(0,-.25,-1.53,5.35,eave+.26,.36,STONE)
    for x in (-1.55,1.55):
        m.box(x,0,0,.22,1.04,1.3,WOOD)
    for i in range(5):
        x = -.15+(i-2)*.77
        y = 1.68+.22*cos(i)
        if style in ("bell","shade"):
            m.loft([(1.25,x,0,.23,.26),(y,x,0,.36,.36),(y+.16,x,0,.16,.21)],7,TRIM)
        else:
            m.box(x,1.25,0,.64,y-1.25,.89,BANNER if i%2 else WOOD)
    yield


def cornice(m,town,name):
    shop = name in SHOPS
    structure = shapes(m,town,"forge" if shop else "bank")
    next(structure)
    if name=="twin-stacks":
        for x,h in ((1.31,8.47),(2.77,9.88)):
            m.box(x,4.43,.23,1.13,h-4.43,1.16,TRIM)
            m.box(x,h,.23,1.34,.34,1.41,METAL)
    elif name=="ridge-louvre":
        m.box(0,5.1,0,4.33,3.4,1.96,WOOD)
        canopy(m,0,8.5,0,5.24,2.47,1,ROOF)
        for z in (-1,1):
            for k in range(3):
                m.box(0,7.61+.32*k,z,4.08,.15,.25,METAL)
    elif name=="hooded-skylight":
        for x in (-2.7,0,2.7):
            m.box(x,4.8,2.73,1.96,2.07,1.94,TRIM)
            m.box(x,5.73,3.75,1.38,.92,.15,LIGHT)
            canopy(m,x,6.87,2.73,2.43,2.27,.76,ROOF)
    elif name=="annex-caps":
        for x in (-4.11,4.11):
            m.loft([(4.25,x,0,1.09,2.93),(6.4,x,0,1.14,2.91),
                    (7.93,x,0,.43,1.56)],8,ROOF)
    elif name=="vent-row":
        for i in range(4):
            x,h = -1.33+i*1.41,8.13+.47*sin(i)
            m.loft([(5,x,0,.54,.57),(h,x,0,.49,.48)],8,STONE)
            m.loft([(h,x,0,.68,.67),(h+.54,x,0,.09,.1)],8,METAL)
    elif name=="bell-corners":
        for x in (-5.02,5.02):
            for z in (-3.8,3.8):
                m.loft([(5.8,x,z,.86,.85),(8.23,x,z,.79,.77)],8,TRIM)
                m.loft([(8.23,x,z,1.13,1.12),(10.2,x,z,.16,.17)],8,METAL)
    elif name=="loggia":
        m.box(0,5.73,4.39,9.92,.37,1.78,TRIM)
        for x in (-4.59,-2.32,0,2.32,4.59):
            m.box(x,6.1,5.05,.21,1.54,.21,WOOD)
        canopy(m,0,7.61,4.39,10.34,2.27,.89,ROOF)
    else:
        for x in (-4,4):
            m.loft([(5.77,x,0,1.38,2.24),(9.65,x,0,1.36,2.22),
                    (9.94,x,0,1.61,2.37)],8,STONE)
            m.loft([(9.94,x,0,1.69,2.41),(11.77,x,0,.16,.33)],8,METAL)
    yield
    yield from structure


def build(town):
    group = town+"-streets"
    for key, profiles, fn in [
        ("parapet",QUAY,coping),("awning",STALLS,awning),
        ("forge",dict(zip(SHOPS,SHOPS)),cornice),("bank",dict(zip(BANKS,BANKS)),cornice),
    ]:
        for name,design in profiles.items():
            export(group,name,lambda m: fn(m,town,design),lambda m: hull(m,key,town),
                   f"obj/blocking/{town}/stonework.ktx2",Masonry(),always_lods=True)


if __name__ == "__main__":
    build(sys.argv[1])


def frontages(town):
    group = f"blocking/{town}-streets"
    return {f"obj/blocking/{town}/{base}.glb": palette(group,names)
            for base,names in [("awning",STALLS),("parapet",QUAY),("forge",SHOPS),("bank",BANKS)]}


def stillmere(rows):
    from lakewood import CYPRESS, PEARS
    families = dict(FAMILIES)
    families["obj/blocking/forest/silver-fir.glb"] = (
        FAMILIES["obj/blocking/forest/silver-fir.glb"] + palette("blocking/lakewood",CYPRESS))
    families.update(frontages("stillmere"))
    families.update({
        "obj/decor/meadow/oxeye-drift.glb": palette("decor/downland",[
            "down-thyme","chalk-star","cinder-mallow","goatsbeard","lime-campion",
            "golden-mat","downland-rattle","spoon-fern","cotton-weed"])+palette("decor/seedheads",[
            "salt-ears","moth-weed","switch-oats","bare-panicle","blue-spray",
            "wind-tuft","copper-rattle","cut-sedge","frost-grain","straw-tail"]),
        "obj/decor/sedge/reed-bed.glb": palette("decor/banks",REEDS),
        "obj/blocking/fen/lamp-post.glb": palette("blocking/poolside",[
            "ferryman","stair-lamp","storm-cage","low-twin","quay-crown","bell-arm",
            "night-fork","cutters-glass","moth-light","shaded-pool","three-wicks","north-star"]),
    })
    families["obj/blocking/forest/forked-beech.glb"] = (
        FAMILIES["obj/blocking/forest/forked-beech.glb"] + palette("blocking/lakewood",PEARS)
        + palette("blocking/strand",[
        "pool-willow","flood-comb","punt-shade","river-braid","night-roost","storm-willow"]))
    # The lake survey pairs are wayfinding landmarks. Keep the three pairs
    # of identical supply chests and awnings above the upper waterline.
    def shelter(ref,x,z):
        return max(x,z)>=200 and ref.endswith(("/supply-chest.glb","/awning.glb"))

    distribute(rows,families,shelter)

    def surface(x,z):
        return ground("stillmere",x,z)

    for name,sites in {
        "reed-sheaves": [(45.9,93.3,11),(91.1,85.5,138),(127,110.2,22)],
        "lost-pallet": [(45.5,93.9,62),(88.1,84,13),(117.3,106.9,61)],
        "skid-logs": [(44.1,93.8,32),(48.5,99.1,173),(113.1,105.9,62)],
        "spliced-line": [(47.4,99.7,61),(74,99.2,3),(99.6,103.1,23),(111.1,107.1,137)],
        "float-string": [(43.3,94.8,53),(47.1,99.4,81),(101.1,103.1,54),(114.7,109.1,61)],
        "coiled-hawser": [(50.6,99.1,145),(99.9,102.6,31),(112.9,107.8,131)],
        "torn-weel": [(47.2,98.8,108),(90.2,85.3,77),(98.4,102.7,144)],
        "net-weights": [(47.5,98.3,31),(100.6,103.8,126),(113.1,108.3,97)],
    }.items():
        for x,z,angle in sites:
            place(rows,surface,"decor/strand",name,x,z,angle)
    for name,sites in {
        "sample-box": [(70.7,90.8,51),(119.9,107.5,57),(125.4,109.6,141)],
        "weigh-pans": [(71.1,91.4,81),(87.4,86.3,23),(117.6,107.2,35)],
        "stacked-boards": [(70.6,89.6,32),(89.4,85.4,27),(119.8,106.4,39)],
        "tool-sling": [(69.9,87.9,33),(117.8,106.6,58),(126.5,109.4,63)],
    }.items():
        for x,z,angle in sites:
            place(rows,surface,"decor/downland",name,x,z,angle)
    for name,sites in {
        "bee-balm": [(46.5,92.9),(71.7,88.2),(95.3,84.6),(128.3,112.7),(145,122.9)],
        "sun-cups": [(45.9,92.5),(71.8,89.3),(94.4,84.1),(129.1,113.4),(146,123.7)],
        "white-spray": [(45,92.9),(71.4,87.6),(94.7,85.3),(130.2,113.7),(144.4,122)],
        "crown-fern": [(46.3,92.1),(70.7,87.1),(95.5,84.3),(129.9,112.9),(144.5,122.6)],
    }.items():
        for i,(x,z) in enumerate(sites):
            place(rows,surface,"decor/banks",name,x,z,23*i)
