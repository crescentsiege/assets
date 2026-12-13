"""Bridge carpentry, tailored wick cages and reedwrights' houses on the lamp road."""
from math import cos, radians, sin
import tomllib
from reedwork import (OAK, PAINT, IRON, ROPE, SLATE, BRONZE, Shipyard, lantern,
                      pieces, spar, export, SIZES)
from mire import ground, POOLS
from banks import REEDS, STONES, Plants, TEXTURE, plants, small_shape
from verges import FAMILIES, distribute, palette, place

ATLAS = "obj/blocking/fen/reedwork.ktx2"
DECK = "obj/blocking/fen/deck.ktx2"

# Station, height, fittings. Keep a continuous open deck down the centre.
RAILS = {
    "split-lash": ([(-2,.81),(-.45,.92),(2,.85)],"line"),
    "slack-line": ([(-2,1),(-1,.68),(0,.55),(1,.68),(2,1)],"line"),
    "cross-brace": ([(-2,.88),(0,.9),(2,.88)],"cross"),
    "ferry-stop": ([(-2,.52),(1.36,.55),(2,.89)],"open"),
    "lamp-rest": ([(-2,.85),(0,1.19),(2,.85)],"wick"),
    "knee-board": ([(-2,.57),(0,.55),(2,.59)],"board"),
    "storm-planks": ([(-2,1.02),(-.85,.94),(.7,1.01),(2,1.02)],"board"),
    "sounding-span": ([(-2,.8),(1.05,.85),(2,1.35)],"wick"),
    "double-cord": ([(-2,.99),(2,.97)],"double"),
    "flood-brace": ([(-2,.76),(-.33,1.07),(2,.68)],"cross"),
}


def walkway(m, profile):
    posts,kind = profile
    deck = pieces(m,"boardwalk")
    next(deck)
    for z,h in posts:
        m.box(-1.49,-1.25,z,.16,h+1.36,.18,OAK)
    for (a,h),(b,k) in zip(posts,posts[1:]):
        if kind=="open" and b-a>2:
            continue
        spar(m,(-1.49,h,a),(-1.49,k,b),.053,ROPE if kind in ("line","double") else OAK)
    yield
    for (a,h),(b,k) in zip(posts,posts[1:]):
        if kind=="cross":
            spar(m,(-1.46,.14,a),(-1.46,k,b),.058,OAK)
            spar(m,(-1.54,.14,b),(-1.54,h,a),.058,OAK)
        elif kind=="board":
            for y in (.13,.29):
                m.box(-1.51,y,(a+b)/2,.11,.125,b-a,OAK)
        elif kind=="double":
            spar(m,(-1.49,.49,a),(-1.49,.46,b),.047,ROPE)
    if kind=="wick":
        z,h = max(posts,key=lambda p:p[1])
        lantern(m,-1.49,h+.11,z,.19)
    for z,h in posts:
        m.box(-1.49,h-.11,z,.19,.09,.2,BRONZE)
        m.box(1.46,-.64,z,.19,.81,.21,OAK)
    yield


# Lantern cage elevations (transverse arm end, level, cage size).
LIGHTS = {
    "ferryman": [(-.62,3.24,.32),(.62,3.24,.32)],
    "stair-lamp": [(-.5,2.39,.23),(.6,3.09,.31)],
    "storm-cage": [(0,3.05,.54)],
    "low-twin": [(-.47,2.45,.37),(.47,2.45,.37)],
    "quay-crown": [(-.64,2.98,.26),(0,3.74,.32),(.64,2.98,.26)],
    "bell-arm": [(1.03,2.82,.48)],
    "night-fork": [(-.74,3.38,.27),(.6,2.74,.41)],
    "cutters-glass": [(-.77,2.26,.33),(.77,2.56,.28),(0,3.41,.31)],
    "moth-light": [(-.37,3.39,.22),(.37,3.39,.22),(0,2.81,.32)],
    "shaded-pool": [(-.76,2.88,.4)],
    "three-wicks": [(-.86,2.72,.28),(.49,3.13,.26),(.99,3.13,.21)],
    "north-star": [(0,3.54,.41)],
}


def post(m, cages):
    height = max(y+1.9*r if x else y for x,y,r in cages)
    m.loft([(-.34,0,0,.26,.25),(.33,0,0,.22,.21),(height,0,0,.096,.09)],8,OAK)
    for x,y,r in cages:
        if x:
            m.box(x/2,y+1.81*r,0,abs(x)+.23,.13,.14,OAK)
        lantern(m,x,y,0,r)
    yield
    for x,y,r in cages:
        if x:
            spar(m,(0,y+.26,0),(x*.63,y+1.78*r,0),.044,BRONZE)
        else:
            m.loft([(y+1.68*r,x,0,1.24*r,1.24*r),(y+2.31*r,x,0,.047,.047)],8,SLATE)
    for h in (.41,.55,1.47,1.58):
        m.loft([(h,0,0,.24,.23),(h+.069,0,0,.24,.23)],8,BRONZE)
    yield


