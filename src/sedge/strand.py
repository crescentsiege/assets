"""The ferry shore. Water-worn crags, willow curtains and the work of the net lofts."""
from math import atan2, cos, sin, pi

from fittings import Shipyard, spar, OAK, IRON, ROPE, BRONZE, PAINT, SLATE
from bank_dressing import ShakeRoof
from banks import REEDS, STONES, small_shape
from shapes import BARK, LEAF, STONE, WOOD, CLOTH, WINDOW, export
from sheds import WEATHER, loft
from verges import FAMILIES, distribute, palette, place
from woodlot import broadleaf
from canopy import FRESH, Tree
from escarpment import Bedding, ATLAS as BEDROCK, SHALE, SHADE, OCHRE, TURF
from land import bank, ground

YARD = "obj/blocking/sedge/shipwright.ktx2"

# Elliptic sections of exposed bedrock. Long axis tracks the outcrop's fracture.
# x, z, half-width, half-depth, height, sideways shear and taper of each crest.
CRAGS = {
    "keel": [(0,0,1.09,.59,.7,.19,.21),(-.44,.39,.58,.31,.27,-.04,.37)],
    "torn-fin": [(-.4,0,.62,.69,.83,-.27,.19),(.45,0,.6,.53,.56,-.1,.16)],
    "whaleback": [(0,0,1.03,.66,.51,.04,.65),(.41,.07,.48,.52,.69,.04,.36)],
    "cormorant": [(-.62,.1,.49,.49,.93,.23,.56),(.18,0,.66,.67,.48,.11,.34),(.73,-.25,.36,.36,.29,.16,.34)],
    "saw-ridge": [(-.73,0,.39,.54,.45,-.12,.23),(-.06,0,.43,.65,.72,-.21,.25),(.58,0,.49,.58,.86,-.2,.27)],
    "flat-iron": [(0,.14,1,.57,.39,-.1,.83),(-.25,-.37,.7,.34,.51,.05,.68)],
    "wedges": [(-.6,-.22,.48,.44,.64,-.18,.6),(.37,-.21,.65,.41,.42,-.2,.63),(0,.3,.94,.38,.31,.08,.81)],
    "high-edge": [(0,.3,1.01,.36,.74,.16,.71),(-.41,-.24,.63,.41,.45,.19,.45),(.62,-.31,.41,.4,.33,-.13,.61)],
    "tide-pool": [(-.83,0,.28,.59,.39,.09,.49),(.71,0,.41,.57,.5,-.11,.52),(0,.47,.79,.24,.28,.04,.74),(0,-.45,.71,.19,.21,.01,.5)],
    "twin-shoulders": [(-.51,-.18,.61,.51,.75,.06,.57),(.52,.16,.58,.51,.86,-.13,.41)],
}


class Shingle(Bedding):
    def loft(self,rows,sides,mat):
        # Follow the grain along each fin. Split the top and sides to keep
        # the strata in the rock face and the small turf caps on top.
        def ring(row):
            y,x,z,w,d=row
            return [(x+w*sin(t),y+.064*cos(2*t)+.052*sin(3*t),z+d*cos(t))
                    for t in (i*2*pi/sides for i in range(sides))]
        levels=[ring(row) for row in rows]
        for j,(low,high) in enumerate(zip(levels,levels[1:])):
            for i in range(sides):
                self.facet([low[i-1],low[i],high[i],high[i-1]],
                           (SHADE,SHALE,OCHRE)[j],(.13+.1*i,.29+.16*j))
        top=levels[-1]
        y,x,z,_,_=rows[-1]
        for i in range(sides):
            self.facet([top[i-1],top[i],(x,y+.041,z)],
                       TURF if sides%2 else SHALE,(.37,.5))


