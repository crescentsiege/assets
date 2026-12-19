"""Bellrest's buildings, orchard rows, slopes, lake rim and walkable ground."""
from functools import lru_cache
import math
import random
import struct

import numpy as np
from PIL import Image, ImageDraw

import land
from land import P, ground
import landmarks
import wayposts
import orchard
import reeds
import dressings
import smithing
import headlands
from zones.boundaries import close_band, wall
from check_reach import collision_mesh
from check_sedge import reachable
from woodlot import FIR, BEECH, COPSE

RESIDENTS = {
    205: ("Lio", "Bell keeper", 259, 250), 202: ("Tavi", "Guard captain", 279, 237),
    201: ("Pella", "Merchant", 222, 252), 203: ("Orin", "Smith", 295, 258),
    204: ("Ves", "Healer", 231, 277), 206: ("Enna", "Innkeeper", 278, 279),
    207: ("Sen", "Gatherer", 224, 239), 217: ("Nara", "Scout", 293, 222),
}
CAMPS = {
    302: [(198,238),(279,205),(306,231),(313,273)],
    301: [(201,280),(157,231),(311,329),(226,204)],
    305: [(150,282),(160,209),(370,229),(185,326)],
    304: [(339,335),(304,357),(195,174),(163,302)],
    306: [(327,101),(183,103),(419,180),(211,415)],
    307: [(256,103)],
    308: [(390,141),(123,380),(397,369),(309,427)],
}
START = (256,246)
SEED = 43042


def family(directory):
    return [directory+'/'+p.stem for p in sorted((P/'obj'/directory).glob('*.glb'))]


@lru_cache(None)
def hull(shape):
    verts = collision_mesh(P/shape).reshape(-1,3)
    # Use the walls and posts for ground clearance. The projecting roofs
    # above them still intercept the camera.
    if shape in ("obj/blocking/stillmere/forge.glb", "obj/blocking/reeds/sen-cottage.glb",
                 "obj/blocking/village/dyers-stall.glb"):
        verts = verts[verts[:,1] < 0]
    return verts.min(axis=0), verts.max(axis=0)


def market_crossing(x, z):
    # Leave bare ground between the north stalls and the walk to the tower.
    return 238 <= x < 243 and 240 <= z < 245


