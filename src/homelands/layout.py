"""Street frontages, shore quays and switchback retaining walls in world metres."""
from dataclasses import dataclass
import math
import numpy as np
from land import ROUTES, distance, ground, lake_point, shore, bluff_line


@dataclass(frozen=True)
class Placed:
    key: str
    x: float
    z: float
    yaw: float = 0
    scale: float = 1
    length: float = 1   # Additional scale along the local X axis
    level: float | None = None


BRIDGE = Placed('landing',106.48,105,-34,level=5.97)
LAMPS = 'obj/blocking/fen/lamp-post'
CRATE = 'obj/blocking/supply-chest'
BRAZIER = 'obj/blocking/waystation-brazier'
WEIGHTS = 'obj/blocking/chalkbank/weigh-table'
TROUGH = 'obj/blocking/ferry/quench-trough'
ANVIL = 'obj/blocking/terrace/proof-anvil'


def waterfront(key, degrees, setback, scale=1):
    x,z = lake_point(degrees,setback)
    bx,bz = lake_point(degrees+.2,setback)
    # The door's +Z normal faces the water.
    yaw = math.degrees(math.atan2(z-bz,bx-x))
    return Placed(key,x,z,yaw,scale)


def adjacent(building, key, across, forward, yaw=0, scale=1):
    angle = math.radians(building.yaw)
    u,v = across*building.scale,forward*building.scale
    x = building.x + u*math.cos(angle) + v*math.sin(angle)
    z = building.z - u*math.sin(angle) + v*math.cos(angle)
    return Placed(key,x,z,building.yaw+yaw,scale)


def wall_run(points, elevation, reverse=False):
    for (x,z),(xx,zz) in zip(points,points[1:]):
        length=math.hypot(xx-x,zz-z)
        cx,cz=(x+xx)/2,(z+zz)/2
        yield Placed('parapet',cx,cz,math.degrees(math.atan2(z-zz,xx-x))+(180 if reverse else 0),
                     length=(length+.12)/5,level=elevation(cx,cz))


def quay():
    # Three curved courses meet the water. Gaps at the cross streets open onto ramps.
    for setback,level,segments in (
        (.75,5.79,[(-150,-103),(-96,-73),(-69,-60),(-38,-16)]),
        (10.2,8.46,[(-145,-137),(-123,-107),(-92,-80),(-59,-57),(-42,-35)]),
        (23.3,11.24,[(-140,-137),(-122,-107),(-91,-77),(-58,-40)])):
        for start,end in segments:
            points=[lake_point(a,setback) for a in np.linspace(start,end,math.ceil((end-start)/4)+1)]
            yield from wall_run(points,lambda x,z:level)
    # A weigh house and stores on the quay; the smith's porch opens onto the bridge.
    x,z=lake_point(-96,7.6)
    yield Placed('bank',x,z,104,.92)
    yield Placed('forge',116.7,101.8,-54,.95)
    yield BRIDGE
    yield Placed('herald',129,109,-120,.94)
    yield Placed('gate',150,123,-125,1)
    for angle, setback, key, scale in [
        (-137,17,'forge',.68),(-124,17,'bank',.73),(-113,18,'awning',.77),
        (-103,27,'forge',.71),(-89,28,'bank',.71),(-76,18,'awning',.85),
        (-69,27,'forge',.71),(-56,29,'bank',.76),(-44,28,'awning',.82),
        (-26,16,'awning',.72),(-15,10,'forge',.72),
        (-120,6,'awning',.72),(-108,6,'awning',.65),(-83,4,'awning',.62),
        (-140,30,'awning',.72),(-128,32,'forge',.68),(-76,32,'awning',.76)]:
        yield waterfront(key,angle,setback,scale)
    for angle in (-143,-121,-104,-88,-74,-39,-20):
        yield waterfront('obj/blocking/sedge/mooring-bitts',angle,1.65)
    for angle in (-126,-84,-39):
        dock=waterfront('obj/blocking/sedge/pile-landing',angle,-.4,.85)
        yield Placed(dock.key,dock.x,dock.z,dock.yaw,dock.scale,level=5.16)
        punt=waterfront('obj/blocking/sedge/rope-punt',angle,-3.7,.85)
        yield Placed(punt.key,punt.x,punt.z,punt.yaw+75,punt.scale,level=4.99)
    for angle in (-138,-116,-99,-71,-34,-18):
        yield waterfront(LAMPS,angle,2.25,.74)
    for x,z,yaw in [(101,103,-34),(112.6,108.8,-34)]:
        yield Placed(LAMPS,x,z+1.8,yaw,.72)


