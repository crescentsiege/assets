"""Spread variants over established footprints and hand-place the small scenery."""
from collections import defaultdict
from math import cos, radians, sin
import tomllib

from banks import MEADOW, REEDS, STONES
from roadwork import BORDERS, LOADS, RUINS
from woodlot import BEECH, FIR, COPSE


def palette(group, names):
    return [f"obj/{group}/{name}.glb" for name in names]


FAMILIES = {
    "obj/blocking/forest/forked-beech.glb": palette("blocking/woodlot", BEECH),
    "obj/blocking/forest/silver-fir.glb": palette("blocking/woodlot", FIR),
    "obj/blocking/forest/low-coppice.glb": palette("blocking/woodlot", COPSE),
    "obj/blocking/tower/fallen-ashlar.glb": palette("blocking/roadwork", RUINS),
    "obj/blocking/supply-chest.glb": palette("blocking/roadwork", LOADS),
    "obj/decor/meadow/white-clover.glb": palette("decor/banks", MEADOW),
}


def distribute(rows, families=FAMILIES, preserve=None):
    """Balance counts, choosing the most distant previous use to break ties."""
    used = defaultdict(list)
    for i,line in enumerate(rows):
        if not line.startswith("shape"):
            continue
        ref = tomllib.loads(line)["shape"]
        if ref not in families:
            continue
        x,_,z = tomllib.loads(rows[i+1])["position"]

        if preserve and preserve(ref,x,z):
            continue

        def rank(name):
            distances = ((x-a)**2+(z-b)**2 for a,b in used[name])
            return len(used[name]), -min(distances,default=float("inf"))

        selected = min([ref,*families[ref]],key=rank)
        used[selected].append((x,z))
        rows[i] = line.replace(ref,selected)


def place(rows, ground, group, name, x, z, yaw, scale=1):
    half = radians(yaw)/2
    rows.extend(("", "[[objects]]", f'shape = "obj/{group}/{name}.glb"',
                 f"position = [{x}, {ground(x,z):.5f}, {z}]",
                 f"rotation = [0.0,{sin(half):.8f},0.0,{cos(half):.8f}]",
                 f"scale = [{scale},{scale},{scale}]"))


def dress(rows, ground):
    distribute(rows)
    # Follow the 1.34 m waterline in three interrupted beds. Leave the landing
    # opposite the south bend open, with shingle on the high side of the reeds.
    for name,sites in {
        "velvet-rush": [(71,18,78),(71.7,24,103),(80,32,163),(99,34,46)],
        "water-flags": [(71.4,19.6,99),(72,25.2,92),(82.7,34,19),(101.3,32,28)],
        "sickle-reed": [(72.6,26.2,44),(77.4,30,148),(87,36,16),(100,18,82)],
        "fan-sedge": [(70.6,21,83),(72.2,26.8,107),(78.7,31,144),(98,16,48)],
        "round-rush": [(71.1,22.8,85),(74.1,28,134),(84,34.3,152),(101.6,20,123)],
        "ochre-panicle": [(73,27.4,131),(79.3,31.7,171),(85.9,35.7,23),(100.6,32.3,77)],
        "wet-dock": [(71,24.7,0),(75.5,29,158),(98.6,33.7,36)],
        "ferry-lily": [(71.9,21.5,102),(74.5,27.9,116),(83.8,34.4,13)],
    }.items():
        assert name in REEDS
        for x,z,yaw in sites:
            place(rows,ground,"decor/banks",name,x,z,yaw)
    for name,sites in {
        "split-flake": [(69.9,20,58),(78,84,141),(28.7,59.1,13)],
        "ferry-shingle": [(70.2,22.3,82),(72,27.2,119),(75.9,30.7,131),(79,33,131)],
        "twin-caps": [(70.7,25.5,80),(80.7,33.6,180),(48.4,44,4)],
        "slate-step": [(75.3,81.1,13),(82,83,45),(99,91,146)],
        "broken-toe": [(72.6,28.7,106),(75.1,84.3,77),(45,40,135)],
        "stepping-fan": [(71,26.8,147),(75.1,31,61),(84,36,74)],
        "buried-fin": [(69.8,19.1,72),(76.1,82,3),(80.5,82.4,132)],
        "vein-chips": [(70.4,23.9,110),(74.1,29.4,161),(75.7,79.6,160)],
        "low-crown": [(76.9,31.6,156),(82.2,35,98),(83,85.1,41)],
    }.items():
        assert name in STONES
        for x,z,yaw in sites:
            place(rows,ground,"decor/banks",name,x,z,yaw)
    for name,sites in {
        "three-rail": [(23.4,33,134),(47,44.8,171)],
        "stile-foot": [(24.7,34.5,121),(48.9,45.1,171)],
        "fruit-edging": [(34.4,44.8,165),(22.6,38.3,4)],
        "flood-hurdle": [(68.5,29.6,138),(71.1,31.5,151)],
        "split-pale": [(39.6,33.1,141),(20.8,38.1,164)],
        "hazel-bind": [(41.3,34.3,149),(43.4,35.3,161)],
        "sagging-rail": [(27.7,49.2,118),(28.8,51.4,118)],
        "white-posts": [(29.3,43.4,163),(30.9,43.9,163)],
    }.items():
        assert name in BORDERS
        for x,z,yaw in sites:
            place(rows,ground,"decor/hurdles",name,x,z,yaw)
    for name,sites in {
        "field-oats": [(55.7,36.2),(57.2,35.9),(60,34.6),(68.7,28.9),(71.4,31.1)],
        "white-spray": [(53.9,35.3),(57.3,34.7),(32.1,43.6),(39.7,33.5)],
        "bee-balm": [(55,36.8),(29.8,43.6),(64,33),(24,34)],
        "sun-cups": [(54.1,36.7),(58.8,35.9),(43,35.5),(48.2,44.6)],
        "broom-grass": [(57.8,36.7),(60.4,35.1),(66.9,31.6),(68.5,30.4),(77,81.8)],
        "amber-rim": [(54.9,34.4),(56.8,35.9),(34.1,44.4),(21.6,38.7)],
        "crown-fern": [(28.6,62.1),(32.4,67.3),(35,66),(38,74.5),(41.6,70.1),(75,82)],
        "ditch-fern": [(27.6,50.1),(29.6,64),(34.7,68.3),(37.5,73.6),(40.1,69.4)],
    }.items():
        for i,(x,z) in enumerate(sites):
            place(rows,ground,"decor/banks",name,x,z,i*137,1.12)
