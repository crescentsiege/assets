"""Check shipped party, quest and charter joins against their world and journal data."""
from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from pathlib import Path
import subprocess
import tomllib
from quest_givers import giver_templates
from PIL import ImageFont

P = Path(__file__).resolve().parents[1] / "package"


def read(path):
    with (P / path).open("rb") as stream:
        return tomllib.load(stream)


def rows(name):
    return read(f"tables/{name}.toml")["row"]


def index(name):
    return {row["id"]: row for row in rows(name)}


def contracts(strings):
    zones, maps = index("zones"), index("quest_maps")
    quests, pins = index("quests"), index("quest_locations")
    templates, items = index("npc_templates"), index("items")
    headings = index("quest_headings")
    icons = read("profile/ui/quests_party.toml")["nqp"]["viewer"]["reward_icons"]
    for kind, name in (("experience", "Experience"), ("money", "Copper")):
        display = items[icons[kind]]
        assert strings[display["name"]] == name
        assert (P / display["icon"]).with_suffix(".png").is_file()
    # Experience uses a display row only. Quest payouts remain numeric.
    assert all(r.get("item") != icons["experience"] for step in rows("quest_steps") for r in step.get("rewards", []))
    # The native contract list appends a localized state to the title.
    menu = read("ui/layouts/npc_dialogue_menu.cslayout")["root"]
    groups = [g for g in menu["children"] if g["id"].startswith("group_menu_")]
    assert len(groups) == 14
    for group in groups:
        caption, = (c for c in group["children"][0]["children"] if c["id"] == "label")
        scale = round(caption["font"]["size"] * 4 / 3)
        font = ImageFont.truetype(P / "fonts/notosans/regular.ttf", scale)
        width = caption["rect"][2] - caption["rect"][0] - 8
        for quest in quests.values():
            for status in ("quests.suffix_active", "quests.suffix_ready"):
                text = strings[quest["title"]] + " " + strings[status]
                assert font.getlength(text) <= width, (text, width)
    sites = defaultdict(set)
    events = {}
    for z, zone in zones.items():
        world = read(zone["server"])
        for spawn in world.get("spawn", []):
            sites[spawn["template"]].add(z)
        events[z] = {e["id"] for e in read(world["events"])["event"]} if "events" in world else set()
    for pin in pins.values():
        chart = maps[pin["zone"]]
        assert set(chart["zones"]) <= zones.keys() and (P / chart["image"]).with_suffix(".png").exists()
        if "template" in pin:
            assert pin["template"] in templates and sites[pin["template"]].intersection(chart["zones"]), pin
        x0, z0, x1, z1 = chart["area"]
        assert all(x0 <= pt["x"] <= x1 and z0 <= pt["z"] <= z1 for pt in pin["points"]), pin
        assert all(pin[key] in strings for key in ("name", "description", "caption"))
    steps = defaultdict(list)
    for step in rows("quest_steps"):
        steps[step["quest"]].append(step)
        pin = pins[step["location"]]
        assert step["quest"] in quests and step["npc"] in templates and pin["zone"] in sites[step["npc"]], step
        for kill in step.get("kills", []):
            area = pins[kill["label"]]["zone"]
            assert kill["count"] > 0 and all(area in sites[n] for n in kill["templates"]), kill
        for need in step.get("needs", []):
            assert need["item"] in items and need["count"] > 0 and need["source"] in pins, need
        for reward in step["rewards"]:
            assert reward["count"] > 0 and (reward["kind"] != "item" or reward["item"] in items), reward
        assert all(value in strings for key, value in step.items() if key.startswith("text_"))
    graph = {n: q.get("requires", []) for n, q in quests.items()}
    assert set(TopologicalSorter(graph).static_order()) == quests.keys()
    for n, q in quests.items():
        assert q["heading"] in headings and all(q[k] in strings for k in ("title","summary","description"))
        assert 1 <= len(q["giver"]) <= 8 and all(pins[q["location"]]["zone"] in sites[g] for g in giver_templates(q)), q
        national = {65: 1, 66: 2, **dict.fromkeys(range(100,115), 2), **dict.fromkeys(range(120,135), 1)}
        nations = [national[n]] if n in national else []
        classes = [n-140] if 141 <= n <= 144 else []
        assert q.get("nations", []) == nations and q.get("classes", []) == classes, q
        for giver in q["giver"]:
            assert giver.get("nations", []) == nations and giver.get("classes", []) == classes, (n, giver)
        ordered = sorted({s["step"] for s in steps[n]})
        assert ordered and ordered == list(range(1, ordered[-1] + 1))
    for script in rows("quest_scripts"):
        n = script["quest"]
        for key, event in script.items():
            if key.endswith("_event"):
                actors = giver_templates(quests[n]) if key == "start_event" else [s["npc"] for s in steps[n]]
                assert all(any(event in events[z] for z in sites[a]) for a in actors), script
    bands = {1, 2, 5, 6, 7, 8}
    helpers = {r["zone"] for r in rows("helper_messages") if r["event"] == "zone_enter"}
    config = read("profile/ui/quests_party.toml")["nqp"]["board"]
    shared = read("profile/quests_party.toml")["board"]
    assert bands <= helpers and {r["zone"] for r in config["zone_names"]} == bands
    assert len(config["level_texts"]) == 1 + len(shared["level_bands"])
    assert config["rows"] == shared["page_size"] == 12 and all(key in strings for key in config["level_texts"])
    party = read("profile/ui/quests_party.toml")["nqp"]["party"]
    icons = party["class_icons"]
    class_ids = set(index("classes"))
    assert class_ids == {cls for row in icons for cls in row["classes"]}
    for cls in class_ids:
        image, = [r["image"] for r in icons if cls in r["classes"]]
        assert (P/image).with_suffix(".png").is_file(), image
    roster = read("ui/layouts/party.cslayout")["root"]
    nodes = {n["id"]: n for n in roster["children"]}
    for i in range(8):
        name, level, button = (nodes[f"{role}_{i}"] for role in ("static_name", "txt_level", "btn_up"))
        assert level["kind"] == "text" and nodes[f"class_{i}"]["kind"] == "area"
        assert name["rect"][2] <= level["rect"][0] < level["rect"][2] <= button["rect"][0]
    notices = rows("schedules")
    assert len({r["at"] for r in notices}) == len(bands)
    assert all(r["to"] == "world" and 0 <= r["at"] < 86400 and r["text"] in strings for r in notices)
    counts = Counter(pins[q["location"]]["zone"] for q in quests.values())
    matches = read("profile/war.toml")
    reserved = set(matches["duel"]["arenas"] + matches["arena"]["stadium_zones"])
    assert counts.keys() == zones.keys() - reserved
    print(f"{len(quests)} contracts, {sum(map(len, steps.values()))} step variants, {len(pins)} locations. "
          + ", ".join(f"{strings[zones[z]['name']]} {counts[z]}" for z in sorted(counts)))