def outcrops():
    # Sandstone bedding surfaces run into the hillside at both ends of each exposure.
    rng=np.random.default_rng(7273)
    for north,starts in ((True,[(12,53),(75,160)]),(False,[(23,71),(97,168)])):
        for setback in (5.2,14.7):
            for start,end in starts:
                x=start+float(rng.uniform(-2,3))
                while x<end:
                    length=float(rng.uniform(5,10))
                    cz=bluff_line(x,north)+(-setback if north else setback)
                    next_z=bluff_line(x+.4,north)
                    yaw=math.degrees(math.atan2(bluff_line(x,north)-next_z,.4))+(180 if north else 0)
                    scale=float(rng.uniform(.86,1.24))
                    level=ground('embercut',x,cz)-rng.uniform(.05,.85)
                    yield Placed('parapet',x,cz,yaw,scale,length/(5*scale),level)
                    x+=length*rng.uniform(.81,1.06)


def switchback():
    # Exposed terrace fronts flank the road. The turn at either end stays open.
    yield from outcrops()
    for z,spans in [(64,[(45,68),(72,90),(93,101)]),(72,[(76,87)]),
                    (84,[(87,99),(106,119),(126,136)]),(99,[(99,121),(126,138)]),
                    (110,[(88,102),(107,123)])]:
        for a,b in spans:
            points=[(x,z) for x in np.linspace(a,b,math.ceil((b-a)/5)+1)]
            yield from wall_run(points,lambda x,z:ground('embercut',x,z+1.65)-.24,reverse=True)
    for row in [
        ('bank',85,93,98,1.08),('forge',113,95,-95,.93),('herald',135,116,-108,1),
        ('gate',151,129,-125,1),('landing',99,92,0,.84),
        ('forge',61,68,-168,.65),('awning',71,68,172,.80),('bank',87,69,175,.67),
        ('awning',98,68,176,.79),('forge',125,67,-94,.74),('awning',115,71,156,.63),
        ('awning',56,51,7,.85),('forge',69,48,4,.67),('awning',80,53,1,.76),
        ('bank',61,94,33,.69),('awning',74,94,-65,.8),('awning',126,95,-160,.80),
        ('forge',117,119,-15,.70),('bank',132,128,169,.72),('awning',122,113,-26,.77),
        ('awning',141,134,152,.78)]:
        yield Placed(*row)
    for x,z in ((51,60),(72,60),(102,60),(116,65),(104,74),(79,77),(73,88),
                (86,102),(105,106),(130,106),(142,117)):
        yield Placed(BRAZIER,x,z,12,1)
    yield Placed('obj/blocking/chalkbank/spoil-sledge',47,53,21,.67)
    yield Placed('awning',82,91,167,.57)
    for x,z,yaw in ((49,50,16),(78,64,176),(109,70,-166),(81,95,24),(137,111,-15)):
        counter=Placed('awning',x,z,yaw,.57)
        yield counter


