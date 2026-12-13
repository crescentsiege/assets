"""The roof walks and lantern houses above the three Weir courts."""
from math import cos, pi, sin
from front_basin import sample, P
from forts import Works, materials, STONE, BRICK, BRONZE, OAK, REED, IRON, LIME, CAP, export, spar, canopy
import masonry
from masonry import arch
from salt import arrival, stain

TEXTURE="obj/blocking/bays/works.ktx2"
from banks import REEDS
from verges import FAMILIES, palette, distribute, place


# Distances between each pair of stone piers. The open ranges are topped
# by a covered walk, a series of small gables, or a row of paired lights.
WALKS = {
    "broad-steps": ("lamps", [3,6,3]),
    "clerk-walk": ("long", [4,4,4]),
    "coal-port": ("gable", [3.6,4.8,3.6]),
    "bell-walk": ("long", [2.8,3.2,3.2,2.8]),
    "mint-court": ("gable", [6,6]),
    "river-steps": ("lamps", [4.7,2.6,4.7]),
    "basket-walk": ("long", [5,3.5,3.5]),
    "north-ranges": ("gable", [3,3,3,3]),
    "lamp-court": ("lamps", [5,2.5,2.5,2]),
    "flood-walk": ("long", [6.3,5.7]),
    "counting-walk": ("gable", [4.8,3.4,3.8]),
    "cistern-walk": ("lamps", [2.5,3.5,3.5,2.5]),
}


def arcade(m, kind, spans):
    m.box(0,-1.2,0,12,5.16,1.84,STONE)
    m.box(0,3.85,0,12,.32,2.37,CAP)
    m.box(0,4.17,0,12,.46,1.25,BRICK)
    if kind=="long":
        canopy(m,0,6.21,0,12,3.13,1.26,IRON)
    x=-6
    bays=[]
    for width in spans:
        centre=x+width/2
        bays.append((x+.23,centre,width))
        if kind=="gable":
            canopy(m,centre,5.26,0,width-.17,2.8,width*.32,BRICK)
        elif kind=="lamps":
            m.box(centre,4.6,0,width*.56,.84,1.51,STONE)
        x+=width
    for x,_,_ in bays+[(5.77,0,0)]:
        m.box(x,-.72,0,.46,5.57,2.23,BRICK)
        m.box(x,4.82,0,.62,.22,2.51,LIME)
        if kind=="long":
            for z in (-.86,.86):
                m.box(x,5,z,.22,1.26,.22,OAK)
    yield
    m.box(0,-.75,0,12,1.03,2.49,CAP)
    m.box(0,.24,0,12,.13,2.32,IRON)
    m.box(0,.37,0,12,.12,2.19,CAP)
    m.box(0,3.66,0,12,.17,2.12,BRONZE)
    for x,c,width in bays:
        r=min(1.28,width*.36)
        for z in (.93,-1.08):
            arch(m,c,2.19,z,r,.15,.15,LIME)
            for sign in (-1,1):
                m.box(c+sign*(r+.075),.45,z+.075,.15,1.77,.16,CAP)
        if kind=="lamps":
            for z in (-.73,.73):
                m.box(x,5,z,.27,.62,.27,BRONZE)
                m.box(x,5.61,z,.4,.45,.4,LIME)
                canopy(m,x,6.05,z,.69,.68,.42,IRON)
        elif kind=="gable":
            for dx in (-.33,.33):
                m.box(c+width*dx,4.6,0,.24,.67,1.82,OAK)
        else:
            for z in (-.88,.88):
                m.box(c,5.13,z,width,.15,.18,OAK)
    yield


# Clipped and flared tower sections, lantern height and the silhouette of
# the cap. A low open crown alternates with enclosed tide watches.
TOWERS = {
    "silt-tower": (8,2.52,1.6,"flame"),
    "dew-house": (6,2.95,2.15,"hip"),
    "dawn-cup": (10,2.63,1.23,"open"),
    "kiln-lantern": (8,2.86,2.63,"drum"),
    "red-pier": (6,2.49,2.53,"flame"),
    "blue-pier": (10,2.72,1.66,"hip"),
    "lock-cup": (6,3.05,1.72,"open"),
    "spire-house": (10,2.39,2.34,"flame"),
    "low-tide": (8,2.68,1.1,"hip"),
    "high-tide": (8,2.78,1.51,"open"),
    "river-pot": (6,2.57,1.95,"drum"),
    "dry-pot": (10,2.8,1.38,"drum"),
}