HOMES = ("reed-dormer","net-eaves","curing-caps","double-hood","spool-room",
         "loft-windows","gable-walk","shrine-roof")


def cottage(m, name):
    home = pieces(m,"reedwright-house")
    next(home)
    if name=="reed-dormer":
        m.box(.34,2.64,1.28,2.1,1.5,1.41,ROPE)
        m.box(.34,4.14,1.28,2.39,.16,1.83,SLATE)
        m.box(.34,3.15,2.02,1.11,.73,.1,PAINT)
    elif name=="net-eaves":
        for z in (-2.65,2.65):
            m.box(0,2.55,z,5.55,.16,1.4,OAK)
            for x in (-2.5,2.5):
                spar(m,(x,1.43,z*.82),(x,2.57,z*1.22),.09,OAK)
                m.box(x,1.66,z*1.2,.48,.83,.07,PAINT)
    elif name=="curing-caps":
        for x,h in ((-1.42,4.69),(-.54,5.41),(.37,5)):
            m.loft([(3.04,x,0,.31,.31),(h,x,0,.28,.28)],8,SLATE)
            m.loft([(h,x,0,.49,.49),(h+.39,x,0,.06,.06)],8,IRON)
    elif name=="double-hood":
        for x in (-1.46,1.46):
            m.box(x,3,0,1.11,1.33,1.21,OAK)
            m.loft([(4.33,x,0,1.23,1),(5,x,0,.29,.24)],6,SLATE)
            m.box(x,3.71,.63,.72,.49,.08,PAINT)
    elif name=="spool-room":
        m.box(0,3.6,0,2.93,1.12,1.64,ROPE)
        m.box(0,4.72,0,3.42,.17,1.89,OAK)
        for x in (-1,0,1):
            spar(m,(x,4.17,-1.01),(x,4.17,1.01),.29,BRONZE,10)
    elif name=="loft-windows":
        for sign in (-1,1):
            m.box(sign*2.22,2.4,0,1.2,1.41,2.27,ROPE)
            m.box(sign*2.22,3.81,0,1.57,.19,2.48,SLATE)
            m.box(sign*2.87,2.76,0,.14,.78,1.48,PAINT)
    elif name=="gable-walk":
        m.box(0,2.55,2.39,4.38,.14,.83,OAK)
        for x in (-1.98,-.73,.73,1.98):
            m.box(x,2.67,2.75,.13,.78,.14,OAK)
        m.box(0,3.38,2.75,4.11,.14,.15,OAK)
        m.box(0,3.12,1.35,1.23,.72,.63,ROPE)
    else:
        m.loft([(3.93,0,0,1.1,.73),(4.67,0,0,.85,.64)],8,OAK)
        m.loft([(4.67,0,0,1.56,1.19),(5.46,0,0,.07,.08)],8,SLATE)
        for x in (-2.52,2.52):
            lantern(m,x,1.86,2.54,.34)
    yield
    yield from home


MARSH = {
    "wax-rush": ("rush",.22,.024,[(-.65,.1,.66,5),(.14,.1,1.54,9),(.66,-.18,1,4)]),
    "bog-asphodel": ("cup",.37,.025,[(-.21,.1,1,4),(.29,.1,.41,6)]),
    "bog-cotton": ("clover",.21,.03,[(-.61,.08,.76,7),(.17,-.17,.61,6),(.53,.4,.81,8)]),
    "peat-cup": ("cup",.18,.062,[(0,0,.31,8),(.52,0,.22,5),(-.49,0,.19,6)]),
    "fen-flag": ("blade",.35,.056,[(-.56,.01,1.1,6),(.02,-.11,1.5,10),(.58,.05,1.38,5)]),
    "mire-fern": ("fern",.44,.037,[(-.47,.14,.79,7),(.4,-.1,.57,8)]),
    "wick-tail": ("grain",.47,.022,[(-.66,-.32,.48,5),(0,0,.91,5),(.29,.45,1.24,8)]),
    "silver-bulrush": ("rush",.41,.03,[(-.4,0,1.34,6),(.6,0,1.3,6)]),
}


PORTALS = {
    "open-lantern": (62.7,0,"double"),
    "bridge-crown": (85.7,1,"board"),
    "woven-loop": (112.4,2,"line"),
    "triple-shade": (166.0,3,"cross"),
}


def gateway(m,style,profile):
    from wickwork import arch
    base = walkway(m,profile)
    next(base)
    yield from arch(m,style,lantern)
    yield from base


