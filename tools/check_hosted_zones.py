"""Check M6 package bindings, walk masks and the permanent Bellwater exit-test encounter."""
from spawn_geometry import bounds, centre, clearance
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


def check_hunting_camps(zones):
    templates = {row["id"]: row for row in read(PACKAGE / "tables/npc_templates.toml")["row"]}
    combat = {r["id"]: r for r in read(PACKAGE / "tables/npc_combat.toml")["row"]}
    contacts = read(PACKAGE / "profile/controls/controls.toml")["move"]
    passable = set(contacts["npc_never_collide"])
    assert {templates[t]["look"] for t in (301, 302)} <= passable
    assert not {templates[t]["look"] for t in range(303, 309)} & passable
    camps = {}
    for zone in zones:
        server = read(PACKAGE / zone["server"])
        data = (PACKAGE / server["walk_grid"]).read_bytes()
        _, _, _, cols, rows, _ = struct.unpack_from("<3f3I", data, 40)
        mask = np.frombuffer(data, dtype=np.uint8, count=rows * cols, offset=64).reshape(rows, cols)
        x, _, z = server["start"]["position"]
        seen = reachable(mask, (int(x), int(z)))
        monsters = []
        for spawn in server.get("spawn", []):
            if templates[spawn["template"]]["kind"] != "monster":
                assert spawn.get("count", 1) == 1, (zone["id"], spawn)
                continue
            assert 3 <= spawn["count"] <= 8 and spawn["respawn"] >= 30, spawn
            assert spawn["move"] == "wander" and spawn["placement"] == "random", spawn
            left, top, right, bottom = bounds(spawn)
            a, b, c, d = spawn["confine"]
            assert a <= left < right <= c and b <= top < bottom <= d, spawn
            assert all((i, j) in seen for j in range(int(b), int(d) + 1)
                       for i in range(int(a), int(c) + 1)), (zone["id"], spawn)
            if zone["id"] == 1 and combat[spawn["template"]]["aggression"] == "aggressive":
                # Preserve the level-one approach from the green to the ferry road.
                for t in np.linspace(0, 1, 65):
                    assert clearance(30 + 32*t, 37 + 17*t, bounds(spawn)) > 10, spawn
            if zone["id"] == 1:
                # New arrivals leave the green facing this stretch of ferry road.
                # Wandering creatures can obstruct movement anywhere in their confinement.
                start_x, _, start_z = server["start"]["position"]
                heading = server["start"]["heading"]
                if templates[spawn["template"]]["look"] not in passable:
                    for metres in np.linspace(0, 30, 121):
                        px = start_x + metres*np.sin(heading)
                        pz = start_z + metres*np.cos(heading)
                        assert clearance(px, pz, spawn["confine"]) >= 2, spawn
                # A target just outside the leash makes the NPC abandon combat.
                assert max(left-a, top-b, c-right, d-bottom) >= 4, spawn
            monsters.append(spawn)
        camps[zone["id"]] = monsters
    locations = {r["id"]: r for r in read(PACKAGE / "tables/quest_locations.toml")["row"]}
    for step in read(PACKAGE / "tables/quest_steps.toml")["row"]:
        for kill in step.get("kills", []):
            location = locations[kill["label"]]
            packs = [s for s in camps[location["zone"]] if s["template"] in kill["templates"]]
            assert any(s["count"] >= kill["count"] for s in packs), (step["quest"], kill)
            for pin in location.get("points", []):
                assert any(clearance(pin["x"], pin["z"], bounds(s)) == 0 for s in packs), location
    print("Simultaneous hunting monsters by zone",
          {zone: sum(s["count"] for s in rows) for zone, rows in camps.items() if rows})


