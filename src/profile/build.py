"""Compile the original Bellwater profile authoring data into folder-package sources."""

import json
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "package"
OUTPUT = P
for directory in ("ui", "item/starter"):
    sys.path.insert(0, str(ROOT / "src" / directory))
from arsenal import SETS, folder
from layouts import CREATION_BASE
from zone_pages import add_pages

BODIES = (
    "human_f/starter",
    "lunar_human_m",
    "lunar_elf_f",
    "lunar_elf_m",
    "solar_human_f",
    "solar_human_m",
    "solar_beast_f",
    "solar_beast_m",
)
NATIONS = ("Lunar Accord", "Solar Dominion")
CLASSES = ("Warrior", "Rogue", "Mage", "Priest")
KITS = (("tideguard", "dapple", "stillwater", "votive"), ("gatekeeper", "ember-runner", "ochre", "hearth"))
SLOTS = ("upper", "lower", "head", "hair", "hands", "feet")
STANCE = ("one_handed", "shield", "two_handed", "dagger", "bow", "staff", "mace")
SPECIES = (
    "reed-skipper",
    "waxwing-moth",
    "bramble-vixen",
    "slateback-boar",
    "bellcap-crawler",
    "scree-ram",
    "hollow-warden",
    "pool-drake",
)
ROLES = ("merchant", "guard", "smith", "healer", "quest-giver", "banker")
LOOT = (
    "reed-spur",
    "waxwing-scale",
    "bramble-pelt",
    "slate-tusk",
    "bellcap-shell",
    "scree-horn",
    "warden-shard",
    "pool-pearl",
)


def read(p):
    return tomllib.loads(p.read_text())


def write(path, text):
    path = OUTPUT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n")


def literal(value):
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{k} = {literal(v)}" for k, v in value.items()) + " }"
    if isinstance(value, list):
        return "[" + ", ".join(map(literal, value)) + "]"
    return json.dumps(value, ensure_ascii=False)


def props(d):
    return "\n".join(k + " = " + literal(v) for k, v in d.items() if v is not None)


class Content:
    def __init__(self):
        self.tables = {}
        self.strings = {}
        self.items = {}
        self.events = read(ROOT / "src/sound/events.toml")

    def row(self, table, /, **d):
        self.tables.setdefault(table, []).append(d)

    def text(self, key, value):
        self.strings[key.replace("-", "_")] = value
        return key.replace("-", "_")

    def item(self, number, key, **attrs):
        self.items[key] = number
        icon = attrs.pop("sprite", key)
        self.row(
            "items",
            id=number,
            name=self.text("item." + key + ".name", key.replace("-", " ").title()),
            icon=f"ui/icons/{icon}.ktx2",
            **attrs,
        )

    def write(self):
        for table, rows in self.tables.items():
            write(f"tables/{table}.toml", "\n\n".join("[[row]]\n" + props(r) for r in rows))
        for ns in sorted({s.split(".")[0] for s in self.strings}):
            write(
                f"strings/en/{ns}.toml",
                "\n".join(
                    json.dumps(k) + " = " + json.dumps(v, ensure_ascii=False)
                    for k, v in sorted(self.strings.items())
                    if k.startswith(ns + ".")
                ),
            )


