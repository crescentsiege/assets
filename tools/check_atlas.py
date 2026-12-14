"""Check the atlas controls, coordinates and finder against the shipped profile."""
from pathlib import Path

from PIL import Image

from check_charter import ROOT, read
from check_contest import control


def rows(name):
    return read(f"package/tables/{name}.toml")["row"]


def check():
    layout = read("package/ui/layouts/world_map.cslayout")["root"]
    helper = read("package/profile/ui/helper.toml")["hlp"]["world_map"]
    pages = {r["id"]: r for r in rows("world_map_pages")}
    openings = {z: r["page"] for r in helper["open"] for z in r["zones"] if not r["areas"]}
    zones = {r["id"]: r for r in rows("zones")}
    assert openings.keys() == zones.keys() and openings[3] == 2
    assert pages[1]["kind"] == "world" and len(set(openings.values())) == len(zones)
    assert len(set(p["list_order"] for p in pages.values() if p["list_order"])) == len(pages)
    assert {link["page"] for link in helper["links"]} == set(openings.values())
    # At the authored 11 pt setting the page list uses 23 px rows. Keep
    # the last court accessible and leave the whole chart visible while
    # choosing a destination. The finder has its own scroll controls.
    listing = control(layout, "grp_page_list/list_pages")
    assert listing["font"]["size"] == 11
    assert listing["rect"][3] - listing["rect"][1] >= 23 * len(pages)
    for popup in ("grp_page_list", "grp_finder"):
        rect = control(layout, popup)["rect"]
        assert rect[0] >= control(layout, "field")["rect"][2]
        assert rect[1] >= control(layout, "btn_page_list")["rect"][3]
        assert rect[3] <= control(layout, "flags")["rect"][1]
    assert control(layout, "grp_finder")["rect"][1] >= control(layout, "txt_finder")["rect"][3]
    for index in range(32):
        rect = control(layout, f"grp_finder/txt_find_{index}")["rect"]
        assert rect[3] <= control(layout, "grp_finder")["rect"][3] - control(layout, "grp_finder")["rect"][1]
    for link in helper["links"]:
        assert control(layout, link["area"])["kind"] == "area"
        assert control(layout, link["highlight"])["kind"] == "image"

    for zone, item in zones.items():
        page = pages[openings[zone]]
        assert page["zones"] == page["minimap_zones"] == [zone]
        area = control(layout, page["area"])
        art = control(layout, page["group"] + "/chart")
        assert area["kind"] == "area" and art["rect"] == area["rect"]
        assert art["texture"] == item["minimap"]
        x, y, w, h = area["rect"]
        a, b, c, d = page["world"]
        assert (w-x)*(d-b) == (h-y)*(c-a)
        if page["kind"] == "close_up":
            walk = read("src/zones/match-court.walk.toml")
            assert [a, b, c, d] == [n*walk["cell"] for n in walk["bounds"]]
        else:
            data = read((Path("package") / item["zone"]).with_suffix(".zone.toml"))
            land = read((Path("package") / data["terrain"]).with_suffix(".terrain.toml"))
            side = (land["samples_per_side"]-1)*land["cell_size"]
            assert [a, b] == land["origin"] and c-a == d-b == side
            with Image.open((ROOT/"package"/art["texture"]).with_suffix(".png")) as chart:
                assert art["uv"] == [0, 0, *chart.size]

    arrow = helper["find_arrow"]
    assert len(set(helper["find_colours"].values())) == 3
    for frame in set(arrow["frames"]):
        with Image.open((ROOT/"package"/frame).with_suffix(".png")) as art:
            alpha = art.getchannel("A")
            w, h = art.size
            assert w == h and w >= arrow["size"]
            # A square button obscures the place name and the pin's foot.
            assert all(alpha.getpixel((x, y)) == 0 for x in (0, w-1) for y in (0, h-1))
            assert max(alpha.getpixel((x, h-1)) for x in (w//2-1, w//2)) > 100
    locations = rows("world_map_finds")
    spots = set()
    for row in locations:
        a, b, c, d = pages[row["page"]]["world"]
        assert a <= row["x"] <= c and b <= row["z"] <= d, row
        spots.add(tuple(row[k] for k in ("page", "name", "kind", "x", "z")))
    assert len(spots) == len(locations)
    for loc in rows("quest_locations"):
        if loc["kind"] in ("npc", "monster") and loc.get("show_point"):
            for point in loc["points"]:
                if point["nation"] == 0:
                    assert (openings[loc["zone"]], loc["name"], loc["kind"],
                            point["x"], point["z"]) in spots
    print(f"Atlas checked across {len(zones)} zones, {len(pages)} pages and {len(spots)} finder points.")


if __name__ == "__main__":
    check()
