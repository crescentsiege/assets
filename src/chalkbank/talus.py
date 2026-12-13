"""The white cut, its flint seams and the wharf's different lifting frames."""
from math import sin, cos

from works import Bedding, SIZES, Shipyard, spar, export, OAK, IRON, SLATE, BRONZE, ROPE, PAINT
from basin import ground
from banks import STONES, small_shape, plants, Plants, TEXTURE
from shapes import STONE
from verges import FAMILIES, distribute, palette, place

BED = "obj/blocking/chalkbank/bedding.ktx2"
WORKS = "obj/blocking/chalkbank/cut-yard.ktx2"

# Each column is (centre x, centre z, radius x, radius z, height, undercut).
# The jagged margins leave two visible faces of each successive bedding plane.
OUTCROPS = {
    "broken-bench": [(-1.32,.2,.72,.72,.64,.1),(-.26,-.09,.73,.62,1.19,-.21),(.79,.17,.73,.66,.82,-.13)],
    "lime-chimneys": [(-1.42,.08,.46,.62,1.48,.09),(-.76,.16,.38,.62,1.15,.16),(.26,.03,.72,.73,.75,-.04),(1.09,.2,.34,.59,.57,-.18)],
    "shell-slab": [(-.32,0,1.77,.78,.64,.23),(-.62,.21,1.14,.58,.97,.17)],
    "fault-line": [(-1.2,.04,.91,.79,1.24,-.19),(.57,.12,.81,.72,.89,.24)],
    "drip-ledge": [(-.25,.35,1.68,.54,1.19,.16),(-.9,-.31,.97,.37,.6,.06),(.74,-.34,.61,.38,.49,.03)],
    "quarry-tooth": [(-1.34,.15,.71,.72,.53,-.1),(-.54,0,.58,.65,.91,-.12),(.16,.14,.48,.67,1.45,.03),(.86,-.08,.53,.69,.69,-.12)],
    "flint-step": [(-.28,0,1.73,.73,.41,.04),(-.71,.18,1.25,.62,.78,.09),(-1.24,.31,.76,.48,1.08,.02)],
    "eroded-v": [(-1.47,.05,.57,.75,1.41,-.24),(-.5,.05,.64,.63,.68,-.12),(.47,0,.62,.67,.97,.09),(1.1,.15,.38,.64,1.23,.17)],
    "white-hogback": [(-.31,0,1.76,.73,.91,-.12),(.29,.04,.84,.64,1.27,.11)],
    "mill-face": [(-1.27,.23,.78,.66,1.05,-.06),(-.06,-.05,.73,.64,1.04,.05),(.98,.1,.46,.72,1.19,-.19)],
    "spoil-foot": [(-1.48,.34,.51,.51,.59,.12),(-.71,-.24,.86,.44,.64,.16),(-.24,.3,.79,.56,1.01,-.14),(.74,.01,.73,.63,.56,.08)],
    "book-ends": [(-1.28,0,.79,.71,1.19,.14),(.62,.1,.81,.77,1.3,-.12),(-.33,.42,.38,.42,.49,.06)],
}


def ledge(m, group):
    for i,(x,z,w,d,h,lean) in enumerate(group):
        m.loft([(-.35,x,z,.94*w,.9*d),(.16,x,z,w,d),
                (.58*h,x+lean*.3,z,.8*w,.82*d),(.68*h,x+lean*.4,z,.93*w,.96*d),
                (.93*h,x+lean,z+.05,.79*w,.78*d),(h,x+lean,z,.68*w,.69*d)],5+i,STONE)
    yield
    for x,z,w,d,h,lean in group:
        for side in (-1,1):
            u,v = x-.17*w,z+side*.79*d
            m.loft([(-.24,u,v,.44*w,.21),(.19*h,u,v,.39*w,.16),
                    (.31*h,u+.06,v,.25*w,.11)],5,STONE)
    yield


