"""Rehearse the national campaigns against shipped givers, drops, XP and travel."""
from collections import Counter
from pathlib import Path
import tomllib

from check_sedge import reachable
from check_waygates import navigation
from spawn_geometry import centre

PACKAGE = Path(__file__).resolve().parents[1] / "package"
CAMPAIGNS = [(2, 10, "embercut", 100), (1, 9, "stillmere", 120)]


def read(path):
    return tomllib.loads((PACKAGE / path).read_text())


def rows(table):
    return read(f"tables/{table}.toml")["row"]


def rehearse(nation, home, name, first):
    quests = {r["id"]: r for r in rows("quests")}
    pins = {r["id"]: r for r in rows("quest_locations")}
    mobs = {r["id"]: r for r in rows("npc_combat")}
    passable = read("profile/controls/controls.toml")["move"]["npc_never_collide"]
    pelts = tomllib.loads((PACKAGE.parent/"src/homelands/wildlife.toml").read_text())["animal"]
    for pelt in pelts:
        assert (pelt["id"] in passable) == (pelt["base"] in passable), pelt
    levels = [r["experience"] for r in rows("levels")]
    objectives = rows("quest_steps")
    drops = rows("drop_entries")
    server = read(f"zones/{name}.cszsrv")
    width = read(f"terrain/{name}.terrain.toml")
    metres = width["cell_size"] * (width["samples_per_side"] - 1)
    assert 1000 <= metres <= 2000
    x, _, z = server["start"]["position"]
    seen = reachable(navigation(server["walk_grid"]), (int(x), int(z)))
    for spawn in server["spawn"]:
        x, _, z = centre(spawn)
        assert (int(x), int(z)) in seen, spawn
    for pin in pins.values():
        if pin["zone"] == home:
            assert all((int(p["x"]), int(p["z"])) in seen for p in pin.get("points", [])), pin
    assert any(w["to_zone"] == 2 and nation in w["nations"] for w in server["warp"])
    assert any(w["to_zone"] == 5 for w in read("zones/sedge.cszsrv")["warp"])
    assert any(r["nation"] == nation and r["zone"] == home for r in read("profile/characters.toml")["start"])
    purse = Counter()
    xp = 0
    for i in range(12):
        q = quests[first+i]
        assert q["nations"] == [nation] and q["requires"] == ([first+i-1] if i else []), q
        assert 1+sum(xp >= cap for cap in levels) >= q["level_min"], (q["id"], xp)
        for step in sorted((r for r in objectives if r["quest"] == q["id"]), key=lambda s:s["step"]):
            for kill in step.get("kills", []):
                template, = kill["templates"]
                xp += kill["count"]*mobs[template]["experience"]
            for need in step.get("needs", []):
                source = pins[need["source"]]
                if source["kind"] == "monster":
                    mob = mobs[source["template"]]
                    drop, = (d for d in drops if d["table"] == mob["drop_table"] and d["value"] == need["item"])
                    assert drop["chance"] > 0 and drop["count_min"] >= 1
                    # Minimum XP if every requested item drops on the first kill.
                    fights = (need["count"] + drop["count_max"] - 1)//drop["count_max"]
                    xp += fights*mob["experience"]
                    purse[need["item"]] += need["count"]
                assert purse[need["item"]] >= need["count"] and need["consume"]
                purse[need["item"]] -= need["count"]
            for reward in step["rewards"]:
                if reward["kind"] == "item":
                    purse[reward["item"]] += reward["count"]
                if reward["kind"] == "experience":
                    xp += reward["count"]
    final = max((s for s in objectives if s["quest"] == first+11), key=lambda s:s["step"])
    assert pins[final["location"]]["zone"] == 5 and not quests[19]["requires"]
    assert xp >= levels[8], xp
    assert all(quests[q]["nations"] == [nation] for q in range(first+12,first+15))
    print(f"{name}: {metres:g} m, 12 linked contracts and 3 side quests. "
          f"Guaranteed level {1+sum(xp >= cap for cap in levels)} at Chalkbank ({xp} XP).")


if __name__ == "__main__":
    for campaign in CAMPAIGNS:
        rehearse(*campaign)
