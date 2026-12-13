"""Cross-check milestone profile settings with their item, war, zone and UI records."""
from decimal import Decimal
import tomllib

from check_budgets import glb
from check_charter import ROOT, read, rows


def descendants(node):
    yield node
    for child in node.get("children", []):
        yield from descendants(child)


def check():
    profile = ROOT / "src/profile"
    for source in profile.rglob("*.toml"):
        with source.open("rb") as stream:
            tomllib.load(stream)
    registry = read("src/ui/windows.toml")
    assert registry == read("package/profile/ui/windows.toml")
    layouts = {}
    for window, row in registry.items():
        paths = row["layout"]
        for path in paths.values() if isinstance(paths, dict) else [paths]:
            layouts[window] = list(descendants(read("package/" + path)["root"]))

    def ids(window, kind):
        return {node["id"] for node in layouts[window] if node["kind"] == kind}

    hand = read("package/profile/entities/entities.toml")["weapon_kinds"]
    names = [r["name"] for r in hand]
    assert len(names) == len(set(names))
    bindings = read("package/profile/entities/bindings.toml")["binding"]
    assert all(row.get("weapon", "none") in {*names, "none"} for row in bindings)

    items = read("src/profile/m8/items.toml")
    bundle = items["ground"]
    shape = glb(bundle["model"])
    hull = shape["nodes"][0]["extensions"]["CS_shape"]["collision"]
    assert "mesh" in shape["nodes"][hull] and "CS_collision" in shape["extensionsUsed"]
    assert 0.01 <= bundle["model_scale"] <= 100 and -10 <= bundle["model_offset"] <= 10
    assert items["repair"] == {"divisor": 2, "cannot_when": "false"}
    m8 = read("src/profile/m8/ui/items.toml")["iwn"]
    market = read("src/profile/m13/ui/items.toml")["iwn"]
    assert all(row in market["area_kinds"] for row in m8["area_kinds"])
    for key in ("shop", "count_dialog"):
        assert m8[key] == market[key]
    for service in rows("item_services").values():
        window = service["window"]
        roles = market["services"][service["key"]]["cells"]
        assert {r["role"] for r in roles if r["role"] != "result"} == {i["role"] for i in service["inputs"]}
        assert all(set(r["controls"]) <= ids(window, "area") for r in roles)
    areas = rows("inventory_areas")
    for window, kind, count in [("inventory","worn",areas[0]["size"]), ("inventory","bag",areas[1]["size"]),
                                ("storage","storage",areas[2]["size"] // areas[2]["pages"])]:
        cells = [n for n in layouts[window] if n.get("area_kind") == kind]
        assert {int(n["id"].split("_")[-1]) for n in cells} == set(range(count))
    field, = [n for n in layouts["count_dialog"] if n["kind"] == "entry"]
    assert field["id"] == "edit_trade" and field["digits"] and field["replace_on_first_key"] and field["max_bytes"] == 20
    assert {"btn_ok", "btn_cancel"} <= ids("count_dialog", "button")
    assert "String_PersonTradeEdit_Msg" in ids("count_dialog", "text")
    strings = read("src/profile/m8/strings/en/item.toml")
    assert {"items.count.amount", "items.count.quantity"} <= strings.keys()

    skills = read("src/profile/m9/skills.toml")
    assert skills["skills"] == dict(range_margin=0, range_margin_ground=0, range_target_radius=True,
                                    range_caster_radius=False, range_tolerance=1, area_skip_protected=False)
    assert skills["hotkeys"]["cooldown"]["shape"] == "fan"
    controls = read("src/profile/m9/controls/controls.toml")["hotkeys"]
    bars = skills["hotkeys"]["window"]["layouts"]
    assert len(bars) == controls["layouts"]
    for bar in bars:
        group, = [n for n in layouts["hotkeys"] if n["id"] == bar["group"]]
        for key, kind in [("slots","area"), ("icons","image"), ("names","text"), ("counts","text")]:
            assert len(bar[key]) == controls["slots"]
            assert set(bar[key]) <= {n["id"] for n in group["children"] if n["kind"] == kind}
        assert bar["page"] in ids("hotkeys", "text")
    wars = read("src/profile/m12/war.toml")
    by_id = {war["id"]:war for war in wars["war"]}
    strings = read("src/profile/m12/strings/en/weir.toml")
    for war in by_id.values():
        assert isinstance(war["reward_online"], bool)
        for event, key in war.get("notices", {}).items():
            assert key in strings
            if event in ("won","lost"):
                assert "{nation}" in strings[key]
    for castle in wars["castle"]:
        siege = by_id[castle["war"]]
        assert siege["kind"] == "siege" and siege["max_minutes"] > 0
        assert rows("hostility")[siege["hostility"]]["players"] == "not_alliance"
        if "objective" in castle:
            monument, = [r for r in rows("war_objectives").values()
                         if (r["war"], r["index"]) == (siege["id"], castle["objective"])]
            assert monument["kind"] == "monument" and "{clan}" in strings[siege["notices"]["capture"]]
        assert 0 <= castle["rate_default"] <= castle["rate_max"]
    sections = {r["section"]:r for r in read("src/tables/board_sections.toml")["row"]}
    for source in wars["board"]["sections"]:
        row = sections[source["section"]]
        assert row["rows"] == source["rows"]
        group, = [n for n in layouts["vote_board"] if n["id"] == row["group"]]
        assert {f"id_{i}" for i in range(row["rows"])} <= {n["id"] for n in descendants(group)}

    otter = rows("companion_kinds")[1]
    def growth(stat, level):
        rate = int(Decimal(str(otter[stat + "_level"])) * 10000)
        return rate * (level - 1) // 10000
    assert [(growth("attack", lv), growth("defence", lv)) for lv in (1, 2, 11, otter["level_max"])] == [(0,0),(0,0),(7,4),(7,4)]
    session = read("src/profile/m13/market-session.toml")
    assert rows("items")[session["pennant"]]["slots"] == [session["worn_slot"]]
    for zone in rows("zones").values():
        server = read("src/" + zone["server"])
        walk = server["walk_grid"].replace(".cswalk", ".walk.toml")
        assert read("src/" + walk)["cell"] > 0
        assert (ROOT / "package" / zone["zone"].replace(".cszone", ".zone.toml")).is_file()
        if "events" in server:
            assert read("src/" + server["events"])["format"] == 1
    print(f"Staged settings: {len(registry)} registered windows, {len(by_id)} wars, four zone links and familiar growth checked.")


if __name__ == "__main__":
    check()