def check():
    zones = read(PACKAGE / "tables/zones.toml")["row"]
    check_hunting_camps(zones)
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
            spawn = min((s for s in zone["spawn"] if s["template"] == 301),
                        key=lambda s: (centre(s)[0]-start[0])**2 + (centre(s)[2]-start[2])**2)
            sx, _, sz = centre(spawn)
            assert (sx - start[0])**2 + (sz - start[2])**2 <= 25**2
            assert mask[int(sz)-3:int(sz)+4, int(sx)-3:int(sx)+4].all()
            assert (int(sx), int(sz)) in reachable(mask, (int(start[0]), int(start[2])))
    assert war_spawns and objective_spawns
    print(f"Resolved {war_spawns} spawn-to-war references and {objective_spawns} objective links.")
    solar = read(PACKAGE / "zones/embercut.cszsrv")
    merchant, = (s for s in solar["spawn"] if s["template"] == 261)
    assert {(r["nation"],r["zone"]) for r in read(PACKAGE / "profile/characters.toml")["start"]} == {(1,9),(2,10)}
    assert merchant["move"] == "stand"
    chimebacks = [s for s in read(PACKAGE / "zones/terrace.cszsrv")["spawn"] if s["template"] == 390]
    assert len(chimebacks) == 3 and sum(s["count"] for s in chimebacks) == 16
    kites = [s for s in read(PACKAGE / "zones/terrace.cszsrv")["spawn"] if s["template"] in (391, 392)]
    assert len(kites) == 4 and sum(s["count"] for s in kites) == 16
    bell_crew = [s for s in read(PACKAGE / "zones/terrace.cszsrv")["spawn"] if s["template"] in (244, 245)]
    assert sorted(s["template"] for s in bell_crew) == [244, 245]
    assert all(s["count"] == 1 and s["move"] == "stand" for s in bell_crew)
    skaters = [s for s in read(PACKAGE / "zones/copper.cszsrv")["spawn"] if s["template"] == 393]
    assert len(skaters) == 3 and sum(s["count"] for s in skaters) == 16
    lanterns = [s for s in read(PACKAGE / "zones/copper.cszsrv")["spawn"] if s["template"] in (394, 395)]
    assert len(lanterns) == 4 and sum(s["count"] for s in lanterns) == 18
    readers = [s for s in read(PACKAGE / "zones/copper.cszsrv")["spawn"] if s["template"] in (246, 247)]
    assert sorted(s["template"] for s in readers) == [246, 247]
    assert all(s["count"] == 1 and s["move"] == "stand" for s in readers)
    assert spawn_count == 116 + 2 * 14 + len(chimebacks) + len(kites) + len(bell_crew) + len(skaters) + len(lanterns) + len(readers)
    npcs = {r["id"]: r for r in read(PACKAGE / "tables/npc_templates.toml")["row"]}
    combat = {r["id"]: r for r in read(PACKAGE / "tables/npc_combat.toml")["row"]}
    assert npcs[394]["look"] == npcs[395]["look"] == 394
    assert all(combat[i]["special_skill"] == 954 and combat[i]["special_chance"] > 0 for i in (394, 395))
    assert combat[393]["special_skill"] == 953 and combat[393]["special_chance"] > 0
    assert npcs[301]["attackable"] and npcs[301]["level"] == 1 and combat[301]["attack"] > 0
    assert npcs[371]["level"] == 27 and combat[371]["aggression"] == "aggressive"
    court = next(r for r in zones if r["id"] == 10)
    assert (PACKAGE / court["minimap"]).with_suffix(".png").is_file() and court["talk_other_nations"]
    assert all(not npcs[i]["attackable"] and "invulnerable" in combat[i]["flags"] for i in (254, 255, 256, 261))
    assert combat[261]["shop"] == 1
    with Image.open(ROOT / "src/zones/embercut-walk.png") as grid:
        connected = reachable(np.asarray(grid) != 0, (41, 52))
    for spawn in solar["spawn"]:
        x, _, z = centre(spawn)
        assert (int(x), int(z)) in connected, spawn
    assert any(s["template"] == 301 for s in solar["spawn"])
    print(f"M6 hosts {len(zones)} zones, {spawn_count} spawn rows and {len(npcs)} paired templates. "
          "Bellwater's Reed Skipper is reachable with seven metres of clear ground across its spawn.")


if __name__ == "__main__":
    check()