def build():
    w,_,d = SIZES["boardwalk"]
    for name,(_,style,kind) in PORTALS.items():
        rail = next(spec for spec in RAILS.values() if spec[1]==kind)
        export("poolside",name,lambda m:gateway(m,style,rail),
               lambda m:m.box(0,-.1,0,w,.13,d,OAK),DECK,Shipyard())
    surfaces = {"boardwalk":DECK, "reedwright-house":"obj/blocking/fen/thatch.ktx2"}
    for base, profiles, paint in [
        ("boardwalk",RAILS,walkway),("lamp-post",LIGHTS,post),
        ("reedwright-house",dict(zip(HOMES,HOMES)),cottage),
    ]:
        w,h,d = SIZES[base]
        low,rise = (-.10,.13) if base=="boardwalk" else (-.17,h+.17)
        for name,profile in profiles.items():
            export("poolside",name,lambda m: paint(m,profile),
                   lambda m: m.box(0,low,0,w,rise,d,0),surfaces.get(base,ATLAS),Shipyard())
    for name, group in MARSH.items():
        mesh = Plants()
        small_shape(name,mesh,plants(mesh,*group),TEXTURE,"marsh")


def dress(rows):
    families = dict(FAMILIES)
    trees = "obj/blocking/forest/forked-beech.glb"
    families[trees] = palette("blocking/strand",[
        "pool-willow","flood-comb","punt-shade","river-braid","night-roost","storm-willow",
    ]) + families[trees]
    families.update({
        "obj/decor/sedge/reed-bed.glb": palette("decor/marsh",MARSH)+palette("decor/banks",REEDS),
        "obj/decor/spillway/river-stones.glb": palette("decor/banks",STONES),
        "obj/blocking/fen/boardwalk.glb": palette("blocking/poolside",RAILS),
        "obj/blocking/fen/lamp-post.glb": palette("blocking/poolside",LIGHTS),
        "obj/blocking/fen/reedwright-house.glb": palette("blocking/poolside",HOMES),
    })
    distribute(rows,families)
    # Place the wick keepers' arches one span ahead of each crossing.
    # Use the boardwalk hull, including its existing deck elevation.
    for name,(x,_,_) in PORTALS.items():
        i, = [j for j,line in enumerate(rows) if line.startswith("shape")
              and "/poolside/" in line and abs(tomllib.loads(rows[j+1])["position"][0]-x)<.08]
        rows[i] = f'shape = "obj/blocking/poolside/{name}.glb"'
    # Let the landing show the double hood. Keep the unadorned dwelling
    # upstairs on the outer lamp road.
    i = next(i for i,line in enumerate(rows) if "/fen/reedwright-house.glb" in line)
    j = next(j for j,line in enumerate(rows) if "/poolside/double-hood.glb" in line)
    rows[i],rows[j] = rows[j],rows[i]

    # Leave the crossings open. Favour the outer edge of the shelf where
    # leaves break the waterline and the moving player can see their roots.
    for (a,b,w,h), arcs in zip(POOLS,[
        [(203,6),(227,5),(5,4),(46,8),(112,7)],
        [(202,7),(251,4),(30,8),(109,5),(156,7)],
        [(205,6),(238,5),(341,7),(68,5),(131,7)],
    ]):
        for angle,count in arcs:
            for i in range(count):
                t = radians(angle+2.37*i)
                x,z = round(a+(w-.86)*cos(t),2),round(b+(h-.86)*sin(t),2)
                level = ground(x,z)
                if 2.54 < level < 3.55:
                    name = list(MARSH)[(angle+i*3)%len(MARSH)]
                    place(rows,ground,"decor/marsh",name,x,z,angle+i*31,1.17)

    for name,sites in {
        "wick-tail": [(29.5,48.8),(39.1,48.8),(48.7,55),(44.2,146.2),(209,182.2)],
        "mire-fern": [(31.3,49),(38.8,49.6),(47.6,145),(209.9,183.3),(211,183.5)],
        "bog-asphodel": [(28.8,49.7),(41.4,49.5),(43.8,146.9),(208.7,182.8),(210.3,183.6)],
        "peat-cup": [(30.7,48.9),(37.8,49.2),(46.7,147.2),(207.3,181.2),(212,183.3)],
        "bog-cotton": [(32.1,49.1),(41.8,49.7),(44.7,147.7),(209.6,183.7),(211.6,183.6)],
    }.items():
        for i,(x,z) in enumerate(sites):
            place(rows,ground,"decor/marsh",name,x,z,i*47)
    for name,x,z,turn in [
        ("reed-sheaves",33.6,51.1,144),("skid-logs",33.6,52.3,131),
        ("spliced-line",38.5,50.2,76),("reed-sheaves",39.4,48.9,34),
        ("float-string",40.6,49.1,17),("torn-weel",44.3,145.4,11),
        ("net-weights",45.5,144.9,72),("reed-sheaves",46.6,145,41),
        ("lost-pallet",208.7,180.1,148),("coiled-hawser",209.4,181.3,134),
        ("bent-tiller",211.6,182.9,174),
    ]:
        place(rows,ground,"decor/strand",name,x,z,turn)


if __name__ == "__main__":
    build()