def escarpment(m, stones):
    for i,(x,z,w,d,h,slope,taper) in enumerate(stones):
        m.loft([(-.35,x,z,.91*w,.91*d),(.08,x,z,w,d),
                (.68*h,x+.53*slope,z,.82*w,.76*d),
                (h,x+slope,z-.06,w*taper,d*taper)],6+i,SLATE)
    yield
    for x,z,w,d,h,slope,taper in stones:
        m.loft([(-.19,x,z-.69*d,w*.44,d*.31),(.27*h,x,z-.67*d,w*.34,d*.34),
                (.39*h,x+.26*slope,z-.61*d,w*.29,d*.25)],5,SLATE)
    yield


WILLOWS = {
    "pool-willow": (3.8,.17,[(-1.1,0,5.6,1.61,2.75),(1.3,.28,5,1.33,2.4),(0,-1.31,4.8,1.7,2.11)]),
    "flood-comb": (3.3,-.25,[(-2,.1,5.2,1.45,1.7),(-.5,-.41,5,1.3,1.92),(1,.1,4.8,1.6,1.97)]),
    "punt-shade": (4.1,.48,[(1,.48,6.8,2,2.3),(2.75,0,5.7,1.38,1.9),(-.82,-.77,5.35,1.44,2)]),
    "river-braid": (4.6,0,[(-1.86,.31,6.4,1.68,2.4),(0,0,7.8,1.51,2.89),(1.41,-.41,6.6,1.71,2.68),(0,1.27,5.4,1.27,2.56)]),
    "night-roost": (4.7,-.4,[(-.7,-.42,7.89,1.59,3.12),(.7,.45,5.74,1.53,2.61)]),
    "storm-willow": (2.9,.35,[(.71,-.43,4.2,1.37,2),(-.74,.42,3.7,1.42,1.69),(1.85,.31,3.82,1.21,1.65)]),
}


class Willow(Tree):
    def loft(self,rows,sides,mat):
        first = len(self.positions)
        super().loft(rows,sides,mat)
        if mat != LEAF:
            return
        # Give each quarter of the crown its own leaf scale. Fold the
        # texture at a shared row of twigs so the seams meet exactly.
        for j in range(len(rows)):
            for k in range(sides+1):
                u = (1-abs(k%4-2)/2)*.86+.07+.052*sin(1.7*j+k*pi/2)
                self.uv[first+j*(sides+1)+k] = self.map_uv(LEAF,u,1-j/(len(rows)-1))


def tassels(m,index):
    # Deep green beneath the spreading arms, pale new growth on top.
    for n,(vertex,a,b,j) in enumerate(m.shoots):
        x,y,z = m.positions[vertex]
        theta = atan2(z-b,x-a)+.29*cos(2*n+index)
        u,v = cos(theta),sin(theta)
        depth = .51+.18*sin(n*1.35+index)
        width = .34+.09*sin(n*2.2-index)
        fall = .61+.25*cos(n+index)-.09*(j-2)
        slot = FRESH if j==3 and n%3 else LEAF
        top = (x-.09*u,y+.36,z-.09*v)
        end = (x+.59*depth*u,y-fall,z+.59*depth*v)
        ring = []
        for k in range(4):
            angle = k*pi/2+.22*sin(n+index)
            h = y-.13+.09*cos(angle+n)
            dx,dz = depth*(.23+.84*cos(angle)),width*sin(angle)
            ring.append((x+dx*u-dz*v,h,z+dx*v+dz*u))
        for k in range(4):
            left,right = ring[k-1],ring[k]
            m.simple_face((top,right,left),slot,((.51,.06),(.83,.46),(.17,.46)))
            m.simple_face((end,left,right),slot,((.47,.96),(.17,.46),(.83,.46)))


