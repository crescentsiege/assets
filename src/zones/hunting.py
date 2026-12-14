"""Surveyed roads and working camps outside the shared settlements."""
from pathlib import Path
import math
import tomllib

import numpy as np
from PIL import Image, ImageDraw

from .boundaries import outer_bank

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "package"
FIELDS = {
    "chalkbank": {
        "town": 256, "side": 1024, "inset": 24, "crest": 60, "approach": (40, 32),
        "road": [(172,183),(216,212),(304,255),(407,303),(478,397),(610,480),
                 (681,615),(812,700),(921,827),(985,887)],
        "places": ["Lower quarry", "Kiln terrace", "Flint stair", "Upper chalk pass"],
        "props": ["obj/blocking/chalkbank/wharf-crane", "obj/blocking/chalkbank/rake-rack",
                  "obj/blocking/tower/fallen-ashlar"],
        "base": 14, "rise": 14, "texture": [0,1,2], "seed": 11,
    },
    "fen": {
        "town": 256,
        "side": 1024,
        "inset": 18,
        "crest": 29,
        "approach": (16, 57),
        "road": [(205, 183), (225, 204), (290, 259), (341, 361), (483, 408), (560, 529), (678, 559), (783, 704), (880, 862), (964, 935)],
        "spur": [(938,912),(917,925),(889,913),(867,906),(844,904),(814,910),
                 (783,919),(752,926),(721,928),(692,929),(661,933),(630,941),
                 (600,947),(570,947),(540,938),(514,925)],
        "spur_name": "Inkfen Narrows",
        "spur_props": [(913,935,"inkfen/drying-fan",22),(904,928,"inkfen/river-creel",27),
                      (884,919,"fen/island-waymark",63),(860,914,"inkfen/river-creel",120),
                      (840,915,"inkfen/drying-fan",48),(805,922,"fen/medicine-rack",79),
                      (779,927,"inkfen/river-creel",101),(774,930,"inkfen/river-creel",48),
                      (755,935,"inkfen/drying-fan",68),(714,937,"inkfen/river-creel",78),
                      (701,938,"inkfen/drying-fan",102),(668,941,"fen/island-waymark",90),
                      (640,948,"inkfen/river-creel",135),(612,956,"inkfen/drying-fan",111),
                      (583,957,"inkfen/river-creel",34),(556,950,"inkfen/river-creel",87),
                      (537,945,"inkfen/drying-fan",118),(519,936,"fen/reedwright-house",75),
                      (512,934,"inkfen/river-creel",130),(506,930,"inkfen/drying-fan",22)],
        "places": ['Lamp quay', 'Pitch beds', 'Reed crossing', 'Copper causeway'],
        "props": ['obj/blocking/fen/lamp-post', 'obj/blocking/fen/medicine-rack', 'obj/blocking/fen/reedwright-house'],
        "base": 5,
        "rise": 6,
        "texture": [0, 1, 3],
        "seed": 36,
    },
    "copper": {
        "town": 256,
        "side": 1024,
        "inset": 18,
        "crest": 43,
        "approach": (15, 51),
        "road": [(199, 179), (230, 197), (307, 234), (430, 315), (508, 445), (645, 486), (707, 609), (815, 670), (899, 806), (961, 924)],
        "spur": [(936, 876), (887, 898), (842, 883), (786, 898), (742, 936),
                 (684, 946), (633, 927), (583, 945), (535, 929)],
        "spur_name": "Hushsalt Steps",
        "spur_props": [
            (913, 880, "hushsalt/depth-comb", 41),
            (885, 908, "hushsalt/brine-fin", 32),
            (855, 873, "hushsalt/brine-fin", 71),
            (819, 900, "hushsalt/brine-fin", 48),
            (810, 906, "hushsalt/brine-fin", 63),
            (784, 885, "copper/launder", 74),
            (754, 936, "hushsalt/depth-comb", 133),
            (737, 949, "hushsalt/brine-fin", 92),
            (725, 951, "hushsalt/brine-fin", 65),
            (691, 932, "copper/delivery-pipe", 105),
            (668, 932, "hushsalt/brine-fin", 157),
            (614, 925, "hushsalt/depth-comb", 123),
            (577, 957, "hushsalt/brine-fin", 22),
            (570, 960, "hushsalt/brine-fin", 53),
            (536, 939, "copper/sample-bench", 125),
            (529, 938, "copper/pump-shed", 97),
            (520, 932, "hushsalt/depth-comb", 153),
            (540, 947, "hushsalt/brine-fin", 79),
            (545, 950, "hushsalt/brine-fin", 58),
            (527, 921, "hushsalt/brine-fin", 97),
            (513, 948, "hushsalt/brine-fin", 42),
            (505, 951, "hushsalt/brine-fin", 62),
        ],
        "places": ['Pump quay', 'Haul switch', 'Ore incline', 'Terrace headworks'],
        "props": ['obj/blocking/copper/haul-beacon', 'obj/blocking/copper/ore-hopper', 'obj/blocking/copper/pump-shed'],
        "base": 10,
        "rise": 13,
        "texture": [0, 1, 2],
        "seed": 64,
    },
    "terrace": {
        "town": 192,
        "side": 1152,
        "inset": 15,
        "crest": 44,
        "approach": (12, 48),
        "road": [(158, 145), (180, 162), (263, 215), (397, 293), (456, 420), (597, 513), (718, 603), (831, 731), (966, 808), (1072, 982)],
        "spur": [(870, 753), (852, 801), (800, 834), (742, 866),
                 (703, 910), (642, 932), (602, 971)],
        "spur_name": "Bellglass Cut",
        "spur_props": [
            (880, 761, "terrace/datum-pair", 36),
            (843, 798, "terrace/wire-mast", 58),
            (794, 828, "terrace/wire-mast", 54),
            (750, 873, "terrace/wire-mast", 47),
            (694, 901, "terrace/wire-mast", 61),
            (644, 943, "terrace/wire-mast", 43),
            (594, 977, "terrace/warning-frame", 137),
            (605, 982, "terrace/sounding-tent", 140),
            (614, 977, "supply-chest", 116),
            (593, 964, "terrace/float-cradle", 49),
            (590, 968, "terrace/datum-pair", 128),
            (612, 983, "supply-chest", 132),
            (589, 981, "tower/fallen-ashlar", 27),
            (586, 978, "tower/fallen-ashlar", 42),
            (584, 975, "tower/fallen-ashlar", 66),
            (579, 987, "forest/silver-fir", 17),
            (576, 991, "forest/low-coppice", 75),
            (580, 995, "forest/silver-fir", 160),
            (588, 1001, "forest/forked-beech", 22),
            (602, 1003, "forest/low-coppice", 60),
            (610, 998, "forest/silver-fir", 105),
            (617, 994, "forest/forked-beech", 193),
        ],
        "places": ['Survey camp', 'Float bench', 'Outer sounding', 'Sedge road'],
        "props": ['obj/blocking/terrace/wire-mast', 'obj/blocking/terrace/float-cradle', 'obj/blocking/terrace/sounding-tent'],
        "base": 11,
        "rise": 9,
        "texture": [0, 1, 3],
        "seed": 86,
    },
    "sedge": {
        "town": 128, "side": 1024, "inset": 7, "crest": 34, "approach": (3,56),
        "road": [(101,57),(119,60),(211,107),(312,181),(431,206),(515,318),
                 (664,359),(774,465),(846,614),(943,743)],
        "places": ["Ferry quay","Reed cutters","Towpath watch","Chalk road"],
        "props": ["obj/blocking/fen/leaning-lamphouse","obj/blocking/fen/wick-frame",
                  "obj/blocking/supply-chest"],
        "base": 8, "rise": 7, "texture": [0,3,1], "seed": 72,
    },
    "reach": {
        "town": 128, "side": 1024, "inset": 15, "crest": 29, "approach": (1,15),
        "road": [(76,77),(102,89),(193,141),(316,177),(438,261),(536,383),
                 (682,456),(775,591),(842,717),(960,827)],
        "places": ["Village green","Upper meadow","Ridge register","Ferry pass"],
        "props": ["obj/blocking/forest/forked-beech","obj/blocking/tower/fallen-ashlar",
                  "obj/blocking/supply-chest"],
        "base": 6, "rise": 8, "texture": [2,3,7], "seed": 18,
    },
}