def build():
    landmarks.build()
    smithing.build()
    orchard.models()
    reeds.build()
    dressings.build()
    soil, distant = land.build()
    rng = random.Random(SEED)
    z,x = np.mgrid[.5:512,.5:512]
    walk = land.shore(x,z) > 0
    close_band(walk,56)
    # Keep the original scatter spacing around the orchard. Only
    # objects that are placed should block the player's walk grid.
    playable = walk.copy()
    objects = []
    # Leave room for the camera at the west market and beside Tavi.
    # Centre the two on the north side of the square on single trunk cells.
    young_pears = {(238,250): .49, (238,262): .47, (273,232): .5,
                   (250.5,236.5): .49, (263.5,234.5): .38,
                   # Leave room for the camera on the return from Enna.
                   (262.5,286.5): .59,
                   # A shorter pear under the high camera at the orchard entrance.
                   (345,320): .50}
    def add(name,x,z,scale=1,yaw=0,sink=0,*,reserve_only=False):
        # At the two bends the high camera looks through the branches.
        # Centre the younger trees on their existing trunk cells.
        if (x,z) in ((325,322),(338,320)) and name=="blocking/lakewood/arched-bough":
            x,z,scale = x+.5,z-.5,.54
        if (x,z)==(335,317) and name=="blocking/woodlot/burnt-tip":
            x,z,scale = 335.5,316.5,.48
        # Turn the long limbs away from the high camera on the return
        # from the orchard. Keep the two mature crowns at full size.
        if name=="blocking/lakewood/late-bloom":
            yaw = {(333,314):115, (326,314):150}.get((x,z),yaw)
        if name.startswith("blocking/lakewood/"):
            scale = young_pears.get((x,z),scale)
        a = math.radians(yaw)
        y = float(ground(x,z))-sink
        shape = f"obj/{name}.glb"
        if not reserve_only:
            objects.append(dict(shape=shape,position=[round(x,4),round(y,4),round(z,4)],
                                rotation=[0,round(math.sin(a/2),7),0,round(math.cos(a/2),7)],
                                scale=[round(scale,4)]*3))
        if name.startswith("decor/"):
            return
        lo,hi = hull(shape)
        r = 2+scale*math.hypot(max(-lo[0],hi[0]),max(-lo[2],hi[2]))
        patch = np.s_[max(0,int(z-r)):int(z+r+1),max(0,int(x-r)):int(x+r+1)]
        zz,xx = np.mgrid[patch]+.5
        u = (xx-x)*math.cos(a)-(zz-z)*math.sin(a)
        v = (xx-x)*math.sin(a)+(zz-z)*math.cos(a)
        # Only trunks on a corner need the extra reach to the cell edge.
        corner_tree = (x,z) in young_pears and x == int(x) and z == int(z)
        margin = .49 if name.endswith("pennant") or corner_tree else .25
        clear = ~((u>=lo[0]*scale-margin)&(u<=hi[0]*scale+margin)&
                  (v>=lo[2]*scale-margin)&(v<=hi[2]*scale+margin))
        walk[patch] &= clear
        if not reserve_only:
            playable[patch] &= clear

    add("blocking/twinlight/dawn-bell",265,265)
    add("blocking/twinlight/crown-elm",419,232,3.1)
    clinic = (226,284,141)
    # Each counter faces its lane. Keep the bell, the well and all three
    # character selection marks clear of the spokes.
    for name,x,z,yaw in [
        ("village/covered-well",246,264,20), ("village/dyers-stall",218,249,54),
        ("stillmere/forge",296,272,180), ("stillmere/bank",283,286,-142),
        ("dressings/ves-cottage",*clinic), ("reeds/sen-cottage",218,233,38),
        ("stillmere-streets/awning",303,214,-50),
        # Stand the bread canopy back from the stones. The rear eave
        # used to reach the camera as the player turned west to Pella.
        ("stillmere-streets/bread-canopy",234.875,246.75,25), ("stillmere-streets/fruit-twins",235,233,45),
        ("stillmere-streets/blue-kiosk",267,233,-45), ("stillmere-streets/tea-gables",285,272,-130),
        ("village/green-cottage",241,227,27), ("village/ridge-cottage",269,220,-22),
        ("village/slate-cottage",236,267,130), ("village/green-cottage",269,293,-145),
        ("village/ridge-cottage",290.125,242,-68), ("village/slate-cottage",219,269,110),
        ("stillmere-streets/bale-stall",248,232,15), ("village/saffron-stall",274.75,248.75,-90),
    ]:
        add("blocking/"+name,x,z,1,yaw)
    # Keep the apron at the old base open and retain the seed sequence
    # for the flower beds that follow the market.
    add("blocking/stillmere-streets/bread-canopy",233,247,1,60,reserve_only=True)
    # Keep the camera sweep free of tall grass. Reserving this patch
    # for planting also keeps the seed sequence along the other lanes.
    add("blocking/village/saffron-stall",278,250,1,-60,reserve_only=True)
    # Keep the old cottage yard clear on the turn by Tavi. The verge
    # uses this spacing so the seed sequence on later lanes stays put.
    yard = [("village/slate-cottage",283,230,1,-35),
            ("yards/orchard-ladder",279.88,230.69,.93,-35),
            ("yards/kindling",281,235,.86,10)]
    for name,x,z,scale,yaw in yard:
        add("blocking/"+name,x,z,scale,yaw,reserve_only=True)
    for x,z in [(266,251),(272,246),(277,241),(280.5,240.5)]:
        add("blocking/twinlight/pennant",x,z,1,-24)
    # Keep the plain road flag outside the sightline to the gold
    # star at the north gate, including the approach from Bellrest.
    for x,z in [(247.5,214.5),(262,303)]:
        add("blocking/twinlight/road-pennant",x,z,1,-24)
    add("blocking/twinlight/scout-pennant",300,251,1,-24)
    # Flank the market with two double lamps. Leave the camera room
    # to turn west to Pella from the reed stones and east to Orin.
    # Keep the old lamp base clear for the turn without changing the
    # sequence used to scatter grass farther down the same lane.
    add("blocking/twinlight/west-pennant",230,252,1,64,reserve_only=True)
    for x,z in [(245,252),(236,252),(216,252),(211,251)]:
        add("blocking/twinlight/west-pennant",x,z,1,64)
    pear = ['blocking/lakewood/'+k for k in ('fan-pear','late-bloom','white-crook','foam-tree',
                                               'arched-bough','snow-flower','lantern-pear')]
    # Frame the lane to Enna between the tea stall and the south pear.
    # Keep the red star in sight from Orin and the east approach.
    # The pear beside the tea stall stands south of that sightline.
    for x,z in [(238,250),(250.5,236.5),(263.5,234.5),(275,268),(238,262),(239,279),
                (262.5,286.5),(231,228),(288,268),(269,230),(214,244),(289.5,246.5)]:
        name,scale,yaw = rng.choice(pear),rng.uniform(.8,1.2),rng.randrange(360)
        add(name,x,z,scale,yaw)
    fir = ["blocking/woodlot/"+k for k in FIR]+['blocking/forest/silver-fir']
    leaf = ["blocking/woodlot/"+k for k in BEECH]+family("blocking/aspen")+family("blocking/fenwood")
    brush = ["blocking/woodlot/"+k for k in COPSE]+family("decor/thickets")
    rock = family("blocking/limescar")+family("blocking/tor")
    rock += [name for name in family("blocking/copse") if not name.endswith(("stack","load"))]
    low = sum((family("decor/"+d) for d in ("wayside","seedheads","meadow","rosettes")),[])
    low += ["decor/downland/"+name for name in ("chalk-star","cinder-mallow","cotton-weed","down-thyme",
             "downland-rattle","goatsbeard","golden-mat","lime-campion","spoon-fern")]
    banks = family("decor/banks")+family("decor/shallows")+family("decor/marsh")
    # Keep every route and the encounter clearings free of trunks and stone.
    reserve = land.roads(4)
    d = ImageDraw.Draw(reserve)
    for group in CAMPS.values():
        for x,z in group:
            d.ellipse((x-14,z-14,x+14,z+14),255)
    for x,z,r in [(419,232,22),(256,101,19)]:
        d.ellipse((x-r,z-r,x+r,z+r),255)
    reserved = np.asarray(reserve)>0
    for cx,cz in CAMPS[304]:
        for u in range(-3,4):
            for v in (-3,-2,2,3):
                x,z = cx+7*u+rng.randrange(-1,2),cz+7*v+rng.randrange(-1,2)
                if not reserved[z,x]:
                    add(rng.choice(pear),x,z,rng.uniform(.94,1.37),rng.randrange(360))
    for x,z in [(234,112),(282,113),(235,70),(277,70)]:
        add("blocking/limescar/split-spire",x,z,3.2,rng.randrange(360),1.2)
    # Beyond the playable rim the southern wood parts at small hill farms.
    # The highest ridge lies behind them, so the roofs break the tree line.
    for j in range(3):
        for t in range(28,482,5):
            x,z = t, 461+j*10+rng.randrange(5)
            if min(abs(t-v) for v in (120,287,398))>15:
                add(rng.choice(fir),x,z,rng.uniform(1.12,2.1),rng.randrange(360),.35)
    for t in range(32,485,7):
        for x,z in [(t,35+rng.randrange(18)),(462+rng.randrange(16),t),(35+rng.randrange(16),t)]:
            if land.shore(x,z)<0 or (x>455 and min(abs(z-v) for v in (165,318))<15):
                continue
            name = rng.choice(rock if t%3==0 else fir)
            add(name,x,z,rng.uniform(1.28,2.12),rng.randrange(360),.6)
    for cx,cz,yaw in [(120,474,175),(287,475,-162),(398,474,156),(475,165,-84),(474,318,-105)]:
        for i,name in enumerate(("village/slate-cottage","roadwork/loft-house","village/ridge-cottage")):
            x,z = (cx-11+i*11,cz+i%2*4) if cz>450 else (cx+i%2*4,cz-11+i*11)
            add("blocking/"+name,x,z,1.16,yaw+(i-1)*23,.42)
    for _ in range(390):
        cx,cz = rng.randrange(65,447),rng.randrange(65,447)
        typ = rng.choice([leaf,brush,fir,low,low,rock,leaf])
        for _ in range(rng.randrange(3,7)):
            x,z = cx+rng.randrange(-9,10),cz+rng.randrange(-9,10)
            if reserved[z,x] or not walk[z,x] or math.hypot(x-256,z-256)<55:
                continue
            # Keep a sightline across the pasture to the three high roofs.
            name,scale,yaw = rng.choice(typ),rng.uniform(.76,1.4),rng.randrange(360)
            if name.startswith("blocking/") and z>394 and abs(x-286)<8+.12*(z-394):
                continue
            # Leave a camera lane between the two northern pear rows
            # at the Orchard patrol clearing. Reserve each footprint so
            # later random placements elsewhere in the Vale stay fixed.
            lane = 337<=x<=350 and 313<=z<=324
            # The southeast view of the Bellcaps runs through this trunk.
            lane |= (x,z)==(375,243)
            add(name,x,z,scale,yaw,.06,reserve_only=lane and name.startswith("blocking/"))
    for z in range(130,384,2):
        for x in range(107,55,-1):
            if land.shore(x,z)<4:
                if walk[z,x]:
                    add(rng.choice(banks),x,z,rng.uniform(.7,1.2),rng.randrange(360),.08)
                break
    # A shingle spit with a double reed bed marks the western road end.
    for name,z,offset in [('ferry-shingle',250,1.4),('stepping-fan',253,1),
                          ('sickle-reed',248,-.7),('sickle-reed',254,-.6)]:
        x = next(i for i in range(56,108) if land.shore(i,z)>0)
        add("decor/banks/"+name,x+offset,z,1.6,z*47%360,.06)
    for path in land.ROADS[:3]:
        for x,z in path:
            u,v = x+rng.randint(-12,12),z+rng.randint(-12,12)
            if soil[v,u]==0 and not reserved[v,u] and walk[v,u]:
                add(rng.choice(low),u,v,rng.uniform(.85,1.15),rng.randrange(360))
    # The southern porch frames the view on arrival. Keep the road down its centre open.
    for name,x,z,scale,yaw in [
        ("roadwork/herb-house",243,281,1.1,147),("stillmere-streets/bread-canopy",268,275,1,-143),
        ("yards/rain-butt",246,275,1,35),("yards/trestle",250,266,1,15),
        ("yards/coopering",244,268,1,52),("roadwork/twine-tubs",242,262,1,68),
        ("roadwork/folded-bolts",263,260,1,48),("roadwork/dyers-jars",269,261,1,-32),
        ("green-yard/linen-hampers",270,266,1,-30),("roadwork/lamp-crate",264,270,1,11),
        ("roadwork/ring-seat",249,261,1,39),("roadwork/slatted-case",244,260,1,31),
        ("lakewood/late-bloom",249.5,272.5,.66,28),("lakewood/foam-tree",265,273,1,42),
        ("lakewood/lantern-pear",247,287,1.23,25),("woodlot/bell-elm",264,292,1.35,-12),
        ("woodlot/gate-pollard",248,300,1.4,60),("roadwork/loft-house",270,302,1.1,-104),
        ("village/slate-cottage",242,295,1.08,92),("stillmere/awning",239,289,1,76),
        ("yards/winter-store",274,235,.93,34),("lakewood/white-crook",273,232,1.03,52),
        ("lakewood/fan-pear",286,237,1.14,79),
        # Keep the trunk behind the camera on the turn east at Nara.
        ("woodlot/orchard-dome",281,220,1.16,63),
    ]:
        add("blocking/"+name,x,z,scale,yaw)
    blooms = ["decor/banks/"+k for k in ("brook-aster","bee-balm","crown-fern","white-spray",
                                          "hare-foot","fan-sedge","field-oats","sun-cups")]
    for cx,cz in [(241,264),(248,271),(265,270),(270,269),(273,233),(286,238),(280,242),
                  (246,289),(263,287),(233,275),(229,247),(263,297),(266,252),(240,247)]:
        for _ in range(8):
            x,z = cx+rng.uniform(-3,3),cz+rng.uniform(-3,3)
            if market_crossing(x,z):
                continue
            if walk[int(z),int(x)] and min(abs(z-256),abs(x-256))>5:
                # Tuck the two beds into the verge where they meet the stone.
                # Keep the northeast bed below the walk to Tavi.
                if math.hypot(x-256,z-256) < 14.5:
                    if (cx,cz) == (266,252):
                        x,z = 271.5 + (x-cx)*.5, z-.5
                    elif (cx,cz) == (248,271):
                        x,z = x-2, z+3
                    assert walk[int(z),int(x)]
                add(rng.choice(blooms),x,z,rng.uniform(.7,1.35),rng.randrange(360),.02)
    orchard.scatter(add,walk,pear,blooms,CAMPS,soil)
    headlands.build(add,ground)
    beds = walk.copy()
    # Leave room for the low camera looking north to Nara and for the
    # turn at Tavi. Move the ladder with the wall so both rails still meet it.
    for name,x,z,scale,yaw in yard:
        add("blocking/"+name,x+6.625,z+4,scale,yaw)
    verge(add,beds,blooms,walk)
    bellcap_verge(add)
    # Mark the forks after planting so the beds stay in place.
    wayposts.build()
    add("blocking/twinlight/shell-post",333.5,221.5,1,-73)
    add("blocking/twinlight/blossom-post",324.5,238.5,1,169)
    # The north road continues to Split Crown. Repeat the ram sign
    # where the narrow uphill trail leaves the west arm of the loop.
    add("blocking/twinlight/ram-post",245.5,125.5,1,49)
    # The left verge keeps the peaks clear of the minimap on approach.
    add("blocking/twinlight/spire-post",253.5,120.5,1,6)
    add("blocking/twinlight/ram-post",189.5,131.5,1,40)
    # After the ridge hunt, the canopy marks the turn east to Nara.
    # Leave the north road open for the clapper run to the tower.
    add("blocking/twinlight/scout-pennant",262.5,208.5,1,31.0)
    # Repeat the blossom where the orchard trail leaves the inner loop.
    add("blocking/twinlight/blossom-post",334.5,283.5,1,193)
    # Dress the windows with medicinal herbs. White heads and yellow
    # cups echo the roll above the door. Leave a path up to the steps.
    house_x,house_z,yaw = clinic
    angle = math.radians(yaw)
    s,c = math.sin(angle),math.cos(angle)
    for kind,u,v,scale,turn in [
        ("crown-fern", -4.18,1.75,1.48,13), ("bee-balm", -2.70,3.13,1.42,1),
        ("white-spray",-2.13,3.61,1.27,159), ("sun-cups",-2.57,4.03,1.05,26),
        ("ditch-fern", -3.48,3.78,1.21,63), ("brook-aster",-3.91,2.88,1.08,98),
        ("pearl-buttons",-2.02,4.85,.96,4), ("white-spray",-3.21,4.31,1.07,37),
        ("crown-fern",  4.16,1.73,1.32,43), ("bee-balm",2.64,3.28,1.52,7),
        ("white-spray", 1.95,3.18,1.21,4), ("sun-cups",2.30,4.06,1.11,-11),
        ("white-spray", 3.62,3.58,1.33,163), ("crown-fern",3.10,4.16,1.07,56),
        ("pearl-buttons",2.53,4.58,1.27,18), ("bee-balm",4.22,2.42,1.18,79),
    ]:
        add("decor/banks/"+kind,house_x+c*u+s*v,house_z-s*u+c*v,scale,yaw+turn,.025)

    # Leave Orin's counter and the east road clear. Place the anvil
    # after planting so the rest of the village keeps its seed sequence.
    add("blocking/twinlight/anvil",298.5,262.5,1,-19)
    finish(objects,playable,soil)
    land.wash(objects,distant)