def willow(m, design, index):
    """Forked crowns with long pendent sprays, a flared base and wet runners."""
    from canopy import skirts
    from shapes import Surface

    yield from broadleaf(m, design)
    tips = []
    count = 5 if len(design[2]) == 4 else 6
    for i,(x,z,y,w,d) in enumerate(design[2]):
        for k in range(count):
            a = .37*index+i+2*pi*k/count
            u,v = .84*w*cos(a),.72*w*sin(a)
            # Drape tapered bundles from the crown, arching outwards first.
            drop = min(y-1.39, d*(.83+.39*cos(3*a)+.15*sin(5*a)))
            bottom = y-drop
            width = .19+.063*sin(a*2.4)
            bend = .21*sin(i+3*k+index)
            tip = (x+1.17*u-bend,bottom,z+1.19*v)
            Surface.loft(m,[
                (bottom,tip[0],tip[2],.045,.042),
                (y-.59*drop,x+1.16*u,z+1.16*v,width,.84*width),
                (y-.17*drop,x+1.07*u,z+1.09*v,.32,.28),
                (y+.16,x+.83*u,z+.83*v,.18,.16)],4,LEAF)
            tips.append((tip,a,x+1.16*u,z+1.16*v,y-.59*drop))
    yield
    tassels(m,index)
    for j,((x,y,z),a,u,v,h) in enumerate(tips):
        for k in range(3):
            t = .42*k
            m.leaf(x+(u-x)*t,y+(h-y)*t,z+(v-z)*t,a+2.42*k,
                   .14+.08*sin(k+j),.067,-.39-.13*cos(a+k),FRESH if k%3 else LEAF)
    skirts(m, 52781+index)
    # Keep the root fan level and vary the pull of the wind above the fork.
    lean = (.10,.17,.085,-.083,.14,-.17)[index]
    for i,(x,y,z) in enumerate(m.positions):
        m.positions[i] = (x+lean*max(0,y-1.75),y,z)
    yield


SHEDS = ("float-loft","line-house","tally-shed")


def workshop(m, name):
    structure = loft(m)
    next(structure)
    if name == "float-loft":
        m.box(0,4.7,0,1.48,1.36,2.62,WOOD)
        m.box(0,6.06,0,1.73,.17,2.95,WOOD)
        for side in (-1,1):
            m.box(0,5.28,side*1.35,.91,.59,.09,WINDOW)
            for k in range(5):
                x = side*(.61+k*.38)
                y = 2.8-.28*sin(k*pi/4)
                m.loft([(y-.14,x,2.24,.06,.06),(y,x,2.24,.15,.15),(y+.13,x,2.24,.07,.07)],6,WOOD)
                m.box(x,y+.1,2.24,.027,3.12-y,.027,WOOD)
    elif name == "line-house":
        for z in (-1.62,1.62):
            m.box(0,5.17,z,.14,1.61,.16,WOOD)
            m.box(0,6.25,z,2.44,.12,.13,WOOD)
            for x in (-1,-.52,.52,1):
                m.box(x,5.14+.28*x,z,.32,1.13-.28*x,.05,CLOTH)
        for sign in (-1,1):
            m.box(sign*1.5,2.7,2.36,1.69,.16,.79,WOOD)
    else:
        for side in (-1,1):
            m.box(side*1.9,3.53,1.37,1.32,.92,1.29,WOOD)
            m.box(side*1.9,4.45,1.37,1.51,.17,1.42,WOOD)
            m.box(side*1.9,3.61,2.04,.85,.69,.09,WINDOW)
        m.box(0,2.41,2.46,2.17,.17,1.16,CLOTH)
        m.box(0,3.6,2.12,1.03,.61,.09,WOOD)
    yield
    yield from structure


def coil(m,x,z,y,r):
    for i in range(10):
        a,b = i*pi/5,(i+1)*pi/5
        spar(m,(x+r*cos(a),y,z+r*sin(a)),(x+r*cos(b),y,z+r*sin(b)),.041,ROPE,5)


SHORE = ("spliced-line","coiled-hawser","torn-weel","reed-sheaves",
         "skid-logs","bent-tiller","float-string","lost-pallet","net-weights")


