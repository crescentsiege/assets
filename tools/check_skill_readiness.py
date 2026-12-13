#!/usr/bin/env python3
"""Follow the shipped skill journal, animation overlays, effects and sound refs for each class."""
import argparse
from collections import Counter, defaultdict
import csv
from functools import cache
import json
from pathlib import Path
import struct
import tomllib
import wave

from PIL import Image

from check_provenance import require
from entity_clips import clip_choices

PACKAGE = Path(__file__).resolve().parents[1] / "package"
CLASSES = {1: "Warrior", 2: "Rogue", 3: "Mage", 4: "Priest",
           5: "Breakwater Warden", 6: "Reed Courier", 7: "Kiln Seer", 8: "Tide Cantor"}
STANCES = {1: "one_handed", 2: "shield", 3: "two_handed", 4: "dagger",
           5: "bow", 6: "staff", 7: "mace"}


@cache
def read(path):
    with (PACKAGE / path).open("rb") as stream:
        return tomllib.load(stream)


def rows(name):
    return read(f"tables/{name}.toml")["row"]


def indexed(name):
    return {row["id"]: row for row in rows(name)}


def journal(strings, trees):
    keys = read("profile/controls/bindings.toml")["bind"]
    require(any(b["action"] == "window:skills" and "KeyK" in b["keys"] for b in keys), "journal shortcut")
    settings = read("profile/skills.toml")
    window = settings["window"]
    controls = {n["id"]: n for n in read("ui/layouts/skills.cslayout")["root"]["children"]}
    def control(key, kind):
        require(controls.get(key, {}).get("kind") == kind, f"skill journal {key}: expected {kind}")

    for name in ("prev", "next", "close"):
        control(name, "button")
    for name in ("points_free", "page_number"):
        control(name, "text")
    for index in range(window["slots"]):
        slot = f"slot_{index}"
        control(slot, "area")
        require(controls[slot]["area_kind"] == window["slot_area_kind"], slot)
        control(f"slot_name_{index}", "text")
    pages = indexed("skill_pages")
    for cls in CLASSES:
        visible = {n for r in window["show"] if cls in r["classes"] for n in r["controls"]}
        expected = set()
        for tree in trees.values():
            if cls not in tree["classes"]:
                continue
            control(f"tab_{tree['button']}", "button")
            require(bool(strings.get(tree["label"])), tree["label"])
            if page := tree.get("page"):
                require(cls in pages[page]["classes"], f"class {cls}, page {page}")
                for kind, prefix in (("button", "spend"), ("text", "page_points")):
                    name = f"{prefix}_{page}"
                    control(name, kind)
                    expected.add(name)
        require(visible == expected, f"class {cls}: training controls")
    changes = rows("class_changes")
    require(len(changes) == 4, "one commission per base class")
    for row in changes:
        base, promoted = row["from"], row["to"]
        require(1 <= base <= 4 and promoted == base + 4 and row["level"] == 12 and row["offered"]
                and not row["pages_reset"] and not row["money"], f"class {base}: commission")
        inherited = {p for p, page in pages.items() if base in page["classes"]}
        extended = {p for p, page in pages.items() if promoted in page["classes"]}
        require(len(inherited) == 2 and extended == inherited | {base + 8}, f"class {base}: elective pages")
        skill_book = rows("skills")
        require(all(promoted in s["classes"] for s in skill_book if base in s["classes"]), "inherited skills")
        require(all(promoted in item["classes"] for item in rows("items") if base in item.get("classes", [])),
                "commission equipment")
        require(indexed("classes")[promoted]["line"] == base, "promoted class line")
        trial = indexed("quests")[140 + base]
        require(trial["level_min"] == row["level"] and trial["classes"] == [base] and trial["repeat"] == "once",
                "commission trial")
        require({c["action"] for c in indexed("npc_menus")[trial["giver"][0]["template"]]["choices"]}
                >= {"class_change", "quests"}, "trainer services")
    dialog = read("ui/layouts/class_change.cslayout")["root"]
    buttons = {n["id"] for n in dialog["children"] if n["kind"] == "button"}
    labels = {n["id"] for n in dialog["children"] if n["kind"] == "text"}
    require({"accept", "cancel", "ok"} <= buttons and {"info", "message", "warning"} <= labels, "commission dialog")
    for skill_id in (970, 971, 972):
        skill = indexed("skills")[skill_id]
        require(not skill["classes"], f"companion skill {skill_id} must allow every class")
        require(strings.get(skill["description"]) and strings.get(skill["name"]), f"companion skill {skill_id} text")
        require((PACKAGE / skill["icon"]).with_suffix(".png").is_file(), f"companion skill {skill_id} icon")
        tree = trees[skill["tree"]]
        require(set(tree["classes"]) == set(CLASSES), f"companion skill {skill_id} must be reachable by every class")
    require(len({t["button"] for t in trees.values()}) == len(trees), "ambiguous tab buttons")
    placeholders = {"level": "value", "points": "value", "mp_need": "value",
                    "cast_time": "seconds", "cooldown": "seconds", "range": "metres"}
    lines = settings["tooltip"]["lines"]
    require({line["source"] for line in lines} >= {"description", *placeholders}, "tooltip coverage")
    for line in lines:
        control(line["control"], "text")
        if line["source"] in placeholders:
            placeholder = "{" + placeholders[line["source"]] + "}"
            require(placeholder in strings[line["string"]], line["string"])
        if "zero_string" in line:
            require(bool(strings[line["zero_string"]]), line["zero_string"])
    require(all(p in strings["skills.tooltip.drag"] for p in ("{name}", "{description}")), "drag tip")