def distance(x, z, points):
    result = np.full(np.broadcast(x,z).shape, np.inf)
    for (a,b),(c,d) in zip(points,points[1:]):
        dx,dz = c-a,d-b
        t = np.clip(((x-a)*dx + (z-b)*dz) / (dx*dx+dz*dz),0,1)
        result = np.minimum(result, np.hypot(x-a-t*dx,z-b-t*dz))
    return result


def feather(zone, x, z):
    town = FIELDS[zone]["town"]
    t = np.clip((np.maximum(x,z) - town*.82) / (town*.15), 0, 1)
    return t*t*(3-2*t)


def track_distance(field, x, z):
    road = distance(x, z, field["road"])
    if "spur" in field:
        road = np.minimum(road, distance(x, z, field["spur"]))
    return road


def height(zone, x, z, local):
    f = FIELDS[zone]
    if np.ndim(x) == np.ndim(z) == 0 and max(x,z) <= f["town"]*.82:
        return local(x,z)
    scale = feather(zone,x,z)
    short = f["town"]*.85
    near = local(np.clip(x,0,short),np.clip(z,0,short))
    road = distance(x,z,f["road"])
    seed = f["seed"]
    beds = .5+.26*np.sin((x + z*.48 + seed)/84) + .24*np.cos((z - x*.18)/57)
    heights = f["base"] + f["rise"]*beds + 1.7*np.sin(x/27)*np.cos(z/39)
    heights += np.clip((road-20)/38,0,1)*np.clip((beds-.4)*2,0,1)*f["rise"]*.48
    if zone == "terrace":
        # Two retreating shorelines left a cut through the old gravel bed.
        # Taper both banks before the fork and at the clearing around the bell.
        along = np.clip((855-x)/48, 0, 1) * np.clip((x-563)/47, 0, 1)
        cross = z - (970 - .76*(x-602) + 4*np.sin((x-602)/32))
        crest = np.clip(1 - abs(abs(cross)-35)/24, 0, 1)
        heights += along * crest**2 * (4.8 + 1.1*np.cos(x/21))
    if zone == "copper":
        # A drained spring has left three low, irregular benches overlooking
        # the switchback. Ease them away before the established transfer arch.
        u = np.clip((938-x)/60, 0, 1) * np.clip((x-458)/55, 0, 1)
        width = abs(z - (911 + 20*np.sin(x/58)))
        margin = np.clip((89-width)/28, 0, 1)
        level = .5 + .5*np.tanh((width-18)/4) + .8*(.5+.5*np.tanh((width-39)/5))
        heights += 3.9 * level * margin * u
        # A cut-and-fill shelf supports the timber shed and its assay bench.
        footprint = np.maximum(abs(x-532)/10, abs(z-938)/7)
        edge = np.clip((footprint-1)/1.7, 0, 1)
        edge = edge*edge*(3-2*edge)
        heights = 18.1 + edge*(heights-18.1)
    beyond = outer_bank(x,z,heights,f["side"],f["inset"],f["crest"],f["approach"], track=road)
    return near + scale*(beyond-near)