def lantern(m, sides, neck, height, cover):
    def ring(mat, *points):
        m.loft([(y,0,0,r,r) for y,r in points],sides,mat)
    ring(STONE,(-1.4,3.48),(.6,3.28),(5.64,neck),(6.45,3.21))
    ring(BRICK,(6.42,3.23),(7,3.23))
    top=7+height
    if cover=="hip":
        canopy(m,0,top,0,6.6,6.1,2.26,REED)
    elif cover=="flame":
        ring(IRON,(top,3.6),(top+.78,1.74),(top+2.27,.89),(top+3.77,.13))
    elif cover=="drum":
        ring(BRICK,(top,3.35),(top+1.23,1.63),(top+2.3,1.72))
        ring(BRONZE,(top+2.25,1.94),(top+3.08,.59))
    for i in range(sides):
        a=i*2*pi/sides
        x,z=2.65*sin(a),2.65*cos(a)
        w=1.05 if cover=="open" else .35
        m.box(x,6.97,z,w,height+.07,w,CAP if cover=="open" else OAK)
    yield
    ring(CAP,(-1.02,3.61),(.18,3.61),(.42,3.45))
    ring(IRON,(.4,3.47),(.59,3.46))
    ring(CAP,(.54,3.4),(.92,3.33))
    ring(BRONZE,(5.45,neck+.17),(5.73,neck+.2))
    ring(LIME,(6.95,3.34),(7.19,3.34))
    ring(BRICK,(1.29,3.26),(1.82,3.23))
    for i in range(sides):
        a=i*2*pi/sides
        u,v=sin(a),cos(a)
        spar(m,(3.11*u,1.51,3.11*v),(3.39*u,1.51,3.39*v),.26,BRONZE)
        spar(m,(neck*u,4.5,neck*v),(3.23*u,6.44,3.23*v),.145,OAK)
        if cover=="open":
            m.box(2.65*u,top,2.65*v,1.26,.21,1.26,LIME)
        else:
            m.box(2.65*u,top-.59,2.65*v,.45,.48,.45,BRONZE)
            b=a+2*pi/sides
            spar(m,(2.65*u,7.61,2.65*v),(2.65*sin(b),7.61,2.65*cos(b)),.11,OAK)
    yield


def build():
    dest=P/"obj/blocking/bays"
    dest.mkdir(exist_ok=True,parents=True)
    materials(dest)
    stain(dest/"works.png",7119)
    for town in ("stillmere","embercut"):
        path=dest/f"{town}.png"
        masonry.base_atlas(town).save(path)
        stain(path,4891)
        for key in ("gate","awning"):
            export("bays",f"{town}-{key}",lambda m: arrival(m,town,key),
                   lambda m: masonry.hull(m,key,town),f"obj/blocking/bays/{town}.ktx2",
                   masonry.Masonry(),always_lods=True)
    for name,profile in WALKS.items():
        export("bays",name,lambda m: arcade(m,*profile),
               lambda m: m.box(0,-.2,0,12,5.6,2.1,CAP),TEXTURE,Works())
    for name,profile in TOWERS.items():
        export("bays",name,lambda m: lantern(m,*profile),
               lambda m: m.box(0,-.2,0,6,8.6,6,CAP),TEXTURE,Works())


def dress(rows, compare):
    families=dict(FAMILIES)
    del families["obj/blocking/forest/silver-fir.glb"]
    del families["obj/blocking/supply-chest.glb"]
    families["obj/blocking/forest/forked-beech.glb"]=palette("blocking/strand",[
        "pool-willow","flood-comb","punt-shade","river-braid","night-roost","storm-willow"])
    ruin="obj/blocking/tower/fallen-ashlar.glb"
    families[ruin]=families[ruin]+palette("blocking/strand",[
        "keel","torn-fin","whaleback","cormorant","saw-ridge","flat-iron","wedges",
        "high-edge","tide-pool","twin-shoulders"])
    families.update({
        "obj/blocking/front/levee-wall.glb":palette("blocking/galleries",[
            "judge-balcony","east-box","harbour-bay","narrow-stalls","sounders-loge",
            "dry-box","scribe-desk","rain-house","weighing-box","tally-bay",
            "bead-seats","watchers","open-bench"]),
        "obj/blocking/front/curtain.glb":palette("blocking/bays",WALKS),
        "obj/blocking/front/bastion.glb":palette("blocking/bays",TOWERS),
        "obj/blocking/lockyard/net-shed.glb":palette("blocking/strand",[
            "float-loft","line-house","tally-shed"]),
        "obj/decor/spillway/river-stones.glb":palette("decor/ashbed",[
            "broken-toe","buried-fin","ferry-shingle","low-crown","slate-step",
            "split-flake","stepping-fan","twin-caps","vein-chips"]),
        "obj/decor/sedge/reed-bed.glb":palette("decor/banks",REEDS),
    })
    # The walk mask was cut against the original, including the waist-high
    # walls in the Crown court. Require identical triangles for every swap.
    for original, variants in families.items():
        for variant in variants:
            compare(original,variant)
    distribute(rows,families)

    for name,x,z,yaw,scale in [
        ("coiled-hawser",57,237.9,35,1.2), ("reed-sheaves",58,234.1,19,1.6),
        ("lost-pallet",65,234.2,26,1.2), ("float-string",65.9,235,30,1.1),
        ("skid-logs",58.6,231.2,91,1.26), ("bent-tiller",61.2,246.5,139,1.1),
        ("torn-weel",62.2,247.1,102,1.4), ("net-weights",63.3,247.1,35,1.1),
        ("float-string",250,133.2,143,1.7), ("reed-sheaves",256.9,137.3,55,1.8),
        ("bent-tiller",249.6,138.5,18,1.6), ("spliced-line",256,134.6,79,1.3),
        ("skid-logs",259.8,385,64,1.7), ("lost-pallet",258.6,383.2,30,1.15),
        ("skid-logs",252.5,381.9,5,1.2), ("coiled-hawser",248,239,64,1.4),
        ("net-weights",244,240.9,83,1.6), ("reed-sheaves",211,249.9,15,1.5),
        ("lost-pallet",210.2,251.2,105,1.4), ("bent-tiller",183,152,10,1.5),
        ("coiled-hawser",185,154.5,8,1.9), ("torn-weel",245,200,44,1.6),
        ("reed-sheaves",246,199,54,1.4), ("skid-logs",246,190.6,11,1.35),
    ]:
        place(rows,sample,"decor/strand",name,x,z,yaw,scale)


if __name__=="__main__":
    build()