def litter(m,name):
    if name in ("spliced-line","coiled-hawser"):
        for i in range(3):
            coil(m,-.16,0,.04+i*.074,.37-i*.035)
        yield
        if name == "spliced-line":
            coil(m,.47,.14,.05,.21)
            spar(m,(.18,.2,0),(.53,.04,-.03),.047,ROPE)
        else:
            for x in (-.51,.21):
                m.box(x,-.12,0,.13,.46,.14,OAK)
            spar(m,(-.51,.307,0),(.21,.307,0),.049,IRON)
    elif name == "torn-weel":
        for i in range(10):
            a = i*pi/5
            spar(m,(-.44,.21+.23*cos(a),.23*sin(a)),(.39,.21+.14*cos(a),.14*sin(a)),.024,OAK,5)
        yield
        for x,r in ((-.43,.23),(.02,.18),(.36,.14)):
            for i in range(10):
                a,b = i*pi/5,(i+1)*pi/5
                spar(m,(x,.21+r*cos(a),r*sin(a)),(x,.21+r*cos(b),r*sin(b)),.023,ROPE,5)
    elif name in ("reed-sheaves","skid-logs"):
        n = 4 if name=="reed-sheaves" else 2
        for i in range(n):
            for k in range(n-i):
                z = (k-.5*(n-i-1))*.5/n
                y = (i+.32)*.49/n
                spar(m,(-.75+.1*cos(k),y,z),(.74+.14*sin(k+i),y,z),.24/n,OAK,7)
        yield
        for x in (-.46,.42):
            for sign in (-1,1):
                spar(m,(x,.49,0),(x,0,sign*.31),.041,ROPE)
    elif name=="bent-tiller":
        spar(m,(-1,.01,-.1),(.34,.17,0),.087,OAK)
        spar(m,(.34,.17,0),(.84,.1,.21),.1,OAK)
        m.box(-.73,.04,-.1,.54,.11,.34,PAINT)
        yield
        m.box(.37,.12,.07,.16,.15,.23,IRON)
    elif name=="float-string":
        for k in range(7):
            x,z = -.84+.28*k,.29*sin(k)
            m.loft([(-.07,x,z,.077,.077),(.14,x,z,.14,.127),(.27,x,z,.07,.07)],7,BRONZE if k%2 else PAINT)
        yield
        for k in range(6):
            x = -.84+.28*k
            spar(m,(x,.11,.29*sin(k)),(x+.28,.11,.29*sin(k+1)),.025,ROPE)
    elif name=="lost-pallet":
        for x in (-.44,.48):
            m.box(x,-.08,0,.14,.17,.94,OAK)
        for k in (0,1,3,4):
            m.box(0,.09,-.38+.19*k,1.18,.064,.155,OAK)
        yield
        spar(m,(-.51,.16,-.37),(.54,.16,.39),.048,IRON)
    else:
        for x,z in ((0,0),(.31,-.06),(-.36,.13),(-.31,-.27)):
            m.loft([(-.05,x,z,.18,.15),(.11,x,z,.15,.15),(.25,x,z,.085,.091)],6,SLATE)
        yield
        coil(m,0,0,.085,.48)
    yield


def build():
    import rigging
    rigging.build()
    for name,profile in CRAGS.items():
        export("strand",name,lambda m: escarpment(m,profile),
               lambda m: m.box(0,-.18,0,2.12,.64,1.38,STONE),BEDROCK,Shingle())
    from canopy import ATLAS
    for index,(name,design) in enumerate(WILLOWS.items()):
        export("strand",name,lambda m: willow(m,design,index),
               lambda m: m.loft([(-.3,0,0,.38,.38),(5,0,0,.66*.38,.66*.38)],8,BARK),
               ATLAS,Willow())
    for i,name in enumerate(SHEDS):
        export("strand",name,lambda m: workshop(m,name),
               lambda m: m.box(0,-.28,0,5.11,3.7,4.13,STONE),WEATHER,ShakeRoof(i))
    for name in SHORE:
        m = Shipyard()
        small_shape(name,m,litter(m,name),YARD,group="strand")


if __name__ == "__main__":
    build()


