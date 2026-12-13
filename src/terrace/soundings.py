"""Survey stations, seed heads and the stone galleries overlooking the terrace."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from terrace.banks import ground
from camp import Shipyard, SIZES, OAK, IRON, PAINT, SLATE, BRONZE, export, spar
from banks import REEDS, STONES, Plants, plants, small_shape
from verges import FAMILIES, palette, distribute, place


class Gallery(Shipyard):
    @staticmethod
    def map_uv(mat,u,v):
        return ((mat%4+.012+.976*u)/4,(mat//4+.012+.976*v)/2)


# Spacings of the different public galleries and the profiles of their crowns.
GALLERIES = {
    "judge-balcony": ("hip",[-4.9,-1.7,1.7,4.9],[.77,1.71,1.71,.77]),
    "east-box": ("roof",[-4.6,-.9,3.8],[1.47,.88,.87]),
    "harbour-bay": ("cone",[-4,0,4],[.53,1.48,.53]),
    "narrow-stalls": ("square",[-5,-2.5,0,2.5,5],[1.13,.86,1.13,.86,1.13]),
    "sounders-loge": ("roof",[-4,-1.4,1.4,4],[.65,1.74,1.74,.65]),
    "dry-box": ("hip",[-4.4,0,4.4],[1.15,1.15,1.15]),
    "scribe-desk": ("square",[-4,-1.35,1.35,4],[.68,1.49,1.49,.68]),
    "rain-house": ("cone",[-4.6,-1.5,1.5,4.6],[1.18,.81,.81,1.18]),
    "weighing-box": ("roof",[-4.4,-1.3,1.3,4.4],[1.53,.57,.57,1.53]),
    "tally-bay": ("hip",[-5,-2.5,0,2.5,5],[.74,.83,1.59,.83,.74]),
    "bead-seats": ("square",[-4.9,-2.8,2.8,4.9],[.63,.91,.91,.63]),
    "watchers": ("cone",[-4.6,4.6],[1.62,1.62]),
    "open-bench": ("roof",[-3.8,0,3.8],[.62,1.29,.62]),
}


def gallery(m, design):
    stone,brick,metal,timber,reed,iron,lime,cap = range(8)
    style, xs, heights = design
    m.box(0,-1.2,0,12,4.2,2,stone)
    m.box(0,2.76,0,12,.39,2.34,cap)
    for x,h in zip(xs,heights):
        m.box(x,2.95,0,1.56,h,1.83,brick)
        if style=="square":
            m.box(x,2.95+h,0,1.81,.19,2.08,cap)
        elif style=="cone":
            m.loft([(2.95+h,x,0,1.27,1.33),(3.89+h,x,0,.11,.16)],8,metal)
        elif style=="roof":
            m.box(x,2.95+h,0,2.17,.22,2.29,timber)
            m.box(x,3.17+h,0,1.35,.18,1.48,cap)
        else:
            m.loft([(2.95+h,x,0,1.25,1.35),(3.54+h,x,0,.79,.44)],6,cap)
    yield
    for side in (-1,1):
        m.box(0,.68,side*1.02,12,.77,.12,reed)
        m.box(0,1.45,side*1.07,12,.13,.14,lime)
        for x,h in zip(xs,heights):
            m.box(x,-.84,side*1.01,.38,3.61,.19,timber)
            m.box(x,1.73,side*1.12,.74,.69,.12,metal)
            m.box(x,3.14,side*.92,.27,h*.56,.13,iron)
    yield


# Mast arms: left extension, right extension, attachment and rise to the tips.
MASTS = {
    "wire-fork": [(1.01,1.01,3.11,.92)],
    "kite-pole": [(.89,.89,3,.09),(.53,.53,3.85,.19)],
    "bracket": [(.16,1.13,3.29,.16),(1.07,.14,3.93,.08)],
    "triplet": [(.51,.31,2.77,.15),(.86,.92,3.32,.16),(.39,.55,3.91,.02)],
    "gull-wing": [(1.22,1.22,3.97,-.69)],
    "copper-arm": [(.42,1.1,3.59,.35)],
    "channel-fan": [(1.04,1.04,2.75,.81),(.52,.52,3.44,.62)],
    "gauge-cross": [(.9,.92,3.83,-.29),(.87,.87,2.71,.28)],
    "wind-scoop": [(1.1,.39,3.52,-.51),(.29,1.12,3.92,.19)],
    "signal-crown": [(.37,.37,3.95,.26),(1.12,1.12,3.08,.57)],
}


def mast(m, arms):
    m.loft([(-.33,0,0,.51,.48),(.38,0,0,.51,.47),(.76,0,0,.23,.23)],8,SLATE)
    m.box(0,.5,0,.23,3.71,.23,OAK)
    for a,b,y,dy in arms:
        for x in (-a,b):
            spar(m,(0,y,0),(x,y+dy,0),.098,OAK)
            m.loft([(y+dy,x,0,.13,.15),(y+dy+.19,x,0,.15,.15),
                    (y+dy+.36,x,0,.07,.07)],8,PAINT)
    yield
    for a,b,y,dy in arms:
        for x in (-a,b):
            spar(m,(0,y-.65,0),(x,y+dy,0),.042,IRON)
    for x in (-arms[0][0],arms[0][1]):
        spar(m,(x,sum(arms[0][2:]),0),(x*.24,.42,.13),.029,BRONZE,5)
    yield


# Ball floats, offset twins and longitudinal drums sit in the same cradle.
FLOATS = {
    "twin-buoys": [(-.41,.31,.72),(.41,.31,.72)],
    "depth-bell": [(0,.53,.99)],
    "float-nest": [(-.54,.18,.37),(0,.34,.91),(.54,.18,.37)],
    "bellglass-spools": [(-.51,.24,.82),(0,.23,.71),(.51,.24,.56)],
    "tide-pair": [(-.31,.41,.71),(.43,.26,1.09)],
    "sounding-bob": [(0,.26,1.35)],
    "chain-drum": [(0,.69,.46)],
    "short-reel": [(-.51,.24,.99),(.42,.31,.41)],
}


def cradle(m, floats):
    for x in (-.94,.94):
        m.box(x,-.3,0,.21,1.15,1.19,OAK)
    m.box(0,.46,0,2.24,.17,1.11,OAK)
    for x,r,h in floats:
        m.loft([(.63,x,0,.62*r,.62*r),(.63+.48*h,x,0,r,r),
                (.63+h,x,0,.32*r,.31*r)],9,PAINT)
    yield
    for x,r,h in floats:
        mid = .63+.48*h
        m.loft([(mid-.04,x,0,r+.02,r+.02),(mid+.04,x,0,r+.02,r+.02)],9,BRONZE)
        m.box(x,.61+h,0,.059,.27,.067,IRON)
    yield


OATS = {
    "salt-ears": ("grain",.33,.018,[(-.61,0,.87,6),(.13,0,1.34,8),(.77,-.1,.67,5)]),
    "moth-weed": ("spike",.44,.039,[(0,0,.76,10)]),
    "switch-oats": ("grain",.19,.04,[(-.61,.3,.57,7),(-.17,0,.67,6),(.39,-.34,.78,6)]),
    "bare-panicle": ("grain",.21,.016,[(-.37,.1,1.38,4),(.28,-.23,.63,5)]),
    "blue-spray": ("blade",.53,.022,[(-.38,.25,.56,8),(.33,.1,.79,7)]),
    "wind-tuft": ("blade",.61,.032,[(0,0,.54,14)]),
    "copper-rattle": ("spike",.19,.042,[(-.64,0,.45,6),(.11,.1,.79,5),(.71,0,1.12,6)]),
    "cut-sedge": ("blade",.26,.037,[(-.74,0,.37,8),(-.26,.1,.54,6),(.38,-.1,.32,9),(.81,0,.49,4)]),
    "frost-grain": ("grain",.26,.034,[(-.43,.08,.67,5),(.08,-.41,.87,6),(.38,.22,.95,8)]),
    "straw-tail": ("rush",.38,.017,[(-.78,0,.72,4),(-.24,-.14,.58,6),(.33,.15,.87,5),(.86,.07,.51,4)]),
}


def build():
    for name,design in GALLERIES.items():
        export("galleries",name,lambda m: gallery(m,design),
               lambda m: m.box(0,-.2,0,12,4,2.1,7),"obj/blocking/front/works.ktx2",Gallery())
    for base, family, draw in [("wire-mast",MASTS,mast),("float-cradle",FLOATS,cradle)]:
        w,h,d = SIZES[base]
        for name,design in family.items():
            export("galleries",name,lambda m: draw(m,design),
                   lambda m: m.box(0,-.25,0,w,h+.25,d,0),"obj/blocking/terrace/camp.ktx2",Shipyard())
    for name,design in OATS.items():
        m = Plants()
        small_shape(name,m,plants(m,*design),"obj/decor/bellglass/saltgrass.ktx2","seedheads")


def dress(rows):
    families = dict(FAMILIES)
    trees = "obj/blocking/forest/forked-beech.glb"
    families[trees] = palette("blocking/strand",[
        "pool-willow","flood-comb","punt-shade","river-braid","night-roost","storm-willow",
    ]) + families[trees]
    families.update({
        "obj/decor/sedge/reed-bed.glb": palette("decor/banks",REEDS)+palette("decor/marsh",[
            "wax-rush","bog-asphodel","bog-cotton","peat-cup","fen-flag","mire-fern",
            "wick-tail","silver-bulrush"]),
        "obj/decor/spillway/river-stones.glb": palette("decor/banks",STONES),
        "obj/blocking/terrace/wire-mast.glb": palette("blocking/galleries",MASTS),
        "obj/blocking/terrace/float-cradle.glb": palette("blocking/galleries",FLOATS),
        "obj/blocking/front/levee-wall.glb": palette("blocking/galleries",GALLERIES),
        "obj/decor/bellglass/oat-tussocks.glb": palette("decor/seedheads",OATS),
    })
    distribute(rows,families)
    for name,sites in {
        "salt-ears": [(21.7,36.6),(59,72.4),(110.2,116.9),(154,140.6)],
        "moth-weed": [(22.6,37),(60.9,79.3),(112.3,116.1),(154.6,140.8)],
        "switch-oats": [(22.4,38.3),(63,81.4),(108.3,117.6),(157,140.8)],
        "bare-panicle": [(27.1,39.4),(61.9,78.9),(110.3,117.8),(159,141.3)],
        "blue-spray": [(46.8,49.5),(70.1,63.9),(78.4,65.6),(109.1,117.2)],
        "wind-tuft": [(46.5,50.6),(71.4,64.1),(77.8,65.4),(108.1,117.8)],
        "copper-rattle": [(49.7,49),(63.1,78.9),(73.7,65.7),(113.6,120.3)],
        "cut-sedge": [(49.7,50.4),(65,81.7),(71.6,64.6),(75.2,65.2)],
        "frost-grain": [(50.3,50.7),(64.7,81.9),(72.5,65.2),(113.3,120.6)],
        "straw-tail": [(45.7,49.3),(61,81.9),(73.2,65.7),(112.7,120.7)],
    }.items():
        for i,(x,z) in enumerate(sites):
            place(rows,ground,"decor/seedheads",name,x,z,41*i)
    for name,x,z,angle in [
        ("survey-chain",47.2,48.7,11),("sample-box",49.4,48.7,21),
        ("stacked-boards",21.8,39.3,109),("tool-sling",30.1,38.1,49),
        ("weigh-pans",31.7,38.1,91),("survey-chain",112.5,119.9,23),
        ("tool-sling",159.4,140.4,11),("sample-box",156,140.3,15),
    ]:
        place(rows,ground,"decor/downland",name,x,z,angle)
    for name,x,z,angle in [
        ("float-string",62,81.1,135),("lost-pallet",64.1,81.4,164),
        ("spliced-line",110.3,120,16),("coiled-hawser",111.6,120,34),
        ("net-weights",61.6,79.4,143),("skid-logs",21.4,37.6,46),
    ]:
        place(rows,ground,"decor/strand",name,x,z,angle)


def outposts(rows,walk):
    """Keep the gauge crews off the traveller's path and out of the spawn areas."""
    from zones.groves import reserve, restrictions
    from zones.hunting import FIELDS, track_distance
    blocked = ~walk.copy()
    for l,t,r,b in restrictions("terrace"):
        blocked[t:b+1,l:r+1] = True
    import numpy as np
    z,x = np.mgrid[775.5:950,660.5:881]
    blocked[775:950,660:881] |= track_distance(FIELDS["terrace"],x,z)<4
    for name,x,z,angle,size in [
        ("wire-mast",74,63,39,1.08), ("float-cradle",80,64,9,.85),
        ("sounding-tent",700,895,39,1.22), ("wire-mast",719,908,109,1.25),
        ("float-cradle",698,900,146,1.16), ("datum-pair",844,793,24,1.24),
        ("sounding-tent",830,800,66,1.13), ("wire-mast",835,803,57,.88),
    ]:
        shape = f"obj/blocking/terrace/{name}.glb"
        if not reserve(walk,blocked,shape,x,z,angle,size):
            raise ValueError((name,x,z))
        place(rows,ground,"blocking/terrace",name,x,z,angle,size)


if __name__ == "__main__":
    build()