def bellcap_verge(add):
    """Low oxeyes at the turn. Keep taller autumn stems on the flanks."""
    rng = random.Random(SEED+63)
    centres = [(344,249),(352,250),(356,247),(360,243),(363,237),
               (376,248),(380,244),(380,237),(358,229),(381,224)]
    low = ['meadow/oxeye-drift','wayside/gold-star','downland/chalk-star',
           'wayside/goosefoot','downland/golden-mat']
    spikes = ['seedheads/copper-rattle','seedheads/frost-grain',
              'downland/goatsbeard','seedheads/salt-ears']
    for i,(cx,cz) in enumerate(centres):
        # The small clumps arc towards the camp along each bank.
        for j in range(8):
            dx = rng.uniform(-2.3,2.3)
            x = cx+dx
            z = cz+rng.uniform(-1.4,1.4)+(.4 if i<5 else -.4)*dx
            name = low[0] if j==0 else rng.choice(low if j<6 else spikes)
            scale = rng.uniform(1.05,1.55) if j<6 else rng.uniform(.68,1)
            add('decor/'+name,x,z,scale,rng.randrange(360),.03)


def verge(add, beds, blooms, walk):
    # Follow both shoulders in clumps, leaving every lane and stopping
    # place clear. Only decorative meshes, so the walk grid stays identical.
    rng = random.Random(SEED+29)
    grasses = ["decor/banks/"+name for name in ("broom-grass","field-oats","fan-sedge",
                                                "ochre-panicle","hare-foot")]
    forbidden = np.asarray(land.roads(-1,planting=True))>0
    places = [(x,z) for _,_,x,z in RESIDENTS.values()]
    for path in land.ROADS + land.LANES:
        points = []
        for (x,z),(u,v) in zip(path,path[1:]):
            n = max(abs(x-u),abs(z-v))
            points.extend((x+(u-x)*i/n,z+(v-z)*i/n) for i in range(n))
        for i in range(rng.randrange(6),len(points)-1,6):
            x,z = points[i]
            dx,dz = points[i+1][0]-x,points[i+1][1]-z
            distance = math.hypot(dx,dz)
            side = rng.choice((-1,1))*rng.uniform(4.7,7.4)
            if path in land.LANES:
                side *= .68
            u,v = x-dz*side/distance,z+dx*side/distance
            bloom = rng.choice(blooms)
            for j in range(rng.randrange(2,5)):
                a,b = u+rng.uniform(-1.5,1.5),v+rng.uniform(-1.5,1.5)
                if market_crossing(a,b) or not beds[int(b),int(a)] or forbidden[round(b),round(a)]:
                    continue
                if any(math.hypot(a-p,b-q)<2 for p,q in places):
                    continue
                shape = bloom if j==1 else rng.choice(grasses)
                scale,yaw = rng.uniform(.61,1.14),rng.randrange(360)
                if walk[int(b),int(a)]:
                    add(shape,a,b,scale,yaw,.036)