def equipment(c):
    for i, (key, role, part, sound) in enumerate(
        [
            ("right", "right_hand", None, "none"),
            ("left", "left_hand", None, "none"),
            *[(k, "body", k, k if k in ("upper", "lower") else "none") for k in SLOTS],
        ]
    ):
        c.row(
            "equipment_slots",
            id=i,
            key=key,
            role=role,
            part_slot=part,
            armour_sound=sound,
            label=c.text("slot." + key, key.title()),
        )
    idx = 200
    for nation, kits in enumerate(KITS):
        for job, kit in enumerate(kits, 1):
            _, arms = SETS[kit]
            restrict = dict(classes=[job, job + 4], races=list(range(nation * 4 + 1, nation * 4 + 5)))
            for arm in arms:
                idx += 1
                binds = c.events["equipment"][arm.name]
                shield = arm.stance == "shield"
                c.item(
                    idx,
                    arm.name,
                    model=idx,
                    category="shield" if shield else "weapon",
                    kind=1 + STANCE.index(arm.stance),
                    slots=[1 if arm.side == "left" else 0],
                    blocks=[0]
                    if arm.stance == "bow"
                    else [1]
                    if arm.stance in ("staff", "two_handed")
                    else [],
                    attack=0
                    if shield
                    else {"two_handed": 9, "dagger": 4, "bow": 6, "staff": 4, "mace": 6}.get(arm.stance, 7),
                    defence=4 if shield else 0,
                    attack_interval=1.05 if arm.stance == "dagger" else 1.55,
                    reach=11 if arm.stance == "bow" else 2.1,
                    price=12 if arm.stance in ("two_handed", "bow") else None,
                    weight=14 if shield else 9,
                    swing_sound=binds["swing"],
                    struck_sound=binds["impact"],
                    **restrict,
                )
                c.row("item_looks", id=idx, model=idx, body=0, plug=f"{folder(kit, arm)}/{arm.name}.csplug")
                if arm.stance == "dagger":
                    idx += 1
                    off = arm.name + "-left"
                    c.item(
                        idx,
                        off,
                        sprite=arm.name,
                        model=idx,
                        category="weapon",
                        kind=4,
                        slots=[1],
                        attack=3,
                        reach=1.4,
                        swing_sound=binds["swing"],
                        struck_sound=binds["impact"],
                        **restrict,
                    )
                    c.row("item_looks", id=idx, model=idx, body=0, plug=f"{folder(kit, arm)}/{off}.csplug")
            for which, part in enumerate(("upper", "lower")):
                idx += 1
                key = kit + "-" + part
                c.item(
                    idx,
                    key,
                    model=idx,
                    category="armour",
                    slots=[which + 2],
                    defence=(5, 3, 2, 3)[job - 1],
                    struck_sound=c.events["armour"][kit]["movement"],
                    **restrict,
                )
                for bodyid in restrict["races"]:
                    body = BODIES[bodyid - 1]
                    c.row(
                        "item_looks",
                        id=idx * 10 + bodyid,
                        model=idx,
                        body=bodyid,
                        part=f"chr/{body}/{kit}/{part}.part.glb",
                    )
    for i, n in enumerate(("crescent-blade", "moon-censer"), 390):
        c.item(i, n, model=i, category="weapon", slots=[0], kind=1, attack=6, reach=1.8, attack_interval=1.5)
        c.row("item_looks", id=i, model=i, body=0, plug=f"item/melee/{n}.csplug")
    c.item(
        400,
        "field-dressing",
        category="consumable",
        stack_max=16,
        price=7,
    )
    # Presentation rows let the contract viewer draw non-item rewards.
    c.item(402, "experience", category="other")
    c.item(401, "copper", category="currency", stack_max=100000)
    for i, n in enumerate(LOOT, 410):
        c.item(i, n, category="other", stack_max=25, price=4)


def residents_and_creatures(c):
    c.strings.update(read(ROOT / "src/profile/encounter-strings.toml"))
    c.row("looks", id=259, label="weir-bearing", character="npc/weir-bearing/bearing.cschr")
    for i, role in enumerate(ROLES, 201):
        c.row("looks", id=i, label=role, character=f"npc/{role}/resident.cschr")
    c.row("looks", id=207, label="lockkeeper", character="npc/lockkeeper/resident.cschr")
    for npc_id, slug, sound in [(321,"wick-otter",680),(322,"sillback",681),(323,"tidecrest-otter",680)]:
        c.row("looks",id=npc_id,label=slug,character=f"npc/{slug}/creature.cschr",sound_breathe=sound,sound_attack=sound)
    c.row("looks", id=324, label="reedspoon", character="npc/reedspoon/creature.cschr",
          sound_breathe=2410, sound_attack=2411)
    for number, slug, rig in [(218,"cut-reader","resident"),(219,"kiln-hand","resident"),
                              (341,"chalk-burrower","creature"),(342,"ledge-hart","creature"),
                              (221,"reedwright","resident"),(222,"lamp-nurse","resident"),
                              (351,"lamp-gnat","creature"),(352,"fenback","creature"),(231,"ore-measurer","resident"),(232,"pump-fitter","resident"),(361,"sluice-crab","creature"),(362,"scale-back","creature"),(241,"wire-reader","resident"),(242,"outlet-smith","resident"),(371,"silt-heron","creature"),(372,"outlet-drake","creature")]:
        calls = {}
        if number in (341,342,351,352,361,362,371,372):
            first={341:1604,342:1608,351:1704,352:1708,361:1804,362:1808,371:1904,372:1908}[number]
            calls=dict(sound_breathe=first,sound_attack=first+1,sound_struck=first+2,
                       sound_death_a=first+3,sound_death_b=first+3)
        c.row("looks", id=number, label=slug, character=f"npc/{slug}/{rig}.cschr", **calls)
    c.row("looks", id=394, label="brine-lantern", character="npc/brine-lantern/creature.cschr",
          sound_breathe=2405, sound_attack=2406, sound_struck=2407, sound_death_a=2408, sound_death_b=2409)
    c.row("looks", id=393, label="fanfoot-skater", character="npc/fanfoot-skater/creature.cschr",
          sound_breathe=2400, sound_attack=2401, sound_struck=2402, sound_death_a=2403, sound_death_b=2404)
    c.row("looks", id=391, label="copperthroat-kite", character="npc/copperthroat-kite/creature.cschr",
          sound_breathe=1904, sound_attack=1905, sound_struck=1906, sound_death_a=1907, sound_death_b=1907)
    c.row("looks", id=390, label="chimeback", character="npc/chimeback/creature.cschr",
          sound_breathe=471, sound_attack=472, sound_struck=473, sound_death_a=474, sound_death_b=474)
    for resident in read(ROOT/"src/homelands/people.toml")["resident"]:
        slug = resident["slug"]
        c.row("looks", id=resident["id"], label=slug, character=f"npc/{slug}/resident.cschr")
        c.text(f"npc.{slug}.name", resident["name"])
    c.text("service.herald.standings", "Read the national standings")
    c.text("service.herald.register", "Open the siege register")
    c.text("npc.lockkeeper.name", "Mara Senn, Lockkeeper")
    for i, slug in enumerate(SPECIES, 301):
        sounds = {k: v for k, v in c.events["creatures"][slug].items() if k != "special"}
        c.row("looks", id=i, label=slug, character=f"npc/{slug}/creature.cschr", **sounds)


