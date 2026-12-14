"""Keep the atlas controls, opening rules and finder on one set of page IDs."""
from pathlib import Path
import tomllib

TABLES = Path(__file__).resolve().parents[1] / "tables"


def rows(name):
    return tomllib.loads((TABLES / f"{name}.toml").read_text())["row"]


# The original overview and Upper Weir retain pages 1 and 2 for saved notes.
# Captions are short enough for the two-column index at 1024 x 768.
CHARTS = (
    (3, 1, "Bellwater Reach", 1024),
    (4, 2, "Sedge Ferry", 1024),
    (2, 3, "Upper Weir", 512),
    (5, 4, "Lower Spillway", 128),
    (6, 5, "Chalkbank", 1024),
    (7, 6, "Lantern Fen", 1024),
    (8, 7, "Copper Sluices", 1024),
    (9, 8, "Siltglass Terrace", 1152),
    (10, 9, "Stillmere Quay", 1152),
    (11, 10, "Embercut Court", 1152),
    (12, 11, "Measured Ground", None),
    (13, 12, "Sounding Court", None),
)


def add_pages(tables, config):
    pages = tables["world_map_pages"]
    zones = {row["id"]: row for row in tables["zones"]}
    lookup = {}
    for page, zone, _, side in CHARTS:
        lookup[zone] = page
        if page == 2:
            continue
        group = f"chart_{zone}"
        # The two match zones use only the enlarged diagram on the map.
        world = [0, 0, side, side] if side else [78, 23, 126, 56]
        pages.append(dict(id=page, kind="zone" if side else "close_up",
                          title=zones[zone]["name"], group=group, area=f"{group}/ground",
                          world=world, uniform=True, zones=[zone], list_order=page,
                          npc_marks=False, minimap_zones=[zone]))
        config["open"].append(dict(zones=[zone], areas=[], page=page))
        config["links"].append(dict(area=f"index/to_{zone}",
                                    highlight=f"index/over_{zone}", page=page))

    # Reuse named journal points. A single finder choice can identify
    # multiple surveyed locations. Do not duplicate the existing Bailiff.
    finds = tables["world_map_finds"]
    def spot(row):
        return tuple(row[k] for k in ("page", "name", "kind", "x", "z"))
    seen = {spot(r) for r in finds}
    for loc in tables["quest_locations"]:
        if loc["kind"] not in ("npc", "monster") or not loc.get("show_point"):
            continue
        for point in loc["points"]:
            if point["nation"] != 0:
                continue
            row = dict(page=lookup[loc["zone"]], name=loc["name"], kind=loc["kind"],
                       x=float(point["x"]), z=float(point["z"]))
            if spot(row) not in seen:
                seen.add(spot(row))
                finds.append(dict(id=len(finds)+1, **row))