def finish(objects,walk,soil):
    for path in land.ROADS:
        for x,z in path:
            assert walk[z,x], (x,z)
    seen = reachable(walk,START)
    assert len(seen) > .99*walk.sum(), (len(seen),walk.sum())
    walk.fill(False)
    cols,rows = np.asarray(list(seen)).T
    walk[rows,cols] = True
    print(len(objects),"placements",len({o["shape"] for o in objects}),"shapes",len(seen),"reachable cells")
    for _,_,x,z in RESIDENTS.values():
        assert walk[z,x], (x,z)
    zone = ['terrain="terrain/twinlight.csterrain"','ray_top=108','[grid]',
            'sub_cell_size=2','sub_cells_per_cell=8']
    for obj in objects:
        zone += ['','[[objects]]',f'shape="{obj["shape"]}"']
        zone += [f"{k}={obj[k]}" for k in ("position","rotation","scale")]
    for track in ("lake-margin","market-green","beech-canopy","hollow-stone"):
        zone += ['','[[sound_sets]]','loops=[{sound="sound/ambience/reach/'+track+'.opus"},{},{},{}]']
    # Beyond the last stand of trees the road enters Split Crown's stone bowl.
    for x,z,u,v,i in [(0,0,113,512,0),(113,0,214,132,2),(214,0,298,132,3),
                      (298,0,512,132,2),(113,132,512,205,2),(113,307,512,512,2),
                      (113,205,205,307,2),(307,205,512,307,2),(205,205,307,307,1)]:
        zone += ['','[[sound_areas]]',f'min=[{x},{z}]',f'max=[{u},{v}]',f'set={i}']
    zone.append(wall(512,56))
    folder = P/"zones"
    folder.mkdir(exist_ok=True)
    (folder/"twinlight.zone.toml").write_text("\n".join(zone))
    header = struct.pack("<3f3I",0,0,1,512,512,0)
    directory = struct.pack("<4sHHI4sII4sII",b"CSBW",1,0,2,b"HEAD",40,len(header),b"CELL",64,walk.size)
    (folder/"twinlight.cswalk").write_bytes(directory.ljust(40,b"\0")+header+walk.tobytes())
    server = ['format=1','events="events/dawn.csevt"','walk_grid="zones/twinlight.cswalk"','[start]','position=[256,12,246]','heading=0.0']
    for nation,x in enumerate((254,258),1):
        server += ['','[[bind]]',f'id={nation}',f'nation={nation}',f'position=[{x},12,244]',
                   'radius=0.6','heading=0.0']
    for tid,(_,_,x,z) in RESIDENTS.items():
        heading = math.atan2(256-x,256-z) if tid!=205 else math.atan2(-3,-4)
        server += ['','[[spawn]]',f'template={tid}',f'position=[{x},12,{z}]',
                   f'heading={heading%(2*math.pi):.6f}','count=1','respawn=30']
    for tid,sites in CAMPS.items():
        for x,z in sites:
            assert walk[z-7:z+8,x-7:x+8].all(),(tid,x,z)
            if tid==307:
                server += ['','[[spawn]]',f'template={tid}',
                           f'position=[{x},{ground(x,z):.4f},{z}]','heading=0.0',
                           'count=1',f'confine=[{x-8},{z-8},{x+8},{z+8}]','respawn=40']
                continue
            server += ['','[[spawn]]',f'template={tid}',
                       f'area={{rect=[{x-6},{z-6},{x+6},{z+6}]}}','placement="random"',
                       'count=4','heading="random"','move="wander"',
                       f'confine=[{x-8},{z-8},{x+8},{z+8}]','respawn=22']
    (folder/"twinlight.cszsrv").write_text("\n".join(server)+"\n")
    minimap(soil,objects)


