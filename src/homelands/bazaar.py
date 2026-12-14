"""Cut sandstone, screened coals and the travelling apothecaries of Embercut."""
import tomllib
from math import sin,cos,pi

from land import terrain_sampler
from masonry import (BED, TRIM, METAL, LIGHT, ROOF, WOOD, STONE, BANNER, Masonry,
                     export, canopy, hull)
from streetwork import frontages, build as frontages_build
from verges import FAMILIES, palette, place, distribute

ATLAS="obj/blocking/embercut/stonework.ktx2"
GROUP="embercut-streets"
# Height, centre, half width, lean. The broad ledge below the columns runs
# down the full cut. The pillars are quite different from the retaining wall.
BEDS={
    "kiln-cap":[(1.76,-1.37,.74,.14),(.93,-.21,.72,.15),(.57,1.34,1.14,.22)],
    "dry-saddle":[(1.38,-1.82,.56,.07),(.32,-.06,1.39,-.25),(1.3,1.68,.81,.18)],
    "plateau":[(1.81,-.24,1.81,-.21),(.82,1.71,.69,-.13)],
    "scour":[(.84,-1.74,.64,.14),(1.23,-.23,1.09,-.37),(2.17,1.19,.97,.19)],
    "kiln-door":[(2.31,-1.33,.81,.17),(2.47,1.15,.89,-.32)],
    "wind-cut":[(1.37,-1.61,1.18,-.41),(.73,.43,.77,-.35),(.41,1.68,.66,-.28)],
    "windpipe":[(.77,-1.71,1.05,.13),(2.67,-.26,.46,.15),(1.22,.52,.54,.35),(.62,1.56,.87,.28)],
    "lone-stack":[(.55,-.89,1.41,-.12),(2.51,1.31,.91,-.43)],
    "fan-wall":[(.72,-1.41,.88,-.28),(1.39,.14,1.25,-.19),(.92,1.66,.82,.11)],
    "warm-shelf":[(.47,-.78,1.85,-.12),(.37,1.6,.98,.19)],
    "arched-bed":[(1.31,-1.76,.73,.52),(1.63,-.13,.93,.19),(1.21,1.47,.65,-.4)],
    "barred-sun":[(1.54,-1.35,.71,.16),(.69,-.07,.87,.3),(2.27,1.2,.87,.28)],
}
# Width, profile of the two handles, stem height, lid and number of ribs.
COALS={
    "three-feet":(.47,.64,.42,.13,3),
    "temple-lid":(.43,.58,.63,.41,6),
    "high-basket":(.37,.53,.86,.12,8),
    "cresset":(.42,.74,.56,.18,4),
    "twin-ear":(.46,.7,.32,.49,5),
    "squat-bowl":(.5,.37,.33,.16,7),
    "steam-pot":(.44,.51,.52,.61,4),
    "dusk-lamp":(.31,.44,.92,.35,5),
}
SHELVES={
    "mineral-salts":(3,1.82,4,"jar"),
    "date-rack":(2,1.37,3,"box"),
    "drying-shelf":(3,1.75,3,"box"),
    "square-scales":(1,1.21,2,"jar"),
    "tea-trays":(4,1.64,3,"mix"),
    "clay-bottles":(2,1.53,5,"jar"),
    "side-sling":(2,1.44,2,"mix"),
    "ledger-slots":(3,1.41,5,"box"),
    "amber-shelf":(3,1.92,3,"mix"),
    "barley-sacks":(2,1.54,3,"jar"),
}


def cliff(m,profile):
    # No cornice, posts or shop colours on exposed beds.
    m.box(0,-5.54,0,5.06,5.61,1.15,BED)
    for h,x,w,tilt in profile:
        m.loft([(-5.98,x,0,w,.93),(-.39,x,.05,w*1.11,.94),
                (h-.21,x+tilt,0,w,.82),(h,x+tilt,0,w*.79,.78)],7,BED)
    yield
    for h,x,w,tilt in profile:
        for f in (.52,1):
            y=h*f
            m.loft([(y-.19,x+tilt*f,0,w,.86),(y-.14,x+tilt*f,0,w*1.14,1.01),
                    (y,x+tilt*f,0,w*.97,.84)],7,TRIM if f==1 else BED)
    yield


def brazier(m,d):
    w,span,base,cap,n=d
    m.loft([(-.24,0,0,.35,.35),(.13,0,0,.34,.34),(.19,0,0,.21,.21),
            (base,0,0,.16,.16),(base+.22,0,0,w,w)],8,TRIM)
    m.loft([(base+.22,0,0,w,w),(base+.28,0,0,w+.03,w+.03)],10,METAL)
    m.loft([(base+.28,0,0,w*.78,w*.78),(base+.48,0,0,w*.68,w*.68)],8,LIGHT)
    m.loft([(base+.49,0,0,w,w),(base+.49+cap,0,0,.09,.09)],8,ROOF)
    yield
    for k in range(n):
        a=2*pi*k/n
        m.box(.86*w*cos(a),base+.21,.86*w*sin(a),.06,.34,.06,METAL)
    for s in (-1,1):
        m.box(s*span*.5,base+.13,0,span,.08,.11,WOOD)
        m.box(s*span,base+.13,0,.08,.22,.1,METAL)
    yield