def noise(x, z, spacing, seed):
    """Smooth lattice noise in world metres, repeatable at any survey resolution."""
    u, v = x/spacing, z/spacing
    i, j = np.floor(u), np.floor(v)
    u, v = u-i, v-j
    u, v = u*u*(3-2*u), v*v*(3-2*v)
    def sample(a, b):
        h = np.sin(a*127.1 + b*311.7 + seed*7.13)*43758.5453
        return h-np.floor(h)
    low = sample(i,j)*(1-u) + sample(i+1,j)*u
    high = sample(i,j+1)*(1-u) + sample(i+1,j+1)*u
    return low*(1-v) + high*v


# Lee pockets below the mast road catch seed as the grazing herds and flocks pass.
BELLGLASS_LEES = ((875,810), (773,822), (741,901), (744,831),
                  (713,945), (666,899), (645,974))


def bellglass_tussocks():
    rng = np.random.default_rng(5148)
    for cx, cz in BELLGLASS_LEES:
        for _ in range(31):
            x, z = round(cx + rng.normal(0, 9)), round(cz + rng.normal(0, 6))
            if track_distance(FIELDS['terrace'], x, z) > 4.5:
                yield x, z, 'obj/decor/bellglass/oat-tussocks', rng.uniform(0, math.tau)