def people(c):
    for i, name in enumerate(NATIONS, 1):
        history = (
            "When the kingdom split, the lake towns joined the Lunar Accord. From Stillmere Quay, "
            "their watch keeps the road to the Crescent fortresses open.",
            "When the kingdom split, the highland courts raised the sun disc. Their caravans carry "
            "bronze and grain through Embercut to the contested valley.",
        )[i - 1]
        calling = (
            "Keep the watch along the lakes and the pale-stone roads.",
            "Carry the highland banners through the dry passes.",
        )[i - 1]
        c.row(
            "nations",
            id=i,
            name=c.text(f"nation.n{i}.name", name),
            history=c.text(f"nation.n{i}.history", history),
            select_scene=f"profile/front/scenes/{('stillmere', 'embercut')[i-1]}.toml",
            king_label=c.text(f"nation.n{i}.ruler", f"{name} ruler"),
            create_text=c.text(f"nation.n{i}.calling", calling),
        )
    class_help = {
        "Warrior": "Fight up close with a blade and shield. Gate Step braces you against a blow, "
                   "and Rim Strike hits an enemy in reach. Strength raises your attack.",
        "Rogue": "Start with paired knives or buy a bow for ranged shots. Slipthorn strikes up close "
                 "and Reedshot needs a bow. Agility raises your attack.",
        "Mage": "Carry a staff to cast Glasswake at a distant target or Cinder Ring at a patch of ground. "
                "Intellect raises your attack.",
        "Priest": "Carry a mace and shield. Hearth Mend restores health and Quiet Ward protects an ally. "
                  "Spirit raises your attack and maximum mana.",
    }
    for i, name in enumerate(CLASSES, 1):
        c.row("classes", id=i, name=c.text(f"class.c{i}.name", name),
              help=c.text(f"class.c{i}.help", class_help[name]), create_slot=i, favoured=[i])
    for base, name in enumerate(("Breakwater Warden", "Reed Courier", "Kiln Seer", "Tide Cantor"), 1):
        c.row("classes", id=base + 4, line=base, favoured=[base],
              name=c.text(f"class.c{base+4}.name", name))
    stat_help = {
        "strength": "Strength raises maximum health. Warriors also gain attack from it.",
        "agility": "Agility raises a Rogue’s attack.",
        "intellect": "Intellect raises a Mage’s attack.",
        "spirit": "Spirit raises maximum mana. Priests also gain attack from it.",
    }
    for i, key in enumerate(CREATION_BASE, 1):
        c.row("creation_stats", id=i, order=i, ui_key=key, name=c.text("stat." + key, key.title()),
              help=c.text(f"stat.{key}.help", stat_help[key]))
        c.row("stats", id=i, key=key)
    c.row("stats", id=101, key="free_stat_points")
    c.row("stats", id=102, key="free_skill_points")
    c.row("stats", id=103, key="national_points")
    c.row("stats", id=104, key="national_points_month")
    c.row("stats", id=105, key="move_speed")
    c.row("stats", id=106, key="attack_speed")
    ancestry = {
        (1, "Human"): "The Accord’s lake towns send boat crews and road wardens to Bellwater. "
                      "Choose any of the four classes.",
        (1, "Elf"): "Accord elves keep the paths between the old forests and the lake crossings. "
                    "Choose any of the four classes.",
        (2, "Human"): "Dominion humans carry news and supplies between the canyon courts. "
                      "Choose any of the four classes.",
        (2, "Beastfolk"): "Horned beastfolk make their homes along the sunlit ridges above Embercut. "
                          "Choose any of the four classes.",
    }
    for race, body in enumerate(BODIES, 1):
        nation = (race - 1) // 4 + 1
        race_name = ("Human", "Human", "Elf", "Elf", "Human", "Human", "Beastfolk", "Beastfolk")[race - 1]
        gender = "woman" if race % 2 else "man"
        char = f"chr/{body}/player.cschr"
        c.row(
            "races",
            id=race,
            nation=nation,
            name=c.text(f"race.r{race}.name", f"{race_name} {gender}"),
            help=c.text(f"race.n{nation}.{race_name.lower()}.help", ancestry[nation, race_name]),
            default_class=1,
            looks=100 + race,
            select_character=char,
        )
        c.row(
            "looks",
            id=100 + race,
            body=race,
            label=body,
            character=char,
            joint_right=17,
            joint_left=14,
            **c.events["player"],
        )
        for job, kit in enumerate(KITS[nation - 1], 1):
            _, arms = SETS[kit]
            right = arms[0].name
            left = right + "-left" if job == 2 else arms[1].name if job in (1, 4) else None
            c.row(
                "creation",
                id=race * 10 + job,
                race=race,
                **{"class": job},
                base=list(CREATION_BASE.values()),
                points=6,
                looks=100 + race,
                right_hand=c.items[right],
                left_hand=c.items[left] if left else 0,
                parts=[c.items[kit + "-upper"], c.items[kit + "-lower"], 0, 0, 0, 0],
            )