# Wild thyme, white campion and seed heads break the dusty shelves in summer.
HERBS = {
    "down-thyme": ("clover",.19,.044,[(-.74,.17,.17,4),(-.27,-.16,.24,6),(.34,.11,.16,7),(.86,.33,.23,4)]),
    "chalk-star": ("daisy",.21,.021,[(0,0,.41,13)]),
    "cinder-mallow": ("cup",.34,.058,[(-.8,-.11,.4,4),(-.31,.17,.58,6),(.25,-.1,.79,6),(.64,-.24,.92,4)]),
    "goatsbeard": ("grain",.18,.014,[(-.47,-.1,.57,5),(.17,.1,.87,8),(.61,.21,1.15,4)]),
    "lime-campion": ("daisy",.32,.033,[(-.68,0,.75,5),(-.27,.09,.35,4),(.28,0,.31,3),(.71,-.1,.72,6)]),
    "golden-mat": ("cup",.16,.024,[(-.4,.16,.21,7),(.28,.14,.28,8),(.1,-.4,.19,6)]),
    "downland-rattle": ("spike",.18,.027,[(-.34,.03,.92,5),(.13,.1,1.12,5),(.52,-.12,.68,4)]),
    "spoon-fern": ("fern",.54,.036,[(-.37,.28,.47,5),(.34,-.22,.45,6)]),
    "cotton-weed": ("clover",.38,.041,[(-.8,-.22,.41,4),(-.19,.28,.61,9),(.42,.03,.51,6)]),
}

# Each frame's two supports, projecting beam, and type of purchase.
FRAMES = {
    "shear-legs": [(-1.22,0,0,5.9),(1.22,0,0,5.9),(0,5.6,2.94,5.8),"basket"],
    "swan-neck": [(-.78,0,-.65,4.8),(-.11,0,.82,3.4),(-.69,4.14,2.55,6.13),"block"],
    "twin-jib": [(-1.21,0,-1.21,4.76),(1.21,0,1.21,4.76),(-2.37,4.69,2.37,4.69),"pair"],
    "horse-frame": [(-1.3,0,-.96,4.39),(1.3,0,.96,4.39),(-1.76,4.24,1.99,4.24),"tray"],
    "king-post": [(-.16,0,-.16,6.4),(1.18,0,-.16,3.1),(-1.44,4.5,3.22,4.5),"basket"],
    "quay-sweep": [(-.92,0,-.92,5.18),(1.14,0,-.84,3.41),(-1.66,4.38,2.99,6.08),"tray"],
    "step-derrick": [(-1.28,0,-.19,4.84),(1.15,0,.71,3.67),(-.43,4.21,2.69,5.44),"block"],
}


def hoist(m, profile):
    a,b,jib,load = profile
    x,h,u,v = jib
    m.box(0,-.4,0,3.1,.74,2.6,SLATE)
    for z in (-.51,.51):
        for base,_,end,top in (a,b):
            spar(m,(base,.32,z),(end,top,z),.15,OAK)
        spar(m,(x,h,z),(u,v,z),.15,OAK)
        for base,_,end,top in (a,b):
            mid = .23 if base < -.5 else .77
            spar(m,(end,top-.53,z),(x+mid*(u-x),h+mid*(v-h),z),.094,IRON)
    for base,_,end,top in (a,b):
        spar(m,(end,top-.17,-.72),(end,top-.17,.72),.14,OAK)
    for t in (0,.5,1):
        px,py = x+t*(u-x),h+t*(v-h)
        spar(m,(px,py,-.69),(px,py,.69),.115,PAINT)
    yield
    for dx,dy in ([(u,v),(x,h)] if load=="pair" else [(u,v)]):
        y = dy-1.68
        for z in (-.43,.43):
            spar(m,(dx,dy,z),(dx,y,0),.035,ROPE)
        if load=="basket":
            m.loft([(y-.55,dx,0,.3,.31),(y,dx,0,.55,.55)],10,OAK)
            m.loft([(y-.11,dx,0,.54,.55),(y,dx,0,.57,.57)],10,IRON)
        elif load=="tray":
            for z in (-.58,.58):
                spar(m,(dx,y,0),(dx,y-.6,z),.038,ROPE)
            m.box(dx,y-.67,0,.73,.11,1.44,OAK)
        else:
            m.box(dx,y-.37,0,.28,.42,.21,BRONZE)
            m.loft([(y-.53,dx,0,.11,.12),(y-.31,dx,0,.16,.16)],8,IRON)
    yield
    spar(m,(-.64,1.39,0),(.64,1.39,0),.31,OAK,12)
    for dx in (-.73,.73):
        spar(m,(dx,1.39,0),(dx+.11,1.39,0),.44,IRON,12)
        m.box(dx,.27,0,.21,1.11,.28,OAK)
    yield


