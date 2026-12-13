"""Check the joins from a Bellwater creation choice through dressing, skills and encounters."""

from spawn_geometry import centre
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "package"
sys.path.insert(0, str(ROOT / "src/reach"))
from landscape import ground


def read(path):
    return tomllib.loads(path.read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check():
    tables = {
        p.stem: read(p)["row"] for p in (PACKAGE / "tables").glob("*.toml") if p.name != "provenance.toml"
    }
    compiled = set(tables)
    staged = {p.stem: read(p)["row"] for p in (ROOT / "src/tables").glob("*.toml")}
    shipping_count = sum(map(len, tables.values()))
    key_fields = {
        "levels": ("level",),
        "class_changes": ("from", "to"),
        "object_motions": ("kind","open"),
        "clan_cloak_prices": ("cloak",),
        "fortune_cards": ("card",),
        "fortune_weights": ("fortune",),
        "board_sections": ("section",),
        "production": ("code", "index"),
        "service_recipes": ("service", "id"),
        "quest_steps": ("quest", "step", "variant"),
        "quest_scripts": ("quest",),
        "skill_effects": ("skill", "order"),
        "drop_entries": ("table", "index"),
        "shop_items": ("shop", "page", "place"),
    }
    # Reconcile shipping data with its source before adding future-only rows for
    # the cross-milestone route rehearsal. Match every member of compound keys.
    names = {key for file in (ROOT/"src/profile").glob("*/strings/en/*.toml") for key in read(file)}
    def normalized(row):
        return {k: v.replace("-", "_") if isinstance(v, str) and v in names else v
                for k, v in row.items()}
    for table, source in staged.items():
        fields = key_fields.get(table, ("id",))
        def key(row):
            return tuple(row[f] for f in fields)
        pending = {key(row): row for row in source}
        require(len(pending) == len(source), f"duplicate staged key in {table}")
        shipping = tables.get(table, [])
        if table in compiled and table != "zones":
            require(pending.keys() <= {key(row) for row in shipping}, f"missing shipping rows in {table}")
        for row in shipping:
            if key(row) in pending:
                original = normalized(pending[key(row)])
                require(all(original.get(k) == v for k, v in row.items()), f"{table} differs at {key(row)}")
        tables[table] = [r for r in shipping if key(r) not in pending] + source
    keyed = {}
    for name, rows in tables.items():
        fields = key_fields.get(name, ("id",))
        keys = [r[fields[0]] if len(fields) == 1 else tuple(r[f] for f in fields) for r in rows]
        require(len(set(keys)) == len(rows), f"{name} repeats a domain key")
        keyed[name] = dict(zip(keys, rows))
    require(sorted(keyed["levels"]) == list(range(1, len(tables["levels"]) + 1)), "level sequence")
    # The M4 capture loader can apply global defaults to a creature with a much smaller rig.
    anim = read(PACKAGE / "profile/anim.toml")
    require(not anim.get("lower_range") and not anim.get("upper_range"), "store humanoid layers on player descriptors")
    creation = tables["creation"]
    pairs = {(r["race"], r["class"]) for r in creation}
    require(
        pairs == {(r, c) for r in keyed["races"] for c, job in keyed["classes"].items() if "create_slot" in job} and len(creation) == 32,
        "creation matrix",
    )
    visuals = {(r["model"], r["body"]): r for r in tables["item_looks"]}
    for row in creation:
        body, job = row["race"], row["class"]
        look = keyed["looks"][row["looks"]]
        descriptor = read(PACKAGE / look["character"])
        require(set(descriptor["layers"]) == {"lower", "upper"}, f"animation layers for {body}")
        require(
            body == look["body"]
            and set(descriptor["parts"]) == {"head", "hair", "upper", "lower", "hands", "feet"},
            f"base parts for {body}",
        )
        require(
            row["points"] == 6 and len(row["base"]) == len(tables["creation_stats"]),
            f"creation points for {body}",
        )
        equipped = [row["right_hand"], row["left_hand"], *row["parts"]]
        for slot, item_id in enumerate(equipped):
            if not item_id:
                continue
            item = keyed["items"][item_id]
            require(
                body in item["races"] and job in item["classes"] and slot in item["slots"],
                f"slot {slot} for {item_id}",
            )
            require(
                all(not equipped[b] for b in item.get("blocks", [])), f"blocked hand occupied for {item_id}"
            )
            visual = visuals[item["model"], body if slot >= 2 else 0]
            require(
                (PACKAGE / visual["part" if slot >= 2 else "plug"]).is_file(), f"missing visual for {item_id}"
            )

    skills = {s["icon"].split("/")[-1].split(".")[0]: s for s in tables["skills"]}
    stages = read(ROOT / "src/fx/skill-stages.toml")["skill"]
    for original in stages:
        skill = skills[original["label"]]
        require(
            all(skill.get(k) == v for k, v in original.items() if k != "label"),
            f"stage assignments for {original['label']}",
        )
    starter_fx = read(ROOT / "src/fx/effects.toml")["row"]
    require(all(keyed["effects"][r["id"]] == r for r in starter_fx), "effect event assignments")
    require(len(starter_fx) == 19 and len(stages) == 8, "starter stage coverage")
    for role in keyed["classes"]:
        require(sum(role in s["classes"] and not s.get("page") and s["required"] == 1 for s in skills.values()) == 2, f"starter skills for class {role}")
    for skill in tables["skills"]:
        require(
            any(e["skill"] == skill["id"] for e in tables["skill_effects"]),
            f"gameplay effect for {skill['name']}",
        )
    sounds = {n: r["asset"] for n, r in keyed["sound"].items()}
    for path in sounds.values():
        require((PACKAGE / path).with_suffix(".wav").is_file(), f"sound source {path}")
    for row in read(ROOT / "src/sound/events.toml")["event"]:
        require(all(n in sounds for n in row["variants"]), f"sound event {row['name']}")

    server = read(ROOT / "src/zones/reach.cszsrv")
    spawns = [spawn for file in (ROOT / "src/zones").glob("*.cszsrv") for spawn in read(file).get("spawn", [])]
    summons = {kind["template"] for kind in tables["companion_kinds"]}
    require(
        set(keyed["npc_templates"]) == set(keyed["npc_combat"]) == ({s["template"] for s in spawns} | summons),
        "NPC spawn coverage",
    )
    require(
        len(server["spawn"]) == 15 and {b["nation"] for b in server["bind"]} == set(keyed["nations"]),
        "spawn and bind count",
    )
    from check_chalkbank import floor
    for point in [server["start"], *server["spawn"], *server["bind"]]:
        x, y, z = centre(point, lambda x,z: floor("reach",x,z))
        require(
            0 <= x < 1024 and 0 <= z < 1024 and abs(y - floor("reach",x,z)) < 0.001, f"off-terrain position {point}"
        )
    for mob in (r for r in tables["npc_templates"] if r["kind"] == "monster"):
        drop = keyed["npc_combat"][mob["id"]]["drop_table"]
        require(
            any(r["table"] == drop and r["value"] in keyed["items"] for r in tables["drop_entries"]),
            f"drop from {mob['name']}",
        )
    require({keyed["drop_entries"][species, 0]["value"] for species in range(301, 309)}
            == set(range(410, 418)), "species loot coverage")
    shop_items = {r["item"] for r in tables["shop_items"]}
    for item in tables["items"]:
        if item["id"] < 500 and item.get("kind") in (3, 5):
            require(item["id"] in shop_items, f"secondary weapon unavailable {item['name']}")
    require(
        [r["npc"] for r in sorted(tables["quest_steps"], key=lambda r: r["step"]) if r["quest"] == 1] == [202, 205],
        "ridge and return hand-ins",
    )
    require(
        {(r["kind"], r["count"]) for step in tables["quest_steps"] if step["quest"] == 1 for r in step["rewards"]}
        == {("money", 7), ("experience", 12)},
        "ridge quest rewards",
    )
    from check_toll import check_toll
    check_toll(ROOT, keyed)
    from check_warrior import check_warrior
    check_warrior(ROOT, keyed)
    from check_pages import check_pages
    check_pages(ROOT, keyed)
    from check_ferry import check_ferry
    check_ferry(ROOT, keyed, visuals)
    print(
        f"Crescent profile: {len(compiled)} shipping tables ({shipping_count} rows), {len(staged)} staged tables ({sum(map(len, staged.values()))} rows); 32 loadouts, 8 starter skills, 19 stage bindings, {len(spawns)} spawns, {len(sounds)} sound rows."
    )


if __name__ == "__main__":
    check()