def select_scenes():
    # Three open marks per court, sampled on the town terrain. A short camera cut
    # resolves each destination slot even if the player arrives directly at it.
    for town, z, marks in (
        ("stillmere", 92, [(89, 6.08457), (94, 7.14318), (99, 7.90222)]),
        ("embercut", 52, [(34, 5.04182), (37.5, 5.07332), (41, 5.10506)]),
    ):
        tracks = [f"profile/front/camera/{town}-{i}.toml" for i in range(len(marks))]
        scene = [props(dict(zone=f"zones/{town}.cszone", time_of_day=14.0,
                            camera=dict(fov=0.88, near=0.1, far=250.0), opening=tracks[0],
                            clips=dict(waiting="idle", in_view="stance_idle", chosen="emote"),
                            plug_joints=dict(right=17, left=14, shield=14),
                            slot_order=[0,1,2], create_order=[0,1,2], first_slot=0))]
        for i,(x,y) in enumerate(marks):
            write(tracks[i], props(dict(format=1,keys_per_second=30,
                                        eye=[[x,y+1.30,z+3.55]],look_at=[[x,y+0.91,z]])))
            scene.append("[[slots]]\n" + props(dict(index=i,position=[x,y,z],
                                                   heading=0.0,create_heading=0.0,spot_from=[0,2,2])))
        for i in range(len(marks)):
            for j in range(len(marks)):
                if i != j:
                    scene.append("[[moves]]\n" + props({"from":i,"to":j,"path":tracks[j]}))
        write(f"profile/front/scenes/{town}.toml", "\n\n".join(scene))


def presentation(c):
    for fn in ("windows", "fonts"):
        src = ROOT / "src/ui" / ("font-roles.toml" if fn == "fonts" else "windows.toml")
        write("profile/ui/" + fn + ".toml", src.read_text())
    for rule in sorted((ROOT / "src/profile/rules").glob("*.luau")):
        write("profile/rules/" + rule.name, rule.read_text())
    for i, k in enumerate(
        (
            "market-green",
            "lake-margin",
            "beech-canopy",
            "hollow-stone",
            "lanterns-on-the-green",
            "under-the-watchfires",
        ),
        1,
    ):
        path = "sound/ambience/reach/" if i < 5 else "music/reach/"
        c.row(
            "sound", id=i, asset=path + k + ".opus", kind="positional" if i < 5 else "music", max_instances=0
        )
    for number, call in ((680, "wick-chirp"), (681, "sillback-call")):
        c.row("sound", id=number, asset=f"sound/market/{call}.opus", kind="positional", max_instances=3)
    for path in sorted((ROOT / "src/sound/bindings").glob("*.toml")):
        for r in read(path)["cue"]:
            c.row(
                "sound",
                id=r["id"],
                asset=r["asset"],
                kind="positional" if r["kind"] == "stream" else r["kind"],
                max_instances=4 if r["kind"] == "ui" else 0,
            )
    for r in read(ROOT / "src/fx/effects.toml")["row"]:
        c.row("effects", **r)
    marker_bindings = []
    for number, name in enumerate(("available", "active", "ready"), 1301):
        c.row("effects", id=number, label="quest-"+name, effect="fx/sedge/"+name+".cseffect")
        marker_bindings.append(f'[events.quest_{name}]\nids = [{number}]\nchoice = "first"')
    events = c.events["event"]
    write(
        "profile/audio.toml",
        props(c.events["audio"])
        + "\n[events]\n"
        + props({"names": [e["name"] for e in events], "sounds": [e["variants"][0] for e in events]}),
    )
    write(
        "profile/looks.toml",
        props(
            dict(
                part_slots=list(SLOTS),
                plug_slots=["right", "left", "back"],
                face_slot="head",
                hair_slot="hair",
            )
        ),
    )
    write("profile/strings.toml", 'default_language = "en"')
    # GST-052 adds half the 360 px introduction width before applying this offset.
    # The 396 px world list and dispatches share a 16 px gutter.
    select_scenes()
    write("profile/front.toml", "[world_list]\nmax_groups = 1\noffset_x = -8\n\n[introduction]\noffset = [232, 30]")
    bindings = []
    for clip in read(P / "chr/lunar_human_m/base.csclips")["clip"]:
        name = clip["name"]
        stance = next((s for s in STANCE if name.endswith("_" + s)), None)
        action = name.removesuffix("_" + stance) if stance else name
        bindings.append(f"player {action} {stance or '-'} 0 name:{name}")
    # A resident's idle and conversation takes are chosen by its look.
    # Keep them out of the common action list. A creature may still use
    # the same clip name for an independent action, such as listen.
    rules = read(ROOT / "src/profile/entities/bindings.toml")["binding"]
    def catalogue_clips(name):
        path = Path("npc") / name / "base.csclips"
        root = P if (P / path).exists() else ROOT / "archive/package"
        return read(root / path)["clip"]

    names = {r["name"] for d in SPECIES for r in catalogue_clips(d)}
    for look, role in enumerate(ROLES, 201):
        takes = {
            clip
            for rule in rules
            if "npc" in rule["kind"] and look in rule.get("looks", [])
            for clip in rule["clips"]
            if clip != rule["action"]
        }
        names.update(r["name"] for r in catalogue_clips(role) if r["name"] not in takes)
    for n in sorted(names):
        bindings.append(f"npc {'attack' if n == 'attack2' else n} - {int(n == 'attack2')} name:{n}")
    write(
        "profile/anim.toml",
        props(dict(bindings=bindings, fallback_action="idle")),
    )
    write("profile/effects.toml", props({"arc_angle": 0.120059, "arc_gravity": 9.8})+"\n\n"+"\n\n".join(marker_bindings))