def charter(strings):
    tiers, duties, cloaks = (index(name) for name in ("clan_tiers", "clan_duties", "clan_cloaks"))
    assert len(tiers) <= 32 and len(duties) <= 32 and len(cloaks) <= 4096
    assert [r["member_max"] for r in tiers.values()] == [12, 24, 36, 48, 64]
    for d in duties.values():
        assert 0 <= d.get("max", 0) <= 65535 and 0 <= d["sort"] <= 255
        assert not (d.get("external") and d["appointable"])
        assert d["label"] in strings and d["field_label"] in strings
    assert all(r["score"].removeprefix("stat.") in {s["key"] for s in rows("stats")}
               for r in rows("rankings") if r["subject"] == "character")
    prices = rows("clan_cloak_prices")
    assert {r["cloak"] for r in prices} == cloaks.keys()
    for row in prices:
        cloak = cloaks[row["cloak"]]
        assert row["price"] > 0 and row["min_tier"] == cloak["tier"] in tiers
        assert 1 <= row["max_grade"] == cloak["grade"] <= 3 and cloak["label"] in strings
        if "texture" in cloak:
            assert (P / cloak["texture"]).with_suffix(".png").exists()
    # This rule uses the common Lua/Luau syntax. Execute the shipped rule across each promotion boundary.
    program = """local tier = dofile(arg[1]).clan_tier
for _, pair in ipairs({{0,1},{119,1},{120,2},{359,2},{360,3},{899,3},{900,4},{1799,4},{1800,5}}) do
    assert(tier({points=pair[1]}) == pair[2])
end
"""
    subprocess.run(["lua", "-", P / "profile/rules/clan_tier.luau"], input=program, text=True, check=True)
    print(f"{len(tiers)} tiers, {len(duties)} duties, {len(cloaks)} priced cloaks and both national-point feeds checked.")


if __name__ == "__main__":
    strings = {}
    for path in (P / "strings/en").glob("*.toml"):
        strings.update(read(path))
    contracts(strings)
    charter(strings)