def rack(m,d):
    rows,h,n,kind=d
    for x in (-1.04,1.04):
        for z in (-.46,.46):
            m.box(x,-.22,z,.14,h+.32,.14,WOOD)
    for i in range(rows):
        m.box(0,.13+h*i/rows,0,2.35,.094,1.18,WOOD)
    if rows<3:
        canopy(m,0,h,0,2.52,1.37,.36,BANNER)
    else:
        m.box(0,h,-.46,2.24,.14,.16,METAL)
    yield
    for i in range(rows):
        for j in range(n):
            x=1.98*((j+.5)/n-.5)
            y=.222+h*i/rows
            height=min(.66,h/rows-.14)*(.82+.17*sin(2*i+j))
            w=min(.32,.81/n)
            if kind=="box" or (kind=="mix" and (i+j)%2):
                m.box(x,y,0,1.86*w,height,.71,ROOF if j%2 else BANNER)
                m.box(x,y+.51*height,0,1.97*w,.052,.74,METAL)
            else:
                m.loft([(y,x,.14,w*.62,w*.62),(y+.46*height,x,.14,w,w),
                        (y+height,x,.14,w*.43,w*.43)],7,STONE if j%2 else METAL)
    yield


def build():
    frontages_build("embercut")
    for group,draw,collision in [
        (BEDS,cliff,lambda m:hull(m,"parapet","embercut")),
        (COALS,brazier,lambda m:m.box(0,0,0,.8,1.08,.8,STONE)),
        (SHELVES,rack,lambda m:m.box(0,-.17,0,2.3,1.77,1.2,STONE)),
    ]:
        for name,design in group.items():
            export(GROUP,name,lambda m:draw(m,design),collision,ATLAS,Masonry(),always_lods=True)


if __name__=="__main__":
    build()


def dress(rows):
    from layout import outcrops
    from wayside import GRAVEL, KERBS
    from banks import STONES
    # The outcrop and retaining-wall kits have the same collision but
    # different exposed sides. Only the streets receive a dressed coping.
    sites={(round(float(p.x),4),round(float(p.z),4)) for p in outcrops()}
    natural=list(BEDS)
    for i,line in enumerate(rows):
        if 'obj/blocking/embercut/parapet.glb' in line:
            x,_,z=tomllib.loads(rows[i+1])["position"]
            if (x,z) in sites:
                name=natural.pop(0)
                natural.append(name)
                rows[i]=f'shape="obj/blocking/{GROUP}/{name}.glb"'

    families=dict(FAMILIES)
    families.update(frontages("embercut"))
    families.update({
        "obj/blocking/waystation-brazier.glb":palette("blocking/"+GROUP,COALS),
        "obj/blocking/fen/medicine-rack.glb":palette("blocking/"+GROUP,SHELVES),
        "obj/blocking/embercut/wash-stones.glb":palette("blocking/talus",(
            "broken-bench","lime-chimneys","shell-slab","fault-line","drip-ledge","quarry-tooth",
            "flint-step","eroded-v","white-hogback","mill-face","spoil-foot","book-ends")),
        "obj/blocking/terrace/wire-mast.glb":palette("blocking/galleries",(
            "wire-fork","kite-pole","bracket","triplet","gull-wing","copper-arm")),
        "obj/blocking/fen/lamp-post.glb":palette("blocking/poolside",(
            "ferryman","cutters-glass","storm-cage")),
    })
    distribute(rows,families)
    sample=terrain_sampler("embercut")
    # Small groups at the mouths of the stalls and around the well.
    yards=[
        (48,52,41),(53,54,12),(71,64,47),(84,64,88),(110,67,27),
        (119,73,51),(78,83,122),(90,95,33),(107,96,161),(126,101,61),
        (137,113,38),(143,122,95),(122,117,44),(551,439,13),(884,838,95),
    ]
    trades=("weigh-pans","sample-box","tool-sling","kiln-hods","stacked-boards",
            "survey-chain","core-samples","split-round","saw-dust","hollow-cut")
    plants=("down-thyme","chalk-star","cinder-mallow","goatsbeard","lime-campion",
            "golden-mat","downland-rattle","spoon-fern","cotton-weed")
    for i,(x,z,yaw) in enumerate(yards):
        for j,(kit,group) in enumerate(((trades,"downland"),(plants,"downland"),
                                       (GRAVEL,"wayside"),(KERBS,"wayside"),(tuple(STONES),"banks"))):
            turn=i*1.57+j*2.37
            a,b=round(x+(1+.21*j)*cos(turn),3),round(z+1.15*sin(turn),3)
            place(rows,sample,"decor/"+group,kit[i%len(kit)],a,b,yaw+47*j,.82+.1*(i%4))