def exposed_ground(zone, x, z):
    """Map the deposits that interrupt the main soil of each district."""
    seed = FIELDS[zone]["seed"]
    broad = noise(x,z,183,seed)
    grain = noise(x,z,39,seed+3)
    bend = (broad-.5)*152 + (grain-.5)*23
    if zone == "chalkbank":
        # Chalk cuts through the quarry benches in pale, broken seams.
        seam = (x*.35 + z + bend) / 58
        cover = .43 + .30*np.cos(seam) + .45*(grain-.5)
    elif zone == "fen":
        # Three peat runs braid through the basin between the reed beds.
        swale = z-.62*x-90-76*np.sin(x/154)-bend
        cover = .85-np.minimum.reduce([abs(swale-o) for o in (-247,0,319)])/84
    elif zone == "copper":
        # Ore fans broaden downhill from the north and west haul cuts.
        chute = x*.78-z+65*np.sin((z+bend)/113)+bend
        cover = .80-np.minimum(abs(chute-85),abs(chute+277))/(52+64*broad)
    elif zone == "terrace":
        # Old waterlines leave intermittent silt shelves beside the sounding track.
        cover = .46 + .22*np.cos((z-.29*x+bend)/24) + .65*(broad-.46)
    elif zone == "sedge":
        # Raised towpaths lie between gravel bars left by the ferry channel.
        bank = x*.57-z+118*np.sin(x/231)+bend
        cover = .83-np.minimum(abs(bank+65),abs(bank-208))/(62+35*grain)
    else:
        # Scree breaks through the upper meadows below the Bellwater ridge.
        cover = .65*broad + .35*grain + .08*np.sin((x-z+bend)/103)
    return np.clip((cover-.49)*4.5,0,1)


def weights(zone, x, z, local):
    f = FIELDS[zone]
    short = f["town"]*.85
    near = local(np.clip(x,0,short),np.clip(z,0,short))
    road = track_distance(f, x, z)
    path = np.clip((4.8-road)/2.1,0,1)
    bank = np.minimum(exposed_ground(zone,x,z),np.clip((road-10)/4,0,1))
    if zone == 'terrace':
        # Fine soil gathers around the lee tussocks. Leave the stony shoulders
        # and the cart track visible between pockets.
        pocket = np.minimum.reduce([np.hypot((x-cx)/1.5, z-cz) for cx,cz in BELLGLASS_LEES])
        bank *= np.clip((pocket + 4*noise(x,z,9,577) - 7)/9, 0, 1)
    far = np.zeros_like(near)
    soil,track,stone = f["texture"]
    far[...,soil] = 1-np.maximum(path,bank)
    far[...,track] = path
    far[...,stone] = bank
    return near + feather(zone,x,z)[...,None]*(far-near)


