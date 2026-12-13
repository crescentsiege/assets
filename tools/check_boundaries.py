"""Check the walk band and inside-facing player wall against the surveyed skyline."""
from pathlib import Path
import struct
import tomllib

import numpy as np
from PIL import Image

P = Path(__file__).resolve().parents[1] / "package"
BANKS = {"reach": 15, "sedge": 7, "chalkbank": 24, "fen": 18, "copper": 18, "terrace": 15, "weir": 32, "spillway": 10, "embercut": 18, "stillmere": 18}


def check_bank(zone, inset):
    scene = tomllib.loads((P / f"zones/{zone}.zone.toml").read_text())
    terrain = tomllib.loads((P / scene["terrain"]).with_suffix(".terrain.toml").read_text())
    size = (terrain["samples_per_side"] - 1) * terrain["cell_size"]
    far = size - inset
    ring = [[inset, inset], [far, inset], [far, far], [inset, far], [inset, inset]]
    wall, = [w for w in scene["walls"] if w["points"] == ring]
    assert wall["arrival"] and wall["facing"] == "right", zone
    low, high = terrain["height"]["range"]
    samples = low + np.asarray(Image.open(P / terrain["height"]["image"]), dtype=float) * (high-low)/65535
    mask = np.asarray(Image.open(P.parent / f"src/zones/{zone}-walk.png")) != 0
    assert mask.shape == (size, size), zone
    edge = round(inset / terrain["cell_size"])
    clearances = []
    # From 12 m above the bank (10 m orbit plus character), the nearer crest
    # must hide the last terrain vertex. The camera also collides with the wall.
    for _ in range(4):
        assert not mask[:inset].any(), zone
        for column in range(edge, samples.shape[1] - edge):
            section = samples[:edge+1, column]
            ray = np.linspace(section[0], section[-1] + 12, len(section))
            clearances.append(np.max(section[1:-1] - ray[1:-1]))
        samples = np.rot90(samples)
        mask = np.rot90(mask)
    assert min(clearances) > 0, (zone, min(clearances))
    print(f"{zone}: {inset} m closed, {len(clearances)} bank sight lines, minimum crest clearance {min(clearances):.2f} m.")


def check_courts():
    scene = tomllib.loads((P / "zones/match-court.zone.toml").read_text())
    wall, = scene["walls"]
    corners = [[78, 23], [126, 23], [126, 56], [78, 56], [78, 23]]
    assert wall["points"] == corners and wall["facing"] == "right" and wall["arrival"]
    from check_reach import collision_mesh
    original = "obj/blocking/front/levee-wall.glb"
    gallery = ("judge-balcony east-box harbour-bay narrow-stalls sounders-loge dry-box "
               "scribe-desk rain-house weighing-box tally-bay bead-seats watchers open-bench")
    allowed = {original, *(f"obj/blocking/galleries/{name}.glb" for name in gallery.split())}
    sections = [o for o in scene["objects"] if o["shape"] in allowed]
    assert len(sections) == 14 and {o["shape"] for o in sections} == allowed
    hull = collision_mesh(P / original)
    horizontal = {(x, z) for x in (84, 96, 108, 120) for z in (22, 57)}
    vertical = {(x, z) for x in (77, 127) for z in (28.5, 39.5, 50.5)}
    assert {tuple(o["position"][::2]) for o in sections} == horizontal | vertical
    for section in sections:
        across = tuple(section["position"][::2]) in horizontal
        turn = [0, 0, 0, 1] if across else [0, 2**-.5, 0, 2**-.5]
        assert np.allclose(section["rotation"], turn)
        assert section["scale"] == [1.015 if across else .935, 1.45, 1]
        assert np.array_equal(collision_mesh(P / section["shape"]), hull), section["shape"]
    for zone in ("measure", "court"):
        server = tomllib.loads((P / f"zones/{zone}.cszsrv").read_text())
        data = (P / server["walk_grid"]).read_bytes()
        cols, rows = struct.unpack_from("<II", data, 52)
        mask = np.frombuffer(data, offset=64, count=cols*rows, dtype=np.uint8).reshape(rows, cols)
        assert not (mask[:23].any() or mask[56:].any() or mask[:, :78].any() or mask[:, 126:].any())
        for bind in [server["start"], *server["bind"]]:
            x, _, z = bind["position"]
            assert mask[int(z), int(x)]
    print("Measure and Court share 14 stone sections; starts and binds lie inside both instances.")


if __name__ == "__main__":
    check_courts()
    for name, inset in BANKS.items():
        check_bank(name, inset)