def resident_pins(directory):
    # The nearest pair in the 480-pixel atlas is over ten pixels apart.
    # Use a dark ring for the roads and an ivory ring for the woods.
    for name, centre, rim in [('resident','#3edce6','#fff2bd'),
                              ('resident-hover','#fff6b5','#ff9934')]:
        image = Image.new('RGBA',(64,64))
        brush = ImageDraw.Draw(image)
        for inset,colour in ((0,'#111629'),(11,rim),(19,centre)):
            brush.ellipse([inset,inset,63-inset,63-inset],colour)
        image.resize((16,16),Image.Resampling.LANCZOS).save(directory/(name+'.png'))


def landmarks_on_chart(d):
    # Use the same navy keyline at minimap and atlas scales. Keep the
    # bell narrow so its north edge stays clear of Lio's service marker.
    ink, light, gold = '#162538', '#fff2bd', '#f3b74b'
    x,z = 530,530
    d.ellipse((x-3,z+4,x+3,z+10),gold,ink,2)
    bell = [(0,-10),(-6,-5),(-6,0),(-9,5),(9,5),(6,0),(6,-5)]
    points = [(x+i,z+j) for i,j in bell]
    d.polygon(points, gold)
    d.line(points+points[:1],ink,3,joint='curve')
    d.line((x-2,z-4,x-3,z+1),light,2)
    x,z = 838,464
    d.ellipse((x-16,z-16,x+16,z+16),ink,light,2)
    d.line((x,z+2,x,z+10),gold,4)
    for u,v in [(-5,0),(5,0),(0,-6)]:
        d.ellipse((x+u-6,z+v-6,x+u+6,z+v+5),light)
    x,z = 512,206
    d.ellipse((x-17,z-17,x+17,z+17),ink,light,2)
    d.polygon([(x-13,z+7),(x-5,z-10),(x+4,z+7)],gold)
    d.polygon([(x-3,z+7),(x+5,z-9),(x+13,z+7)],light)
    for i in range(3):
        d.arc((106+i*3,486+i*9,134-i*3,494+i*9),0,180,light,3)