def adopt_economy(c, tables, catalogue):
    # Creation equipment and the early sound and effect rows predate the road catalogues.
    for name in ("items", "equipment_slots", "item_looks", "effects", "sound"):
        merged = {row["id"]: row for row in c.tables[name]}
        for row in read(tables / f"{name}.toml")["row"]:
            merged.setdefault(row["id"], {}).update(row)
        c.tables[name] = list(merged.values())

    for name in ("inventory_areas", "item_services", "npc_menus", "form_choices", "service_recipes", "companion_kinds",
                 "mall_offers", "preview_items", "fortunes", "fortune_cards", "fortune_weights",
                 "shops", "shop_items", "drop_tables", "drop_entries", "production",
                 "skills", "skill_effects", "class_changes", "statuses", "skill_trees", "skill_pages", "forms"):
        c.tables[name] = read(tables / f"{name}.toml")["row"]

    # Native C6 declarations share their authoring rows with the zone rehearsals.
    for name in (
        "quests", "quest_steps", "quest_scripts", "schedules", "quest_headings", "quest_locations", "quest_maps",
        "object_motions", "helper_messages", "clan_duties", "clan_tiers", "clan_cloaks",
        "clan_cloak_prices", "rankings", "help_pages", "world_map_pages", "world_map_finds",
        "tips", "story_scenes", "timer_kinds", "board_sections", "war_waves", "war_objectives", "nation_homes",
    ):
        c.tables[name] = read(tables / f"{name}.toml")["row"]

    # Authoring names may contain a slug. Resolve only string references and
    # preserve asset paths, predicate literals and displayed punctuation.
    def resolve(value):
        if isinstance(value, dict):
            return {k: resolve(v) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve(v) for v in value]
        if isinstance(value, str) and value in catalogue:
            return c.text(value, catalogue[value])
        return value

    write("profile/social.toml", (ROOT / "src/profile/m11/social.toml").read_text())
    for path in sorted((ROOT / "src/profile/m11/strings/en").glob("*.toml")):
        c.strings.update(read(path))
    for name in ("clan_donation", "clan_tier"):
        write(f"profile/rules/{name}.luau", (ROOT / f"src/profile/m11/rules/{name}.luau").read_text())

    # The compiled objective and wave rows join the war records during release composition.
    war = read(ROOT / "src/profile/m12/war.toml")
    sections = [props({"commander_duty": war["commander_duty"]})] + ["[[" + group + "]]\n" + props(resolve(row))
                for group in ("war", "castle") for row in war[group]]
    for group in ("ruler", "board", "clan_battle", "duel", "arena", "report", "cloaks"):
        sections.append(f"[{group}]\n" + props(war[group]))
    write("profile/war.toml", "\n\n".join(sections))

    wkc = read(ROOT / "src/profile/m12/wkc.toml")["wkc"]
    write("profile/wkc.toml", "[wkc]\n" + props(resolve(wkc)))
    helper = ROOT / "src/profile"
    atlas = read(helper / "m12/helper.toml")["hlp"]["world_map"]
    add_pages(c.tables, atlas)
    write("profile/ui/helper.toml", "[hlp.world_map]\n" + props(atlas) + "\n\n"
          + (helper / "a8/helper.toml").read_text())

    for strings in ("m8/strings/en/item.toml", "m9/strings/en/skill.toml"):
        for key, value in read(ROOT / "src/profile" / strings).items():
            c.text(key, value)
    for name, rows in c.tables.items():
        c.tables[name] = resolve(rows)
    write("profile/rules/wear_amount.luau", (ROOT / "src/profile/m8/rules/wear_amount.luau").read_text())
    settings = (ROOT / "src/profile/m9/skills.toml").read_text()
    write("profile/skills.toml", settings.removeprefix("[skills]\n"))
    for source, destination in (
        ("m10/world/helper.toml", "world/helper.toml"),
        ("m10/quests_party.toml", "quests_party.toml"),
        ("m10/world/quests_party.toml", "world/quests_party.toml"),
        ("m12/rules/war_rewards.luau", "rules/war_rewards.luau"),
        ("m13/boards.toml", "boards.toml"),
        ("a8/boards.toml", "ui/boards.toml"),
        ("a8/ui.toml", "ui.toml"),
        ("m13/ui/companions.toml", "ui/companions.toml"),
        ("m13/companions.toml", "companions.toml"),
        ("m13/world/companions.toml", "world/companions.toml"),
        ("m13/rules/item_gained.luau", "rules/item_gained.luau"),
        ("m13/rules/stall_style.luau", "rules/stall_style.luau"),
        ("m13/stalls.toml", "stalls.toml"),
        ("m13/world/stalls.toml", "world/stalls.toml"),
        ("m13/ui/stalls.toml", "ui/stalls.toml"),
        ("m13/item_extras.toml", "item_extras.toml"),
        ("m13/world/item_extras.toml", "world/item_extras.toml"),
        ("m13/ui/item_extras.toml", "ui/item_extras.toml"),
        ("m8/items.toml", "items.toml"),
        ("m13/ui/items.toml", "ui/items.toml"),
        ("entities/bindings.toml", "entities/bindings.toml"),
        ("entities/entities.toml", "entities/entities.toml"),
        ("m9/controls/controls.toml", "controls/controls.toml"),
        ("m9/controls/bindings.toml", "controls/bindings.toml"),
    ):
        write("profile/" + destination, (ROOT / "src/profile" / source).read_text())