def field_growth(zone):
    """Place groves, gravel bars and spoil banks outside the worked corridor."""
    district = FIELDS[zone]
    woodland = ("blocking/forest/forked-beech", "blocking/forest/low-coppice",
                "blocking/forest/silver-fir", "decor/meadow/white-clover")
    marsh = ("decor/sedge/reed-bed", "decor/sedge/reed-bed",
             "blocking/forest/low-coppice", "decor/spillway/river-stones")
    quarry = ("blocking/embercut/wash-stones", "decor/spillway/river-stones",
              "blocking/forest/low-coppice", "decor/meadow/oxeye-drift")
    palette = {"reach": woodland, "sedge": marsh, "fen": marsh,
               "chalkbank": quarry, "copper": quarry, "terrace": woodland}[zone]
    server = tomllib.loads((ROOT/f"src/zones/{zone}.cszsrv").read_text())
    occupied = [row["area"]["rect"] for row in server["spawn"] if "area" in row]
    for row in server["spawn"]:
        if "position" in row:
            a,_,b = row["position"]
            occupied.append([a-3,b-3,a+3,b+3])
    rng = np.random.default_rng(district["seed"]*4703)
    side = district["side"]
    for _ in range(46):
        cx,cz = rng.uniform(44,side-44,2)
        direction = rng.uniform(0,math.tau)
        for _ in range(int(rng.integers(3,9))):
            along, across = rng.normal(0,14), rng.normal(0,5)
            x = round(cx + along*math.cos(direction) - across*math.sin(direction))
            z = round(cz + along*math.sin(direction) + across*math.cos(direction))
            asset = palette[int(rng.integers(len(palette)))]
            yaw = rng.uniform(0,math.tau)
            if not (34 < x < side-34 and 34 < z < side-34):
                continue
            if max(x,z) < district["town"]+24 or track_distance(district, x, z) < 17:
                continue
            if any(l-22 <= x <= r+22 and t-22 <= z <= b+22 for l,t,r,b in occupied):
                continue
            yield x,z,"obj/"+asset,yaw


def markers(zone):
    f = FIELDS[zone]
    for i,(cx,cz) in enumerate(f["road"][2:-1]):
        for j,(ox,oz) in enumerate(((-15,8),(11,-9),(-9,17))):
            a,b = cx+ox,cz+oz
            asset = f["props"][(i+j)%len(f["props"])]
            assert (P/(asset+".glb")).is_file(), asset
            yaw = (i*31+j*72)*math.pi/180
            yield a,b,asset,yaw
    for x, z, prop, angle in f.get("spur_props", ()):
        yield x, z, "obj/blocking/" + prop, math.radians(angle)
    if zone == 'terrace':
        yield from bellglass_tussocks()
    yield from field_growth(zone)


def place_markers(zone, surface, scene):
    for a,b,asset,yaw in markers(zone):
        scene += ["", "[[objects]]", f'shape="{asset}.glb"',
                  f"position={[a,round(float(surface(a,b)),4),b]}",
                  f"rotation={[0,round(math.sin(yaw/2),7),0,round(math.cos(yaw/2),7)]}"]
        if zone == "copper" and (a, b) == (614, 925) and asset == "obj/blocking/hushsalt/depth-comb":
            scene.append("event_id=704")


def district(zone, mask, surface, scene):
    """Extend the NPC walk grid and place the markers visible on the field chart."""
    f = FIELDS[zone]
    side, town = f["side"], f["town"]
    z,x = np.mgrid[.5:side,.5:side]
    dz,dx = np.gradient(surface(x,z))
    extended = np.hypot(dx,dz)<.76
    # Preserve the authored streets and footprints. Where the old perimeter
    # meets the new road, keep a navigable pass through the former outside band.
    old = extended[:town,:town]
    local = np.minimum(np.minimum(x[:town,:town], town-x[:town,:town]),
                       np.minimum(z[:town,:town], town-z[:town,:town]))
    road = distance(x[:town,:town],z[:town,:town],f["road"])
    old[(local > f["inset"]+4) | (road > 7)] = mask[(local > f["inset"]+4) | (road > 7)]
    place_markers(zone, surface, scene)
    for a,b,asset,yaw in markers(zone):
        # Reserve the exact transformed collision-mesh footprint.
        from check_reach import collision_mesh
        verts=np.asarray(collision_mesh(P/(asset+".glb"))).reshape(-1,3)
        if len(verts):
            lo,hi=verts.min(0),verts.max(0)
            reach=math.ceil(max(np.hypot(v[0],v[2]) for v in verts)+1)
            rows,cols=np.mgrid[b-reach:b+reach+1,a-reach:a+reach+1]
            u=(cols+.5-a)*math.cos(yaw)-(rows+.5-b)*math.sin(yaw)
            v=(cols+.5-a)*math.sin(yaw)+(rows+.5-b)*math.cos(yaw)
            occupied=(u>=lo[0]-.3)&(u<=hi[0]+.3)&(v>=lo[2]-.3)&(v<=hi[2]+.3)
            extended[rows[occupied],cols[occupied]]=False
    return extended