def cottage_on_chart(d, x, z):
    # At atlas scale the gable is fourteen pixels across. Keep a continuous
    # dark edge around the mint roof and a lit door on the market side.
    ink, mint, cream = '#112536', '#44edac', '#fff2bd'
    d.rectangle((x-11,z-2,x+11,z+12),cream,ink,3)
    d.rectangle((x-4,z+3,x+4,z+12),ink)
    d.rectangle((x-1,z+6,x+1,z+9),'#ffb947')
    roof = [(x-15,z+2),(x,z-13),(x+15,z+2)]
    d.polygon(roof,mint,ink,3)
    d.line((x-5,z-4,x,z-9),cream,2)


def forge_on_chart(d, x, z):
    # A broad face, tapering horn and flared foot stay distinct at 15 px.
    ink, iron, heat = '#112536', '#fff1bd', '#ff9148'
    outline = [(-16,-9), (-6,-9), (-6,-13), (14,-13), (14,-2),
               (8,1), (8,4), (14,7), (14,12), (-9,12), (-9,7),
               (-3,4), (-3,1), (-10,-1)]
    d.polygon([(x+u,z+v) for u,v in outline], ink)
    d.rectangle((x-3,z-10,x+10,z-7), iron)
    d.polygon([(x-10,z-6),(x+10,z-6),(x+10,z-4),(x+5,z-1),
               (x+5,z+5),(x,z+5),(x,z-1),(x-7,z-3)], heat)
    d.polygon([(x-6,z+9),(x,z+5),(x+5,z+5),(x+11,z+9)], iron)


def inn_on_chart(d, x, z):
    # Enlarge the teeth and the opening of the bow for the 480 px map.
    ink, plum, gold, light = '#112536', '#621945', '#ffbe44', '#fff1b4'
    for r, colour in [(15,ink),(13,plum)]:
        d.rounded_rectangle((x-r,z-r+3,x+r,z+r-3), 5, colour)
    d.rectangle((x-4,z-2,x+10,z+1), gold)
    for u in (x+3,x+8):
        d.rectangle((u,z+1,u+2,z+6), gold)
    d.ellipse((x-11,z-6,x+1,z+6), gold)
    d.ellipse((x-8,z-3,x-2,z+3), plum)
    d.line((x,z-2,x+10,z-2), light, 2)
    d.arc((x-10,z-5,x,z+5), 190, 300, light, 2)


def dressing_on_chart(d, x, z):
    # Keep the round board and the open end of the linen roll legible
    # at the 480 px chart scale. The key samples the same mark.
    ink, gold, teal = '#112536', '#ffd477', '#096268'
    for radius, colour in [(15,ink), (13,gold), (11,teal)]:
        d.ellipse((x-radius,z-radius,x+radius,z+radius),colour)
    d.polygon([(x-7,z+1),(x+2,z-8),(x+6,z-7),(x+8,z-2),
               (x-1,z+7),(x-7,z+6)], '#fff5d7')
    d.polygon([(x+7,z-5),(x+8,z-2),(x-1,z+7),(x-4,z+4)], '#e69a48')
    d.ellipse((x-8,z,x,z+8), gold)
    d.ellipse((x-6,z+2,x-2,z+6), ink)


def stall_on_chart(d, x, z):
    # Fit the indigo roof and its linen fringe between the green
    # cottage and the blue pennants. Leave both resident dots clear.
    ink, indigo, gold, linen = '#112536', '#5540bc', '#ffba47', '#fffaed'
    d.polygon([(x-9,z-10),(x+9,z-10),(x+13,z-2),(x+13,z+5),
               (x+10,z+10),(x-10,z+10),(x-13,z+5),(x-13,z-2)],ink)
    d.polygon([(x-7,z-7),(x+7,z-7),(x+10,z-1),(x-10,z-1)],indigo)
    d.line((x-10,z,x+10,z),gold,3)
    for u in (x-7,x,x+7):
        d.polygon([(u-3,z+2),(u+3,z+2),(u,z+7)],linen)


