"""Hand-built spans of the stepped ore wash and copper pipe run."""
from math import sin, cos, pi
from plant import Shipyard, SIZES, pieces, export, spar, IRON, PAINT, OAK, SLATE, BRONZE, ROPE
from sluices import ground
from banks import REEDS, STONES
from verges import FAMILIES, distribute, palette, place

METAL = "obj/blocking/copper/oreworks.ktx2"

# Plan of each sediment wall. Cap form, position and height of each stay.
WALLS = {
    "sill-clamps": ("clamp",[(-2.38,.99),(-1.87,.99),(1.87,.99),(2.38,.99)]),
    "high-notes": ("gauge",[(-2.05,1.12),(-.47,1.73),(.47,1.73),(2.05,1.12)]),
    "skimming-lip": ("lip",[(-2.25,.81),(-1.1,.86),(.18,.83),(1.08,.85),(2.25,.84)]),
    "washed-flint": ("teeth",[(-1.95,1.11),(-.74,.98),(.52,1.28),(1.82,.94)]),
    "backwash-rail": ("rail",[(-2.16,1.37),(0,1.27),(2.16,1.37)]),
    "filter-step": ("step",[(-1.93,.87),(-.92,.92),(.49,.98),(1.57,1.16)]),
    "rope-scupper": ("rope",[(-2.14,1.18),(-1.12,.92),(0,.86),(1.34,.94),(2.12,1.2)]),
    "spill-lintel": ("gauge",[(-1.65,1.42),(1.65,1.42)]),
    "pressed-ribs": ("clamp",[(-2.12,.9),(-1.15,.98),(0,1.14),(1.15,.98),(2.12,.9)]),
    "shore-fenders": ("teeth",[(-2.22,1.24),(.05,1.06),(2.22,1.24)]),
    "flow-reader": ("rail",[(-2.03,1.47),(-1.41,1.48),(1.83,1.12)]),
    "silt-stair": ("step",[(-1.87,1.21),(-.46,1.14),(.76,1.03),(1.94,.88)]),
}


def edging(m, design):
    cap, posts = design
    m.box(0,-.42,0,5.19,1.22,.59,SLATE)
    m.box(0,.77,0,5.21,.075,.66,BRONZE)
    for x,h in posts:
        w = .46 if cap in ("step","teeth") else .15
        m.box(x,-.31,0,w,h+.31,.69,OAK if cap=="rope" else IRON)
    yield
    if cap in ("rail","rope","step"):
        for (x,h),(u,v) in zip(posts,posts[1:]):
            if cap=="step":
                m.box((x+u)/2,.81,0,u-x,h-.8,.52,SLATE)
            else:
                spar(m,(x,h,0),(u,v,0),.051 if cap=="rope" else .09,ROPE if cap=="rope" else BRONZE)
    elif cap=="gauge":
        for x,h in posts:
            for k in range(5):
                m.box(x,h-.15*k,.364,.22 if not k%2 else .12,.049,.055,PAINT)
        a,b = [p for p in posts if p[1]>1.3]
        for x,h in (a,b):
            m.box(x,h,0,.12,1.44,.14,IRON)
            m.loft([(h+1.37,x,0,.21,.21),(h+1.71,x,0,.056,.056)],7,BRONZE)
        m.box((a[0]+b[0])/2,a[1]+1.17,0,b[0]-a[0]+.39,.14,.23,OAK)
        for j in range(5):
            x = a[0]+(b[0]-a[0])*(j+.5)/5
            m.box(x,a[1]+.62,0,.19,.64,.11,PAINT if j%2 else BRONZE)
        m.box((a[0]+b[0])/2,a[1],0,b[0]-a[0]+.39,.13,.22,BRONZE)
    elif cap=="lip":
        m.box(0,.8,.23,4.77,.09,.61,IRON)
        for x,_ in posts:
            spar(m,(x,.37,.29),(x,.8,.49),.063,BRONZE)
    else:
        for x,h in posts:
            if cap=="teeth":
                m.loft([(h,x,0,.29,.29),(h+.19,x,0,.14,.16)],6,SLATE)
            else:
                m.box(x,h-.12,0,.26,.13,.79,BRONZE)
    yield


