"""Check M6 package bindings, walk masks and the permanent Bellwater exit-test encounter."""
import struct
import sys
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image

from check_sedge import reachable

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "package"


sys.path.insert(0, str(ROOT / "src/zones"))
from waygates import block_piers


def read(path):
    return tomllib.loads(path.read_text())


def check():
    zones = read(PACKAGE / "tables/zones.toml")["row"]
    assert {r["id"] for r in zones} == set(range(1, 13))
    wars = {war["id"]: war["zones"] for war in read(PACKAGE / "profile/war.toml")["war"]}
    objectives = read(PACKAGE / "tables/war_objectives.toml")["row"]
    war_spawns = 0
    objective_spawns = 0
    spawn_count = 0
    for row in zones:
        path = Path(row["server"])
        assert (PACKAGE / path).read_bytes() == (ROOT / "src" / path).read_bytes(), path
        zone = read(PACKAGE / path)
        spawn_count += len(zone.get("spawn", []))
        for spawn in zone.get("spawn", []):
            war = spawn.get("war")
            if war is not None:
                assert row["id"] in wars.get(war, ()), (path, spawn, "invalid war for zone")
                war_spawns += 1
            if "objective" in spawn:
                matches = [o for o in objectives
                           if o["kind"] in ("keeper", "monument") and o["link"] == spawn["objective"]
                           and o["zone"] == row["id"] and (war is None or o["war"] == war)]
                assert matches, (path, spawn, "missing war objective in zone")
                objective_spawns += 1
        recipe = read(ROOT / "src" / Path(zone["walk_grid"]).with_suffix(".walk.toml"))
        grid = (PACKAGE / zone["walk_grid"]).read_bytes()
        assert struct.unpack_from("<4sHHI", grid) == (b"CSBW", 1, 0, 2)
        head, head_at, head_size, cells, cells_at, size = struct.unpack_from("<4sII4sII", grid, 12)
        assert (head, head_size, cells) == (b"HEAD", 24, b"CELL")
        x, z, cell, cols, rows, flags = struct.unpack_from("<3f3I", grid, head_at)
        assert ([x, z], cell, bool(flags)) == (recipe["origin"], recipe["cell"], recipe["z_high_closed"])
        with Image.open(ROOT / "src" / recipe["image"]) as image:
            authored = np.asarray(image) != 0
        if "bounds" in recipe:
            x0, z0, x1, z1 = recipe["bounds"]
            authored[:z0] = authored[z1:] = False
            authored[:, :x0] = authored[:, x1:] = False
        if zone.get("warp"):
            block_piers(authored, Path(path).stem, recipe["origin"], cell)
        mask = np.frombuffer(grid, dtype=np.uint8, count=size, offset=cells_at).reshape(rows, cols)
        assert np.array_equal(mask, authored), path
        if row["id"] == 1:
            start = zone["start"]["position"]
            spawn, = (s for s in zone["spawn"] if s["template"] == 301)
            sx, _, sz = spawn["position"]
            assert (sx - start[0])**2 + (sz - start[2])**2 <= 25**2
            assert mask[int(sz)-3:int(sz)+4, int(sx)-3:int(sx)+4].all()
            assert (int(sx), int(sz)) in reachable(mask, (int(start[0]), int(start[2])))
    assert war_spawns and objective_spawns
    print(f"Resolved {war_spawns} spawn-to-war references and {objective_spawns} objective links.")
    solar = read(PACKAGE / "zones/embercut.cszsrv")
    merchant, = (s for s in solar["spawn"] if s["template"] == 261)
    assert {(r["nation"],r["zone"]) for r in read(PACKAGE / "profile/characters.toml")["start"]} == {(1,1),(2,10)}
    assert merchant["move"] == "stand" and spawn_count == 115
    npcs = {r["id"]: r for r in read(PACKAGE / "tables/npc_templates.toml")["row"]}
    combat = {r["id"]: r for r in read(PACKAGE / "tables/npc_combat.toml")["row"]}
    assert npcs[301]["attackable"] and npcs[301]["level"] == 1 and combat[301]["attack"] > 0
    assert npcs[371]["level"] == 27 and combat[371]["aggression"] == "aggressive"
    court = next(r for r in zones if r["id"] == 10)
    assert (PACKAGE / court["minimap"]).with_suffix(".png").is_file() and court["talk_other_nations"]
    assert all(not npcs[i]["attackable"] and "invulnerable" in combat[i]["flags"] for i in (254, 255, 256, 261))
    assert combat[261]["shop"] == 1
    with Image.open(ROOT / "src/zones/embercut-walk.png") as grid:
        connected = reachable(np.asarray(grid) != 0, (41, 52))
    for spawn in solar["spawn"]:
        x, _, z = spawn["position"]
        assert (int(x), int(z)) in connected, spawn
    assert any(s["template"] == 301 for s in solar["spawn"])
    print(f"M6 hosts {len(zones)} zones, {spawn_count} spawn rows and {len(npcs)} paired templates. "
          "Bellwater's Reed Skipper is reachable with seven metres of clear ground across its spawn.")


if __name__ == "__main__":
    check()