def awning_on_chart(d, x, z):
    # Nara's blue canopy has a gold fringe and an open front. Leave
    # a strip of chart showing between the posts at the 480 px scale.
    ink, blue, light, gold = '#112536', '#1466aa', '#80eff2', '#ffcc62'
    for u in (x-10,x+10):
        d.rectangle((u-3,z,u+3,z+12),ink)
        d.rectangle((u-1,z,u+1,z+9),gold)
    d.polygon([(x-15,z-3),(x,z-14),(x+15,z-3),(x+15,z+4),(x-15,z+4)],ink)
    d.polygon([(x-10,z-3),(x,z-10),(x+10,z-3)],blue)
    d.line((x-6,z-5,x+6,z-5),light,3)
    for u in (x-8,x,x+8):
        d.polygon([(u-4,z-1),(u+4,z-1),(u,z+3)],gold)


def crossing_on_chart(d, objects):
    # Keep the centre of the crossing open for the player arrow.
    # At contract-map scale only the silhouette and broad bands survive.
    ink = '#112536'
    shell, = (o for o in objects if o['shape'].endswith('/shell-post.glb'))
    x,_,z = shell['position']
    # On the contract map the pin reaches back over the north bank.
    # Place the badge just below the eastbound trail, past the fork.
    x,z = round(2*x)+19,round(2*z)+29
    d.polygon([(x-6,z-13),(x+6,z-13),(x+13,z-6),(x+13,z+6),
               (x+6,z+13),(x-6,z+13),(x-13,z+6),(x-13,z-6)],ink)
    d.ellipse((x-9,z-10,x+9,z+8),'#ffb82c')
    d.ellipse((x-5,z+5,x+5,z+10),'#e68125')
    d.arc((x-9,z-9,x+9,z),10,170,'#99501c',3)
    d.arc((x-9,z-4,x+9,z+6),10,170,'#99501c',3)
    d.ellipse((x-4,z-8,x+4,z-5),'#fff5ab')

    # The chart marks the choice at the shell, north of the east road.
    flower, = (o for o in objects if o['shape'].endswith('/blossom-post.glb')
               and o['position'][2] < 256)
    x,_,z = flower['position']
    x,z = round(2*x)-12,round(2*z)+10
    d.polygon([(x-16,z),(x,z-16),(x+16,z),(x,z+16)],ink)
    for u,v in [(0,-6),(6,-1),(-6,-1),(4,5),(-4,5)]:
        d.ellipse((x+u-4,z+v-4,x+u+4,z+v+4),'#fffdee')
    d.ellipse((x-3,z-3,x+3,z+3),'#ef981d')


def ram_on_chart(d, objects):
    # One badge for the west arm of the loop. Set it on the uphill
    # side between the signs, clear of both turns and the camp pin.
    posts = [o['position'] for o in objects if o['shape'].endswith('/ram-post.glb')]
    (a,_,b),(u,_,v) = posts
    x,z = round(a+u),round(b+v)-20
    d.ellipse((x-17,z-17,x+17,z+17),'#112536')
    d.ellipse((x-14,z-14,x+14,z+14),'#a23125')
    for side in (-1,1):
        horn = x + side*7
        d.ellipse((horn-5,z-7,horn+5,z+4),'#ffcf56')
        d.ellipse((horn-2,z-3,horn+2,z+1),'#802020')
    d.polygon([(x-5,z-4),(x,z-7),(x+5,z-4),(x+2,z+8),
               (x,z+10),(x-2,z+8)],'#fff7dc')


def turn_lamps(draw, objects):
    # The two directions that name a lamp use the west and north
    # gates. Match their four-point stars and blue cloth at atlas size.
    for obj in objects:
        if not obj['shape'].endswith('/lake-light.glb'):
            continue
        x,_,z = obj['position']
        if not (x < 210 or z < 210):
            continue
        x,z = round(2*x),round(2*z)
        ink = '#111e34'
        draw.rounded_rectangle((x-12,z-12,x+12,z+12),5,'#1366ae',ink,3)
        draw.polygon([(x,z-10),(x+4,z-3),(x+9,z),(x+4,z+3),
                      (x,z+10),(x-4,z+3),(x-9,z),(x-4,z-3)],'#ffdc6b')
        draw.polygon([(x,z-6),(x+2,z),(x,z+6),(x-2,z)],'#fff8bf')