TROUGHS = {
    "crossed-shores": ("cross",[-2.19,2.19]),
    "backed-channel": ("planks",[-2.23,-.66,.78,2.23]),
    "ore-baffle": ("sieve",[-.97,.97]),
    "raker-span": ("rack",[0]),
    "three-bents": ("cross",[-2,0,2]),
    "blue-buckets": ("pail",[-1.54,-.85,.85,1.54]),
    "flow-comb": ("sieve",[-1.73,-.52,.58,1.64]),
    "spout-cradle": ("rack",[-1.81,1.81]),
    "catch-tubs": ("pail",[-2.1,0,2.1]),
    "low-jacket": ("planks",[-1.26,1.26]),
}


def channel(m, design):
    kind, stations = design
    yield from pieces(m,"launder")
    for z in stations:
        if kind=="cross":
            for side in (-1,1):
                spar(m,(side*.74,.07,z),(-side*.74,1.4,z),.091,OAK)
            m.box(0,1.98,z,1.91,.13,.29,IRON)
        elif kind=="planks":
            for side in (-1,1):
                m.box(side*.77,-.13,z,.19,2.31,.24,IRON)
            m.box(0,2.07,z,1.91,.15,.29,BRONZE)
        elif kind=="sieve":
            for i in range(7):
                m.box(-.63+.21*i,1.6,z,.13,.56,.13,IRON)
            m.box(0,2.15,z,1.87,.14,.27,BRONZE)
        elif kind=="rack":
            m.box(0,1.96,z,1.91,.13,.39,OAK)
            for x in (-.41,.41):
                m.box(x,2.09,z,.17,.58,.18,IRON)
            spar(m,(-.62,2.44,z),(.62,2.44,z),.19,BRONZE)
        else:
            m.box(0,1.98,z,1.85,.12,.28,OAK)
            m.loft([(2.1,0,z,.2,.19),(2.51,0,z,.29,.29)],9,PAINT)
            m.loft([(2.46,0,z,.3,.31),(2.54,0,z,.3,.31)],9,BRONZE)
    if kind=="planks":
        for side in (-1,1):
            for y in (.38,.73,1.08):
                m.box(side*.72,y,0,.09,.26,4.65,OAK)
    yield


LINES = ("delivery-valve","seal-joint","raised-vent","split-flow","low-sleeve","pressure-cap","relief-yoke")


def pipe(m, name):
    yield from pieces(m,"delivery-pipe")
    if name=="delivery-valve":
        spar(m,(0,1.23,0),(0,1.87,0),.13,IRON)
        for k in range(8):
            def rim(i):
                return (.42*cos(i*pi/4),1.87,.42*sin(i*pi/4))
            spar(m,rim(k),rim(k+1),.059,BRONZE)
            if k%2==0:
                spar(m,(0,1.87,0),rim(k),.043,IRON)
    elif name=="seal-joint":
        for z in (-.75,-.44,.44,.75):
            spar(m,(0,1,z-.07),(0,1,z+.07),.51,IRON,12)
        for x in (-.41,.41):
            spar(m,(x,1.27,-.88),(x,1.27,.88),.069,BRONZE)
    elif name=="raised-vent":
        m.loft([(1.23,0,0,.31,.31),(3.21,0,0,.22,.22)],10,BRONZE)
        for y in (1.91,2.17,3.15):
            m.loft([(y,0,0,.37,.37),(y+.086,0,0,.37,.37)],9,IRON)
        for x in (-.18,.18):
            m.box(x,3.17,0,.09,.54,.11,IRON)
        m.loft([(3.62,0,0,.64,.64),(4.01,0,0,.12,.12)],8,IRON)
    elif name=="split-flow":
        for side in (-1,1):
            spar(m,(0,1.17,side*.41),(0,1.72,side*.84),.16,BRONZE)
            m.box(0,1.69,side*.84,.49,.19,.53,IRON)
    elif name=="low-sleeve":
        spar(m,(0,1,-1.05),(0,1,1.05),.46,PAINT,12)
        for z in (-1.02,1.02):
            spar(m,(0,1,z-.07),(0,1,z+.07),.49,BRONZE,12)
    elif name=="pressure-cap":
        m.loft([(1.16,0,.5,.25,.27),(1.82,0,.5,.41,.42),
                (1.92,0,.5,.4,.38),(2,0,.5,.14,.16)],10,PAINT)
    else:
        for x in (-.42,.42):
            m.box(x,-.21,0,.12,1.93,.31,OAK)
        m.box(0,1.68,0,1.1,.15,.38,IRON)
    yield