def dress(zone):
    # Retain the original collision hulls. The outcrops use bedrock, leaving
    # Bellwater's dressed stone at the tower. Willow crowns mark the water.
    families = dict(FAMILIES)
    trees = "obj/blocking/forest/forked-beech.glb"
    families[trees] = palette("blocking/strand",WILLOWS) + families[trees][:11]
    families.update({
        "obj/blocking/tower/fallen-ashlar.glb": palette("blocking/strand",CRAGS),
        "obj/blocking/lockyard/net-shed.glb": palette("blocking/strand",SHEDS),
        "obj/decor/sedge/reed-bed.glb": palette("decor/banks",REEDS),
        "obj/decor/spillway/river-stones.glb": palette("decor/banks",STONES),
        "obj/decor/meadow/oxeye-drift.glb": palette("decor/banks",
            ["water-flags","wet-dock","ochre-panicle","fan-sedge"]),
    })
    distribute(zone,families)
    # Gear left beside the capstan and the shed steps.
    for name, x, z, turn in [
        ("coiled-hawser",28.1,44.3,38), ("spliced-line",26.5,42.1,86),
        ("net-weights",20.8,43.6,16), ("torn-weel",21.5,42.7,49),
        ("float-string",22.7,42.8,162), ("lost-pallet",83.2,54.6,144),
        ("bent-tiller",86,54.7,149), ("reed-sheaves",89.1,54.9,31),
        ("skid-logs",93.8,58.4,33), ("torn-weel",95.8,58.7,27),
        ("net-weights",96.7,58.8,35), ("spliced-line",90.4,67.7,16),
        ("float-string",93.7,39.7,49), ("coiled-hawser",91.3,35.9,55),
        ("skid-logs",90.8,36.7,105), ("reed-sheaves",94.2,40.6,62),
    ]:
        place(zone,ground,"decor/strand",name,x,z,turn)
    # The landing, the ford and the water gauge break up this line of sedges.
    for x, offset, turn, name in [
        (16,1,4,"water-flags"),(17.2,.8,23,"velvet-rush"),(18,1.4,5,"wet-dock"),
        (27,.6,175,"round-rush"),(28.4,1.2,153,"ferry-shingle"),(30,.9,12,"sickle-reed"),
        (34.8,1.5,172,"fan-sedge"),(36,1.2,11,"vein-chips"),(37.3,.8,4,"water-flags"),
        (38.4,1.2,171,"velvet-rush"),(40.8,.5,29,"round-rush"),(42,.9,19,"ferry-lily"),
        (43.5,1.4,13,"stepping-fan"),(45,.7,6,"fan-sedge"),(46.3,.83,161,"sickle-reed"),
        (56,1.9,8,"wet-dock"),(57,1.3,12,"twin-caps"),(58.5,1.1,17,"ochre-panicle"),
        (64,.9,5,"velvet-rush"),(65.2,1.1,21,"water-flags"),(66.4,1.5,7,"ferry-shingle"),
        (85.8,1.3,174,"split-flake"),(87,.8,8,"round-rush"),(88,1,10,"fan-sedge"),
        (92.6,.85,166,"water-flags"),(93.7,1.2,139,"sickle-reed"),(95,1,167,"wet-dock"),
        (101.6,1,165,"ferry-shingle"),(103,.8,156,"velvet-rush"),(104.4,1.3,169,"fan-sedge"),
        (115.3,.96,150,"round-rush"),(116.9,1.2,167,"wet-dock"),
    ]:
        place(zone,ground,"decor/banks",name,x,round(float(bank(x))+offset,3),turn)
    for x,z,turn,name in [
        (46,90,66,"buried-fin"),(47,92,41,"low-crown"),(48.5,92.6,142,"spear-dock"),
        (48.2,93.7,2,"crown-fern"),(50,91.7,61,"ditch-fern"),(52,92.5,13,"split-flake"),
        (48.6,62.8,47,"crown-fern"),(49.4,63.1,36,"broom-grass"),(50.7,64.2,7,"field-oats"),
        (57,62.9,90,"ditch-fern"),(59.4,65.3,44,"crown-fern"),(64,62.1,154,"hare-foot"),
        (109.3,34,85,"vein-chips"),(108.8,32.7,71,"split-flake"),(111.6,33.1,66,"twin-caps"),
        (111.2,31.4,83,"ferry-shingle"),(107.9,29.4,112,"low-crown"),
    ]:
        place(zone,ground,"decor/banks",name,x,z,turn)