@cache
def body(character):
    actor = read(character)
    clips = {clip["name"]: clip for clip in read(actor["clips"])["clip"]}
    with (PACKAGE / actor["skeleton"]).open("rb") as f:
        f.seek(12)
        length, kind = struct.unpack("<II", f.read(8))
        require(kind == 0x4e4f534a, actor["skeleton"])
        skeleton = json.loads(f.read(length))
    return clips, len(skeleton["skins"][0]["joints"])


@cache
def sound(asset):
    with wave.open(str((PACKAGE / asset).with_suffix(".wav")), "rb") as wav:
        require(wav.getnchannels() == 1 and wav.getnframes() > 0, asset)


@cache
def effect(asset):
    fx = read(Path(asset).with_suffix(".effect.toml"))
    require(fx["life"] > 0 and bool(fx["part"]), asset)
    for part in fx["part"]:
        for frame in part["frames"]:
            require((PACKAGE / frame).with_suffix(".png").is_file(), frame)


def audit():
    strings = {k: v for path in (PACKAGE / "strings/en").glob("*.toml") for k, v in read(path).items()}
    trees, effects, cues, statuses = map(indexed, ("skill_trees", "effects", "sound", "statuses"))
    payloads = defaultdict(list)
    for payload in rows("skill_effects"):
        payloads[payload["skill"]].append(payload)
    journal(strings, trees)
    bindings = read("profile/entities/bindings.toml")["binding"]
    players = {look["character"]: look["id"] for look in rows("looks") if look.get("body") in range(1, 9)}
    require(len(set(players)) == 8, "expected all eight player looks")
    targets = {look["character"] for look in rows("looks")}
    records = []
    for skill in rows("skills"):
        if not skill.get("tree") or skill.get("caster") == "familiar" or "hidden" in skill.get("flags", []):
            continue
        if skill["id"] in (970, 971, 972):
            continue  # Shared journal commands, exercised by the nursery and guard checks.
        cls = skill["classes"][0]
        sid = skill["id"]
        name = strings[skill["name"]]
        require(name and strings[skill["description"]].strip() and cls in trees[skill["tree"]]["classes"], str(sid))
        icon = (PACKAGE / skill["icon"]).with_suffix(".png")
        with Image.open(icon) as picture:
            require(picture.size == (32, 32), str(icon))
        cast, cooldown = skill.get("cast_time", 0), skill.get("cooldown", 0)
        require(0 <= cast <= 60 and 0 <= cooldown <= 86400 and (not cast or skill.get("cast_action")), name)
        actions = [skill["release_action"]]
        if cast:
            actions.insert(0, skill["cast_action"])
        stances = [STANCES[k] for k in skill["weapon"]] if skill.get("weapon") else ["none", *STANCES.values()]
        clips_used = set()
        for player in players:
            clips, joint_count = body(player)
            for joint in [*skill.get("cast_joints", []), skill.get("release_joint", -1), skill.get("projectile_joint", -1)]:
                require(-1 <= joint < joint_count, f"{name} on {player}: joint {joint}")
            for action in actions:
                for stance in stances:
                    choices = clip_choices(bindings, "player", players[player], action, stance)
                    require(choices, f"{name} on {player}: no binding for {action}/{stance}")
                    for clip in choices:
                        require(clip in clips, f"{name} on {player}: {action}/{stance}")
                        require(clips[clip]["end"] > clips[clip]["start"] and clips[clip]["rate"] > 0, clip)
                        clips_used.add(clip)
        if not skill.get("target_ground"):
            target_joint = skill.get("target_joint", -1)
            for target in (players if skill["affects"] == "self" else targets):
                require(-1 <= target_joint < body(target)[1], f"{name} on {target}: impact joint {target_joint}")
        stages = {k: v for k, v in skill.items() if k.endswith("_effect")}
        require(bool(payloads[sid]) and bool(stages), name)
        for p in payloads[sid]:
            if status := p.get("status"):
                if held := statuses[status].get("effect"):
                    stages[f"held_{status}"] = held
        if "cast_effect" in stages:
            require(bool(skill.get("cast_joints")), f"{name}: cast sockets")
        flight = skill.get("flight_speed", 0)
        if flight or "projectile_effect" in stages:
            require("projectile_effect" in stages and 0 < flight == skill.get("projectile_speed"), f"{name}: flight")
        sounds = set()
        for eid in stages.values():
            row = effects[eid]
            effect(row["effect"])
            if cue := row.get("sound"):
                require(cues[cue]["kind"] == "positional", f"{name}: cue {cue}")
                sound(cues[cue]["asset"])
                sounds.add(cue)
        require(bool(sounds), f"{name}: no cue")
        records.append(dict(role=CLASSES[cls], id=sid, name=name, page=skill.get("page", 0),
                            required=skill["required"], cast_s=cast, cooldown_s=cooldown,
                            travel_8m_s=round(8 / flight, 3) if flight else "",
                            clips=" ".join(sorted(clips_used)), fx=" ".join(f"{k}={v}" for k,v in stages.items()),
                            sounds=" ".join(map(str, sorted(sounds))), icon=skill["icon"]))
    require(Counter(r["role"] for r in records) == {role: 14 if cls <= 4 else 2 for cls, role in CLASSES.items()}, "class coverage")
    require(len({r["icon"] for r in records}) == len(records), "skill icon reused")
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    records = audit()
    if args.csv:
        with args.csv.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=records[0])
            writer.writeheader()
            writer.writerows(records)
    for role in CLASSES.values():
        batch = [r for r in records if r["role"] == role]
        positive = [r["cast_s"] for r in batch if r["cast_s"]]
        print(f"{role}: {len(batch)} skills, {len(batch)-len(positive)} instant, "
              f"{len(positive)} timed.")