def build():
    for name, group in OUTCROPS.items():
        export("talus",name,lambda m: ledge(m,group),
               lambda m: m.box(-.31,-.18,.08,3.55,1.31,1.57,STONE),BED,Bedding())
    for name, profile in HERBS.items():
        m = Plants()
        small_shape(name,m,plants(m,*profile),TEXTURE,group="downland")
    w,h,d = SIZES["wharf-crane"]
    for name,profile in FRAMES.items():
        export("talus",name,lambda m: hoist(m,profile),
               lambda m: m.box(0,-.3,0,w,h+.3,d,SLATE),
               WORKS,Shipyard())


    for name, group in CHIPS.items():
        mesh = Bedding()
        small_shape(name,mesh,ledge(mesh,group),BED,"downland")
    for name in YARD:
        mesh = Shipyard()
        small_shape(name,mesh,tools(mesh,name),WORKS,"downland")


CHIPS = {
    "tailings": [(-.43,0,.41,.32,.29,.06),(.19,.14,.36,.39,.32,-.07),(.59,-.1,.24,.26,.24,.03)],
    "saw-dust": [(-.67,.21,.21,.31,.23,-.04),(-.36,-.16,.24,.25,.27,.03),(.08,.01,.36,.31,.33,.06),(.5,.23,.25,.23,.28,.05)],
    "core-samples": [(-.42,0,.18,.23,.41,.03),(0,0,.19,.21,.34,.07),(.39,0,.19,.22,.38,-.02)],
    "split-round": [(-.27,.1,.38,.44,.41,-.11),(.29,0,.27,.44,.27,.06)],
    "spilled-lime": [(-.19,0,.69,.42,.34,-.08),(.44,.24,.46,.22,.25,.09),(.72,-.21,.26,.21,.31,.06)],
    "hollow-cut": [(-.72,0,.41,.31,.39,-.05),(-.28,.3,.25,.24,.32,-.08),(.14,.39,.23,.22,.26,.08),(.53,.17,.3,.29,.36,.01)],
}

YARD = ("weigh-pans","sample-box","survey-chain","stacked-boards","kiln-hods","tool-sling")


def tools(m,name):
    if name=="weigh-pans":
        for x,h in ((-.31,.23),(.34,.34)):
            m.loft([(-.12,x,0,.13,.14),(h-.06,x,0,.32,.31),(h,x,0,.34,.33)],10,BRONZE)
        yield
        for x in (-.31,.34):
            spar(m,(x-.16,.11,0),(x+.59,.39,0),.042,OAK)
    elif name=="sample-box":
        m.box(0,-.13,0,1.21,.27,.72,OAK)
        for x in (-.57,.57):
            m.box(x,.14,0,.07,.23,.72,PAINT)
        for z in (-.33,.33):
            m.box(0,.14,z,1.14,.22,.07,PAINT)
        yield
        for x in (-.34,0,.34):
            m.loft([(.14,x,0,.15,.2),(.37,x,0,.14,.2),(.44,x,0,.11,.12)],6,SLATE)
    elif name=="survey-chain":
        for x in (-.82,.82):
            m.box(x,-.17,0,.14,.68,.12,OAK)
            m.box(x,.51,0,.16,.065,.15,PAINT)
        yield
        for i in range(8):
            def point(k):
                return (-.82+.205*k,.21+.21*((k-4)/4)**2,0)
            spar(m,point(i),point(i+1),.027,IRON,6)
            if i%2:
                m.box(point(i)[0],point(i)[1]-.14,0,.08,.15,.055,BRONZE)
    elif name=="stacked-boards":
        for x in (-.62,.62):
            m.box(x,-.16,0,.13,.24,.74,OAK)
        for i in range(3):
            for z in (-.18,.18):
                m.box(.07*sin(i),.08+i*.09,z,1.82,.081,.33,OAK)
        yield
        for x in (-.54,.54):
            m.box(x,0,0,.08,.37,.72,ROPE)
    elif name=="kiln-hods":
        for x,z in ((-.36,0),(.26,.11),(.09,-.32)):
            m.loft([(-.17,x,z,.14,.16),(.32,x,z,.23,.24),(.36,x,z,.25,.26)],7,OAK)
        yield
        for i in range(5):
            m.loft([(.34,.26+.11*sin(i*2),.11+.13*cos(i*2),.09,.08),
                    (.44+.04*cos(i),.26+.11*sin(i*2),.11+.13*cos(i*2),.057,.05)],5,IRON)
    else:
        for x in (-.46,.46):
            m.box(x,-.13,0,.12,.39,.36,OAK)
        for k in range(3):
            spar(m,(-.81,.33,.13*k-.13),(.78,.27,.13*k-.13),.056,OAK)
        yield
        m.box(0,.17,0,.37,.21,.47,ROPE)
        m.box(-.67,.21,0,.13,.23,.44,PAINT)
    yield