def catalogue_build():
    c = Content()
    equipment(c)
    # Publish the registered presentation rows from the same records the settlement
    # rehearsal consumes. The M12 grant and realm storage remain server content.
    tables = ROOT / "src/tables"
    pennons = {1801, 1802}
    slot, = (r for r in read(tables/"equipment_slots.toml")["row"] if r["id"] == 9)
    c.row("equipment_slots", **slot)
    c.strings[slot["label"]] = "Back pennant"
    names = read(ROOT/"src/profile/m12/strings/en/weir.toml")
    for item in read(tables/"items.toml")["row"]:
        if item["id"] in pennons:
            c.row("items", **item)
            c.strings[item["name"]] = names[item["name"]]
    for look in read(tables/"item_looks.toml")["row"]:
        if look["model"] in pennons:
            c.row("item_looks", **look)
    people(c)
    presentation(c)
    residents_and_creatures(c)
    c.row(
        "zones",
        id=1,
        name=c.text("zone.bellwater_reach.name", "Bellwater Reach"),
        label=c.text("zone.bellwater_reach.label", "Bellwater Green"),
        minimap="ui/reach/bellwater-map.ktx2",
        zone="zones/reach.cszone",
        environment="environment/bellwater.csenv",
    )
    c.row("zones", id=2, name=c.text("zone.sedge.name", "Sedge Ferry"),
          label=c.text("zone.sedge.label", "The Rope Landing"),
          zone="zones/sedge.cszone", environment="environment/sedge.csenv")
    for i, slug, title, label in [(3,"weir","Siltglass Weir","The Gauge Crossing"),(4,"spillway","Lower Spillway","The Drawdown")]:
        c.row("zones", id=i, name=c.text(f"zone.{slug}.name",title), label=c.text(f"zone.{slug}.label",label),
              zone=f"zones/{slug}.cszone", environment="environment/weir.csenv" if slug=="weir" else "environment/reach.csenv",
              **({"minimap":"ui/front/upper-weir.ktx2", "music_battle":[1304]} if slug=="weir" else {}))
    c.row("zones", id=5, name=c.text("zone.chalkbank.name","Chalkbank Reach"),
          label=c.text("zone.chalkbank.label","The White Cut"), zone="zones/chalkbank.cszone",
          environment="environment/reach.csenv")
    c.row("zones", id=6, name=c.text("zone.fen.name","Lantern Fen"), label=c.text("zone.fen.label","The Three Lamps"),
          zone="zones/fen.cszone", environment="environment/fen.csenv")
    c.row("zones", id=7, name=c.text("zone.copper.name","Copper Sluices"), label=c.text("zone.copper.label","The Splitter Works"),
          zone="zones/copper.cszone", environment="environment/copper.csenv")
    c.row("zones", id=8, name=c.text("zone.terrace.name","Siltglass Outer Terrace"), label=c.text("zone.terrace.label","The Common Mark"), zone="zones/terrace.cszone", environment="environment/terrace.csenv")
    for zone_id, town, name, label in (
        (9, "stillmere", "Stillmere Quay", "The Moon Arch"),
        (10, "embercut", "Embercut Court", "The Cistern Stair"),
    ):
        c.row("zones", id=zone_id, name=c.text(f"zone.{town}.name", name),
              label=c.text(f"zone.{town}.label", label), zone=f"zones/{town}.cszone",
              environment=f"environment/{town}.csenv")
    # M6 uses the same permanent spawns and progression rehearsed in the staged sources.
    staged_zones = {row["id"]: row for row in read(tables / "zones.toml")["row"]}
    for zone_id in (11, 12):
        venue = staged_zones[zone_id]
        c.row("zones", **venue)
    for zone in c.tables["zones"]:
        zone["server"] = staged_zones[zone["id"]]["server"]
    c.strings.update({
        "hud.vitals.value": "{cur} / {max}", "hud.coords.text": "{x}, {z}",
        "hud.vitals.hp_lost": "Lost {amount} HP.", "hud.vitals.hp_lost_from": "{name} dealt {amount} damage.",
        "hud.vitals.hp_gained": "Recovered {amount} HP.", "hud.vitals.mp_used": "Used {amount} MP.",
        "hud.vitals.mp_gained": "Recovered {amount} MP.", "hud.target.damaged": "{name} lost {amount} HP.",
        "hud.target.healed": "{name} recovered {amount} HP.", "hud.exp.gained": "Gained {amount} XP.",
        "hud.exp.lost": "Lost {amount} XP.", "hud.combat.missed": "Missed {name}.",
        "hud.plate.gm_level": " · {level}", "hud.plate.gm_npc": "{id} · {type}",
        "hud.chat.line": "{name} · {text}",
        "hud.death.respawn_prompt": "Return to your bind point?",
        "hud.death.res_refused": "You can return to your bind point.",
        "hud.death.killed_by": "{name} defeated you.",
        "quests.accept": "Accept contract",
        "quests.complete": "Hand in contract",
        "quests.decline": "Decline",
        "quests.npc_default": "Which contract brings you here?",
        "quests.other_business": "Other business",
        "hud.exp.value": "{percent}% XP",
        "front.nation.confirm": "Join this nation?",
        "front.create.race_unset": "Choose an ancestry before creating your traveller.",
        "front.select.delete_prompt": "Permanently delete {name}? Type the traveller’s name below to confirm.",
        "front.select.delete_failed.name_mismatch": "The name did not match. Your traveller is still here.",
        "front.select.delete_failed.not_found": "This traveller could not be found.",
        "front.select.delete_failed.level_too_high": "This traveller is above the deletion level limit.",
        "front.select.delete_failed.not_allowed": "This traveller cannot be deleted.",
        "front.select.delete_disabled": "This realm does not allow travellers to be deleted.",
        "front.select.level": "Level {level}",
        "front.login.connecting": "Signing in…",
        "front.startup.outdated": "Open the launcher to update the client and its content.",
        "front.startup.use_launcher": "Open the launcher and choose Play.",
        "front.loading.version": "Version {version}",
        "front.loading.start": "Preparing the journey…",
        "front.loading.zone": "Opening the zone…",
        "front.loading.effects": "Preparing effects…",
        "front.loading.terrain_alloc": "Preparing the ground…",
        "front.loading.terrain_patches": "Building the landscape…",
        "front.loading.grass": "Planting the grass…",
        "front.loading.terrain_tiles": "Laying ground materials…",
        "front.loading.terrain_lightmap": "Lighting the terrain…",
        "front.loading.water": "Filling the waterways…",
        "front.loading.colour_map": "Painting the distant ground…",
        "front.loading.objects": "Placing buildings and props…",
        "front.loading.object_effects": "Lighting the scene…",
        "front.loading.characters": "Preparing characters…",
        "front.loading.world_data": "Opening the route…",
        "front.introduction.default": "No dispatch has been posted.",
        "front.world.connecting": "Connecting to the world…",
    })
    catalogue = dict(c.strings)
    for path in sorted((ROOT / "src/profile").glob("*/strings/en/*.toml")):
        catalogue.update(read(path))
    for path in sorted((ROOT / "src/events").glob("*.csevt")):
        for event in read(path)["event"]:
            for action in event.get("do", []):
                for field in ("text", "title"):
                    if field in action:
                        key = action[field]
                        c.strings[key] = catalogue[key]
        write(Path("events") / path.name, path.read_text())
    species = {row["id"]: row for row in c.tables["looks"]}
    for animal in read(ROOT / "src/homelands/wildlife.toml")["animal"]:
        variant = dict(species[animal["base"]])
        slug = animal["slug"]
        variant.update(id=animal["id"], label=slug, character=f"npc/{slug}/creature.cschr")
        c.row("looks", **variant)
    for row in read(tables / "npc_templates.toml")["row"]:
        c.strings[row["name"]] = catalogue[row["name"]]
    for row in read(tables / "npc_combat.toml")["row"]:
        if "quest_text" in row:
            key = row["quest_text"]
            c.strings[key] = catalogue[key]
    # HLP-015 is registered independently of the service-page reader.
    c.tables["hostility"] = read(tables / "hostility.toml")["row"]
    for zone in c.tables["zones"]:
        for key in ("minimap", "talk_other_nations", "hostility", "home_nation", "tax_nation", "tax_castle", "tax_town"):
            if key in staged_zones[zone["id"]]:
                zone[key] = staged_zones[zone["id"]][key]
    c.tables["help_topics"] = read(tables / "help_topics.toml")["row"]
    for strings in sorted((ROOT / "src/profile/a8/strings/en").glob("*.toml")):
        c.strings.update(read(strings))
    for strings in sorted((ROOT / "src/profile/m13/strings/en").glob("*.toml")):
        c.strings.update(read(strings))
    adopt_economy(c, tables, catalogue)
    write("profile/ui/quests_party.toml", (ROOT / "src/profile/m10/ui/quests_party.toml").read_text())
    hud = read(ROOT / "src/profile/a8/hud.toml")
    sections = ["[notice]\n" + props(hud["notice"])]
    sections.append("[banner]\n" + props(hud["banner"]))
    for group in ("categories", "list"):
        sections.extend(f"[[cmd.{group}]]\n" + props(row) for row in hud["cmd"][group])
    sections.extend(f"[windows.{name}.ids]\n" + props(window["ids"]) for name, window in hud["windows"].items())
    sections.extend("[[taskbar.buttons]]\n" + props(row) for row in hud["taskbar"]["buttons"])
    sections.append("[minimap]\nattached = false\nzoom = 2.5")
    sections.append("[chat]\n" + props({key: value for key, value in hud["chat"].items() if key != "channels"}))
    sections.append("[info]\n" + props(hud["info"]))
    sections.extend("[[chat.channels]]\n" + props(row) for row in hud["chat"]["channels"])
    write("profile/hud.toml", "\n\n".join(sections))
    write("profile/ui/settings.toml", (ROOT / "src/profile/a8/settings.toml").read_text())
    write("profile/ui/screens.toml", (ROOT / "src/profile/a8/screens.toml").read_text())
    for table in ("npc_templates", "npc_combat", "levels", "respawn_points"):
        write(f"tables/{table}.toml", (tables / f"{table}.toml").read_text())
    write("profile/characters.toml", "[[start]]\nnation = 1\nzone = 9\n\n[[start]]\nnation = 2\nzone = 10")
    world = read(ROOT / "src/profile/a5/world.toml")
    write("profile/level.toml", props(world["level"]))
    write("profile/respawn.toml", props(world["respawn"]))
    c.write()
    write(
        "profile/profile.toml",
        'name="crescent"\nversion="0.1.0"\nprofile_api="1.20"\n[parts]\n'
        + props(
            dict(
                values=["anim", "audio", "boards", "boards_ui", "characters", "companions", "companions_ui", "companions_world", "effects", "entities", "front", "helper_ui", "helper_world", "hud", "item_extras", "item_extras_ui", "item_extras_world", "items", "level", "looks", "quests_party", "quests_party_ui", "respawn", "skills", "social", "stalls", "stalls_ui", "stalls_world", "strings", "ui", "war", "wkc"],
                rules=["class_change_offer", "class_change_allowed", "clan_donation", "clan_tier", "derive_stats", "hit_chance", "damage", "item_gained", "level_rewards", "kill_points", "stall_style", "war_reward", "sell_price", "wear_amount"],
            )
        ),
    )


def build():
    global OUTPUT
    if sys.argv[1:] == ["--archive"]:
        OUTPUT = ROOT / "archive/package"
        catalogue_build()
        return
    sys.path.insert(0,str(ROOT/"src/twinlight"))
    from campaign import publish
    with tempfile.TemporaryDirectory() as directory:
        OUTPUT = Path(directory)
        try:
            catalogue_build()
        finally:
            OUTPUT = P
        publish(Path(directory),write,props)


if __name__ == "__main__":
    build()