def wash_groups():
    # Market-side seams of rock emerge along the shoulder. A string of agaves
    # runs down the slope visible beyond the hairpin at eye height.
    for x,z,angle,scale in [(76,78,43,.83),(81,77,139,.65),(91,78,19,.84),
                            (102,74,60,.97),(111,74,126,.70),(118,76,91,1.02),
                            (85,72,147,1.04),(97,66,109,.74)]:
        yield Placed('wash-stones',x,z,angle,scale)
    # A few large groups anchor the sightlines from the turn and the middle road.
    for x,z,angle,scale in (
        (38,41,48,1.25),(48,39,111,.85),(57,42,17,1.45),(78,44,87,1.18),
        (93,45,141,1.33),(104,48,32,.89),(119,49,8,1.39),(136,54,129,1.48),
        (145,63,64,1.08),(154,69,104,1.28),(162,77,173,.96),
        (46,77,110,.94),(58,80,28,1.04),(81,75,87,.72),(96,74,17,.74),
        (111,80,59,.88),(123,80,136,.98),(135,85,37,1.11),(148,90,88,1.23),
        (37,106,36,1.06),(50,111,122,1.54),(66,113,73,1.14),(79,120,11,.93),
        (97,123,144,1.21),(104,135,56,1.3),(147,146,91,1.06)):
        yield Placed('wash-stones',x,z,angle,scale)
        if scale>1.1:
            yield Placed('obj/blocking/forest/low-coppice',x+2.3,z-.8,angle+26,.63)


def goods(frontage):
    # A trade is visible from its doorway. Leave a clear aisle down its middle.
    if frontage.key == 'bank':
        pieces=[(WEIGHTS,-4.5,5.8,12,.9),(CRATE,3.9,5.6,-6,1.4),
                (CRATE,5.3,5.5,7,1.2),(LAMPS,-5.6,6.6,0,.77)]
    elif frontage.key == 'forge':
        pieces=[(ANVIL,-3.8,5.5,18,.95),(TROUGH,-1.8,6.5,8,1),
                ('obj/blocking/chalkbank/rake-rack',4.3,4.9,-10,.79),(BRAZIER,-5.1,4.7,0,.95)]
    elif frontage.key == 'awning':
        pieces=[(CRATE,-2.8,2.05,-11,1.22),(CRATE,-1.4,2.5,8,.87),
                ('obj/blocking/fen/medicine-rack',2.9,1.4,16,.72)]
    else:
        return
    for key,u,v,yaw,scale in pieces:
        yield adjacent(frontage,key,u,v,yaw,scale*frontage.scale)


def shoreline_woods(street):
    rng=np.random.default_rng(1845)
    occupied=np.array([(p.x,p.z) for p in street])
    for i,(x,z) in enumerate(rng.uniform(3,189,(1820,2))):
        if distance(x,z,ROUTES["stillmere"])<5 or np.min((occupied[:,0]-x)**2+(occupied[:,1]-z)**2)<22:continue
        scale=rng.uniform(.76,1.36)
        edge=shore(x,z)
        if edge<-.4:continue
        if edge<2:key='obj/decor/sedge/reed-bed'
        elif (z>123 or z<74+8*math.sin(x/17) or x>154 or x<21) and i%3:
            key='obj/blocking/forest/'+('silver-fir','forked-beech','low-coppice')[i%3 if i%5 else 0]
            scale*=1.48 if z<82 else 1.30
        elif i%6==0:key='obj/decor/meadow/oxeye-drift'
        else:continue
        # The first mosswings feed in a meadow above the listening quay.
        # Keep the mature trees at its edge and let the flowers grow through.
        if key.startswith("obj/blocking/forest/") and ((x-66)/26)**2 + ((z-55)/17)**2 < 1:
            continue
        # Keep the root fans in front of the rock foot. Thin the
        # understory along the view from the quay to the white bluffs.
        if min(x,z)<20:
            continue
        if z>133 and i%5==0 and "/forest/" in key:
            continue
        if "/forest/" in key:
            scale*= (.72,1.04,.84,1.13,.93)[i%5]
        yield Placed(key,x,z,i*47%360,scale)


def bind_marker(town):
    return "obj/blocking/copper/haul-beacon" if town=="embercut" else "bind-stone"


def street_scene(town,binds):
    scene=list(quay() if town=='stillmere' else switchback())
    if town=='embercut':scene.extend(wash_groups())
    for building in scene.copy():scene.extend(goods(building))
    marker = bind_marker(town)
    for x,z in binds:scene.append(Placed(marker,x-2,z,15,.78 if town=="embercut" else 1))
    yield from scene
    if town=='stillmere':yield from shoreline_woods(scene)