def field_chart(zone, village, title, *, approaches):
    from terrace.relief import underlay
    f=FIELDS[zone]
    chart = underlay(zone)
    draw=ImageDraw.Draw(chart)
    from lettering import ink
    def point(x,z):
        return round(x*511/f["side"]),round(z*511/f["side"])
    for route in approaches:
        centres = [point(x, z) for x, z in route]
        draw.line(centres, fill="#664939", width=3, joint="curve")
        draw.line(centres, fill="#edd8a0", width=1, joint="curve")
    for route in (f["road"], f.get("spur", [])):
        if route:
            path = [point(x, z) for x, z in route]
            draw.line(path, fill="#6c503d", width=4, joint="curve")
            draw.line(path, fill="#ead39e", width=2, joint="curve")
    server = tomllib.loads((ROOT/f"src/zones/{zone}.cszsrv").read_text())
    # Each triangle locates a surveyed hunting camp in the map's world frame.
    for spawn in server["spawn"]:
        if "area" not in spawn:
            continue
        left,top,right,bottom = spawn["area"]["rect"]
        a,b = point((left+right)/2,(top+bottom)/2)
        draw.polygon([(a,b-3),(a-3,b+2),(a+3,b+2)],fill="#684d43",outline="#f2dfbb")
    draw.polygon([(406,491),(402,497),(410,497)],fill="#684d43",outline="#f2dfbb")
    ink(draw,(416,489),"CAMP",8,"#493d30","#e8dbba")
    pins=[(village,f["places"][0]),(f["road"][3],f["places"][1]),
          (f["road"][6],f["places"][2]),(f["road"][-1],f["places"][3])]
    if "spur" in f:
        pins.append((f["spur"][-1], f["spur_name"]))
    for (x,z),label in pins:
        a,b=point(x,z)
        draw.ellipse((a-3,b-3,a+3,b+3),fill="#92562e",outline="#fff0bd")
        # Reserve the actual stroke advance of the whole caption. Names
        # at the eastern edge sit below the road, pointing back to the pin.
        width = sum(5.2 if ch == " " else 8.2 for ch in label)
        if a+7+width > 502:
            anchor = (round(a-width)-7, b+1)
        elif (x, z) == village:
            # Give the player arrow and the northern waterline room.
            start = {"reach": 68, "sedge": 70, "chalkbank": 59}.get(zone, a+13)
            anchor = (start, max(11, b-14))
        elif "spur" in f and (x, z) == f["spur"][-1]:
            anchor = (a-13, b-24)
        else:
            anchor = (a+7, b-14)
        assert 9 <= anchor[0] <= 502-width and 9 <= anchor[1] <= 490, (zone, label)
        ink(draw,anchor,label,10,"#40362b","#f2e3bf")
    draw.rectangle((5,5,506,506),outline="#746449",width=2)
    ink(draw,(17,452),title,18,"#423a31","#eadcba")
    metres=200
    draw.line((20,485,20+round(metres*511/f["side"]),485),fill="#ecdbb3",width=5)
    draw.line((20,485,20+round(metres*511/f["side"]),485),fill="#514438",width=3)
    ink(draw,(20,488),"200 m",7,"#493d30","#e8dbba")
    return chart