def pennant_routes(draw, objects):
    """Join the lantern posts and show the turn beyond the last blue flag."""
    # The same colours and lamp counts identify these paths in the atlas key.
    key = Image.new('RGBA',(256,128))
    brush = ImageDraw.Draw(key)
    ink, gold, glow = '#132337', '#f4b654', '#fff5bf'
    for index,(shape,colour) in enumerate([('pennant','#f0523c'), ('west-pennant','#308ff2')]):
        points = sorted((round(2*x),round(2*z)) for obj in objects
                        if obj['shape'].endswith('/'+shape+'.glb')
                        for x,_,z in [obj['position']])
        assert len(points) == 4
        if shape == 'west-pennant':
            # Bend around the market symbol. The arrow follows the
            # stones north. Reserve the gold dots for actual lanterns.
            u,v = points[0]
            path = [(u,v),(u-11,v),(u-19,v-5),(u-19,v-9)]
            for width,paint in [(10,ink),(6,colour)]:
                draw.line(path,paint,width,joint='curve')
            draw.polygon([(u-19,v-17),(u-27,v-5),(u-11,v-5)],ink)
            draw.polygon([(u-19,v-14),(u-23,v-7),(u-15,v-7)],'#88eaff')
        for width,paint in [(10,ink),(6,colour)]:
            draw.line(points,paint,width,joint='curve')
            radius = width//2
            for x,z in points:
                draw.ellipse((x-radius,z-radius,x+radius,z+radius),paint)
        # Gold lights sit on the posts, leaving the centre of each road clear.
        for x,z in points:
            draw.ellipse((x-2,z-2,x+2,z+2),glow)
        x = 64 + 128*index
        cloth = [(x-25,25),(x+25,25),(x+25,112),(x,95),(x-25,112)]
        brush.polygon(cloth,colour,ink,4)
        brush.line([(x-19,29),(x-19,99),(x,86),(x+19,99),(x+19,29)],glow,3)
        if shape == 'west-pennant':
            # At icon size retain the wide wings and the split lower tips.
            for side in (-1,1):
                brush.polygon([(x,59),(x+side*16,45),(x+side*15,62),
                               (x+side*8,63),(x+side*11,75),(x,67)],glow)
            brush.line((x,49,x,77),gold,4)
        else:
            brush.polygon([(x,43),(x+12,63),(x,79),(x-12,63)],glow)
        brush.rounded_rectangle((x-52,15,x+52,30),6,ink)
        brush.line((x-46,21,x+46,21),gold,6)
        for offset in ([-41,41] if index else [-41]):
            u = x + offset
            y = 60 if offset>0 else 44
            brush.line((u,22,u,y),gold,4)
            brush.polygon([(u,y-10),(u+13,y+4),(u+9,y+25),(u,y+32),
                           (u-9,y+25),(u-13,y+4)],gold,ink,3)
            brush.ellipse((u-7,y+4,u+7,y+22),glow)
    key.resize((128,64),Image.Resampling.LANCZOS).save(P/'ui/twinlight/pennants.png')


def minimap(soil,objects):
    z,x = np.mgrid[:513,:513]
    h = ground(x,z)
    colours = np.array([(135,166,104),(164,177,99),(225,201,145),(170,134,101),(242,211,147),
                        (121,161,95),(138,130,87),(98,137,80),(137,118,82),(194,158,106),
                        (146,141,138),(223,223,208)])
    art = colours[soil]
    art[h<4.8] = [64,139,155]
    dz,dx = np.gradient(h)
    shade = np.clip(1+(dx+dz)*.57,.55,1.32)
    im = Image.fromarray(np.uint8((art*shade[...,None]).clip(0,255))).crop((0,0,512,512)).resize((1024,1024),Image.Resampling.BICUBIC)
    d = ImageDraw.Draw(im)
    # The second awning is south of the square. Mark only Nara's,
    # leaving the east path clear and the resident pin to its southwest.
    sx,sz = RESIDENTS[217][2:]
    awning, = (o for o in objects if o['shape'].endswith('/awning.glb')
               and o['position'][0] > sx and o['position'][2] < sz)
    for obj in objects:
        if obj is awning or '/blocking/' not in obj['shape']:
            continue
        x,_,z = obj['position']
        x,z = 2*x,2*z
        if any(k in obj['shape'] for k in ('wood','forest','aspen','crown-elm')):
            r = obj['scale'][0]*4
            d.ellipse((x-r,z-r,x+r,z+r),'#396b50')
        elif obj['shape'].split('/')[2] in {'village','stillmere','stillmere-streets'}:
            d.rectangle((x-4,z-4,x+4,z+4),'#a25539','#653f30')
    landmarks_on_chart(d)
    # Leave room southeast of the doorway for Sen's hover target.
    house, = (o for o in objects if o['shape'].endswith('/sen-cottage.glb'))
    x,_,z = house['position']
    cottage_on_chart(d, round(2*x)-8, round(2*z)-8)
    stall, = (o for o in objects if o['shape'].endswith('/dyers-stall.glb'))
    x,_,z = stall['position']
    stall_on_chart(d, round(2*x)-10, round(2*z)-13)
    # Orin stands on the north side of the forge, close to the east road.
    forge, = (o for o in objects if o['shape'].endswith('/forge.glb'))
    x,_,z = forge['position']
    forge_on_chart(d, round(2*x)+8, round(2*z)+8)
    # Put the board southwest of Ves, clear of the name and player arrow.
    clinic, = (o for o in objects if o['shape'].endswith('/ves-cottage.glb'))
    x,_,z = clinic['position']
    dressing_on_chart(d, round(2*x)-14, round(2*z)+14)
    # Keep the storage key southeast of Enna, away from the hover text.
    inn, = (o for o in objects if o['shape'].endswith('/bank.glb'))
    x,_,z = inn['position']
    inn_on_chart(d, round(2*x)+14, round(2*z)+14)
    x,_,z = awning['position']
    awning_on_chart(d, round(2*x)+6, round(2*z)-6)
    crossing_on_chart(d,objects)
    ram_on_chart(d,objects)
    (P/"ui/twinlight").mkdir(exist_ok=True)
    pennant_routes(d,objects)
    turn_lamps(d,objects)
    im.save(P/"ui/twinlight/vale.png")
    resident_pins(P/"ui/twinlight")


if __name__ == "__main__":
    build()
