"""Check file references and optionally export or compare a tab-separated inventory."""
import argparse
import csv
import io
import json
import re
import struct
import tomllib
from collections import defaultdict, deque
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "package"
SOURCES = ROOT / "src"
SUFFIXES = {".ktx2": ".png", ".opus": ".wav", ".cszone": ".zone.toml",
            ".csterrain": ".terrain.toml", ".cseffect": ".effect.toml", ".csenv": ".csenv"}
DOCS = {".cslayout", ".csplug", ".cschr", ".csclips", ".csenv", ".cszsrv", ".toml", ".csevt"}
ASSET = re.compile(r"^(?:chr|npc|obj|item|ui|fonts|fx|sound|music|environment|terrain|zones|events|audio)/[\w./-]+\.[a-z0-9]+$")
TABLES = {
    "2E / 48": "npc_templates npc_combat npc_menus zones levels respawn_points quests quest_steps quest_scripts quest_headings quest_locations quest_maps object_motions helper_messages schedules",
    "2G / 4A": "nation_homes timer_kinds",
    "2F / 49": "clan_duties clan_tiers rankings clan_cloaks clan_cloak_prices",
    "2H / 4B": "help_topics help_pages world_map_pages world_map_finds",
    "2I / 4C": "companion_kinds inventory_areas equipment_slots service_recipes",
    "2J / 4D": "shops shop_items npc_menus mall_offers",
    "2K / 4E": "forms form_choices fortunes fortune_weights fortune_cards preview_items item_services",
    "2L / 4F": "tips story_scenes war_waves war_objectives board_sections hostility",
}
GROUPS = {
    "2E / 48": ("package/events/*","src/profile/m10/**/*.toml","package/profile/world/helper.toml",
                "package/profile/quests_party.toml","package/profile/world/quests_party.toml","package/fx/sedge/*","package/npc/**/*"),
    "2F / 49": ("src/profile/m11/**/*.toml","src/profile/audit/social.toml","src/profile/m11/rules/*","package/ui/charter/*","package/item/cloaks/*",
                "package/sound/charter/*","package/obj/blocking/charter/*"),
    "2G / 4A": ("package/profile/wkc.toml",),
    "2H / 4B": ("src/profile/m12/helper.toml","src/profile/a8/*toml","src/profile/a8/realm/*","package/profile/hud.toml",
                "package/profile/ui/quests_party.toml","package/profile/ui/helper.toml","package/profile/ui/screens.toml","package/ui/front/*.png"),
    "2I / 4C": ("package/profile/companions.toml","package/profile/world/companions.toml","package/profile/ui/companions.toml","package/npc/wick-otter/*",
                "package/npc/tidecrest-otter/*","package/npc/sillback/*","package/ui/icons/market/*","package/sound/market/*"),
    "2J / 4D": ("package/profile/stalls.toml","package/profile/world/stalls.toml","package/profile/ui/stalls.toml","package/profile/rules/stall_style.luau","package/obj/blocking/market/*",
                "package/sound/ambience/market/*"),
    "2K / 4E": ("package/profile/item_extras.toml","package/profile/world/item_extras.toml","package/profile/ui/item_extras.toml","package/profile/rules/item_gained.luau","package/ui/market/*"),
    "2L / 4F": ("package/profile/boards.toml","package/profile/ui/boards.toml","src/profile/m12/*toml","package/profile/war.toml",
                "src/profile/m12/rules/*","package/environment/standards/*"),
    "Shared": ("package/profile/ui/*toml","src/profile/audit/ui.toml","package/profile/rules/*","package/strings/en/*toml",
               "package/tables/looks.toml","package/tables/item_looks.toml","package/tables/items.toml",
               "package/tables/sound.toml","package/tables/effects.toml","package/tables/skills.toml","package/tables/skill_effects.toml",
               "package/tables/statuses.toml","package/fonts/**/*"),
}


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)
    elif isinstance(value, dict):
        for child in value.values():
            yield from strings(child)


@lru_cache(None)
def references(path):
    if path.suffix == ".glb":
        with path.open("rb") as stream:
            stream.seek(12)
            length, tag = struct.unpack("<II", stream.read(8))
            assert tag == 0x4e4f534a, path
            model = json.loads(stream.read(length))
        result = []
        for image in model.get("images", []):
            uri = image.get("uri", "")
            if uri and not uri.startswith("data:"):
                result.append(path.parent / uri)
        data = model.get("extensions", {})
    elif path.suffix in DOCS:
        data = tomllib.loads(path.read_text())
        result = []
    else:
        return ()
    for ref in strings(data):
        if ASSET.fullmatch(ref):
            asset = Path(ref)
            name = asset.with_suffix(SUFFIXES.get(asset.suffix, asset.suffix))
            result.append((PACKAGE/name) if (PACKAGE/name).is_file() else SOURCES/name)
    return tuple(sorted(set(result)))


def inventory():
    owners = defaultdict(set)
    for group, patterns in GROUPS.items():
        queue = deque(p for pat in patterns for p in ROOT.glob(pat) if p.is_file())
        for name in TABLES.get(group, "").split():
            file = Path("tables") / (name+".toml")
            queue.append((PACKAGE/file) if (PACKAGE/file).exists() else SOURCES/file)
        while queue:
            path = queue.popleft()
            if path.name == "provenance.toml" or group in owners.get(path, ()):
                continue
            owners[path].add(group)
            if path.is_file():
                queue.extend(references(path))
    return owners


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", type=Path, metavar="FILE", help="write the resolved inventory")
    mode.add_argument("--compare", type=Path, metavar="FILE", help="check against a saved inventory")
    args = parser.parse_args()
    result = io.StringIO()
    writer = csv.writer(result, delimiter="\t", lineterminator="\n")
    writer.writerow(("Location", "Authoring path", "Spec families"))
    owners = inventory()
    missing = []
    for path, groups in sorted(owners.items()):
        status = "Package" if path.is_relative_to(PACKAGE) else "Staged"
        if not path.is_file():
            missing.append(path.relative_to(ROOT))
            status = "Missing"
        writer.writerow((status, path.relative_to(ROOT), ", ".join(sorted(groups))))
    if missing:
        raise SystemExit("Unresolved file references: "+", ".join(map(str,missing)))
    if args.write:
        args.write.write_text(result.getvalue())
    if args.compare and args.compare.read_text() != result.getvalue():
        raise SystemExit(f"File inventory differs from {args.compare}.")
    print(f"File inventory: {len(owners)} distinct authoring paths resolved.")


if __name__ == "__main__":
    main()