def build():
    for base, family, draw in [
        ("pan-wall",WALLS,edging),("launder",TROUGHS,channel),
        ("delivery-pipe",dict(zip(LINES,LINES)),pipe),
    ]:
        w,h,d = SIZES[base]
        for name,profile in family.items():
            export("channels",name,lambda m: draw(m,profile),
                   lambda m: m.box(0,-.2,0,w,h+.2,d,0),METAL,Shipyard())


def dress(rows):
    families = dict(FAMILIES)
    families.update({
        "obj/blocking/embercut/wash-stones.glb": palette("blocking/talus",[
            "broken-bench","lime-chimneys","shell-slab","fault-line","drip-ledge","quarry-tooth",
            "flint-step","eroded-v","white-hogback","mill-face","spoil-foot","book-ends"]),
        "obj/decor/spillway/river-stones.glb": palette("decor/banks",STONES),
        "obj/decor/sedge/reed-bed.glb": palette("decor/banks",REEDS),
        "obj/decor/meadow/oxeye-drift.glb": palette("decor/downland",[
            "down-thyme","chalk-star","cinder-mallow","goatsbeard","lime-campion",
            "golden-mat","downland-rattle","spoon-fern","cotton-weed"]),
        "obj/blocking/copper/pan-wall.glb": palette("blocking/channels",WALLS),
        "obj/blocking/copper/launder.glb": palette("blocking/channels",TROUGHS),
        "obj/blocking/copper/delivery-pipe.glb": palette("blocking/channels",LINES),
    })
    distribute(rows,families)
    for name,sites in {
        "sample-box": [(41.1,41,14),(66.3,67,24),(142.4,101.9,21)],
        "weigh-pans": [(42.1,39.7,37),(68.4,67.3,51),(144.1,102.2,13)],
        "stacked-boards": [(36.6,41.7,17),(45.1,48.6,72),(134.5,97.1,117),(199.8,176.6,41)],
        "tool-sling": [(40,41.1,81),(45.8,50.2,4),(131.9,98.1,12),(140.9,101.2,20),(202.4,175.1,71)],
        "kiln-hods": [(46.9,50.7,41),(47.5,50.4,62),(65.8,68.4,59),(128.3,98.3,61)],
        "survey-chain": [(80.7,81.9,5),(82.6,81.8,4),(107.4,106.6,2),(145.3,143.5,6)],
    }.items():
        for x,z,yaw in sites:
            place(rows,ground,"decor/downland",name,x,z,yaw)
    for name,sites in {
        "split-flake": [(42.7,39.2),(46.5,51.5),(83.9,81.8),(130.6,98.5),(204,173.6)],
        "vein-chips": [(42.1,40.2),(44.6,48.1),(82.6,81.2),(142.6,103.4),(204.7,173.8)],
        "low-crown": [(43.2,39.6),(48.6,50.6),(78.1,81.8),(129.5,98.5),(204,174.4)],
        "spear-dock": [(79.6,81.9),(81.1,82.3),(84.6,82.1),(129,98.8),(144,103.2)],
        "ochre-panicle": [(78.7,81.8),(80.2,82.2),(83.1,82.2),(85,82),(145,103.1)],
    }.items():
        for i,(x,z) in enumerate(sites):
            place(rows,ground,"decor/banks",name,x,z,31*i)


if __name__ == "__main__":
    build()