def survey_stations():
    import country
    for i, (x, z) in enumerate(country.ROADS["stillmere"][2:-1]):
        yield Placed("obj/blocking/fen/lamp-post", x+8, z-7, 15*i)
        if i in (4, 7):
            a, b, rx, rz = country.LAKES[0 if i == 4 else 1]
            angle = math.atan2((z-b)/rz, (x-a)/rx)
            cx, cz = a + rx*math.cos(angle), b + rz*math.sin(angle)
            yaw = math.degrees(math.atan2(math.cos(angle)/rx, math.sin(angle)/rz))
            # The deck is one metre above its origin. Put the piles across the
            # waterline and keep both the canvas shelter and its stores ashore.
            yield Placed("obj/blocking/sedge/pile-landing", cx, cz, yaw, level=3.65)
            shelter, stores = ((525, 472), (522, 466)) if i == 4 else ((827, 704), (830, 710))
            yield Placed("awning", *shelter, yaw+90)
            yield Placed("obj/blocking/supply-chest", *stores, yaw)
        else:
            yield Placed("obj/blocking/ferry/sample-rack", x-12, z+8, 18+8*i, .85)
            if i == 1:
                yield Placed("awning", x-15, z+15, 41)
                yield Placed("obj/blocking/supply-chest", x-8, z+14)


def upper_shore_woods(stations):
    import country
    from land import ROOT
    import tomllib

    server = tomllib.loads((ROOT / "src/zones/stillmere.cszsrv").read_text())
    clearings = []
    for row in server["spawn"]:
        if "area" in row:
            clearings.append(row["confine"] if "confine" in row else row["area"]["rect"])
        else:
            x, _, z = row["position"]
            clearings.append((x-2, z-2, x+2, z+2))

    rng = np.random.default_rng(11524)
    planted = []
    for a, b, rx, rz in country.LAKES:
        for sector in range(12):
            angle = (sector + rng.uniform(-.32, .32)) * math.tau / 12
            u, v = math.cos(angle), math.sin(angle)
            setback = rng.uniform(5, 47)
            cx, cz = a + (rx+setback)*u, b + (rz+setback)*v
            for _ in range(20):
                across, along = rng.normal(0, 12), rng.normal(0, 19)
                x, z = round(cx+across*u-along*v), round(cz+across*v+along*u)
                wet = country.lake_distance(x, z)
                if wet < -2 or country.trail_distance("stillmere", x, z) < 11:
                    continue
                if any(l-5 < x < r+5 and t-5 < z < d+5 for l,t,r,d in clearings):
                    continue
                if any(math.hypot(x-p.x, z-p.z) < 12 for p in stations):
                    continue
                if any((x-px)**2 + (z-pz)**2 < 20 for px,pz in planted):
                    continue
                planted.append((x, z))
                if wet < 5:
                    key = "obj/decor/sedge/reed-bed"
                elif wet < 17:
                    key = "obj/blocking/forest/low-coppice"
                else:
                    key = "obj/blocking/forest/" + rng.choice(("forked-beech", "silver-fir", "low-coppice"))
                yield Placed(key, x, z, rng.uniform(0, 360), rng.uniform(.82, 1.38))


def outstations(town):
    """Kiln shelters and survey masts lead the caravan through the upper wash."""
    import country
    if town not in country.ROADS:
        return
    if town == "stillmere":
        stations = list(survey_stations())
        yield from stations
        yield from upper_shore_woods(stations)
        return
    sites = [(231,158), (321,188), (505,322), (565,428), (745,608), (896,823), (1004,922)]
    for i, (x, z) in enumerate(sites):
        yield Placed("awning", x-12, z+11, 30+i*9)
        yield Placed("obj/blocking/terrace/wire-mast", x+9, z-9, i*17, .9)
        yield Placed("obj/blocking/supply-chest", x-7, z+12, 15+i*11)
        if i in (1, 3, 5):
            yield Placed("forge", x-18, z+21, 35)
            yield Placed("obj/blocking/ferry/quench-trough", x-9, z+20, 55)
        else:
            yield Placed("wash-stones", x+13, z-17, 30)