def dress(lines):
    families = dict(FAMILIES)
    families.update({
        "obj/blocking/embercut/wash-stones.glb": palette("blocking/talus",OUTCROPS),
        "obj/decor/spillway/river-stones.glb": palette("decor/banks",STONES),
        "obj/decor/meadow/oxeye-drift.glb": palette("decor/downland",HERBS),
        "obj/blocking/chalkbank/wharf-crane.glb": palette("blocking/talus",FRAMES),
    })
    distribute(lines,families)
    # The first crane is viewed along the jib from the landing. Show
    # both legs of its derrick from that approach, with the block facing
    # water. Move the original to the next stop to retain the whole kit.
    refs = [i for i,line in enumerate(lines) if line.startswith("shape")
            and ("/wharf-crane.glb" in line or "/talus/step-derrick.glb" in line)]
    if len(refs)>1:
        i = refs[0]
        j = next(k for k in refs if "/talus/step-derrick.glb" in lines[k])
        lines[i],lines[j] = lines[j],lines[i]
    for name,sites in {
        "tailings": [(49.7,37.4,105),(82.9,102.7,24),(111,136.3,81),(160.3,111.9,30)],
        "saw-dust": [(48.9,38.5,145),(84.6,103.6,79),(164.4,113.2,117),(132,160,27)],
        "core-samples": [(54.3,45.2,15),(84.9,102.7,19),(175.8,182.6,11)],
        "split-round": [(110,134.5,153),(161.3,110.8,36),(85.1,101.7,87)],
        "spilled-lime": [(50,36.8,51),(107.1,132.9,154),(166.6,112.5,91),(164.7,113.5,24)],
        "hollow-cut": [(78.7,99.2,71),(108.7,132.6,81),(161.9,112.2,15),(173.9,185.4,66)],
        "weigh-pans": [(51.6,46.2,61),(156.8,110.7,47)],
        "sample-box": [(52.2,45.1,13),(83.1,101.8,41),(174.6,184,105)],
        "survey-chain": [(83.7,101.3,168),(86.1,104.2,83),(176.7,182.1,14),(179,182.8,18)],
        "stacked-boards": [(46.9,39.1,51),(55.2,46.7,16),(110,136.5,64),(168.5,111.3,82)],
        "kiln-hods": [(50.1,38.8,113),(158,113.7,13),(162.7,112.8,57),(164.1,113.8,61)],
        "tool-sling": [(49.3,39.4,36),(106.2,134.6,111),(159.3,113.3,15)],
        "lime-campion": [(81.7,100.6,36),(87.4,104.4,114),(173.4,186.2,5),(131.2,158.8,25)],
        "golden-mat": [(82,101.2,151),(174.2,187,34),(129,159,67),(97,79.4,78)],
        "goatsbeard": [(79.6,99,1),(87.8,104.6,12),(107,133.1,37),(95.9,79.3,56)],
        "chalk-star": [(131.1,158.2,8),(133.3,158.8,32),(96.4,80.2,45),(157.5,113.6,2)],
        "spoon-fern": [(57.5,44.9,78),(87.3,103.5,160),(174.8,187.3,23),(97.2,80.1,3)],
    }.items():
        for x,z,angle in sites:
            place(lines,ground,"decor/downland",name,x,z,angle)


if __name__ == "__main__":
    build()
