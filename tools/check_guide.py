"""Check Crescent's stock/staged reader interfaces before each package build."""
from functools import lru_cache
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return tomllib.loads((ROOT / path).read_text())


@lru_cache(None)
def layout(name):
    entry = read("package/profile/ui/windows.toml")[name]
    return read("package/" + entry["layout"])["root"]


def child(root, path, kind):
    for name in path.split("/"):
        matches = [node for node in root.get("children", []) if node["id"] == name]
        assert len(matches) == 1, path
        root = matches[0]
    assert root["kind"] == kind, path
    return root


def quay_and_hall():
    styles = read("src/profile/m13/ui/stalls.toml")["mch"]
    server = read("src/profile/m13/world/stalls.toml")["stall"]["styles"]
    for style in styles["stall"]["styles"]:
        slots = styles["cells"][style["board"]]["board"]
        count = next(r["board"] for r in server if r["style"] == style["style"])
        assert len(slots) == style["board_cells"] == count
        assert (ROOT/"package"/style["model"]).is_file()
        for slot in slots:
            child(layout(style["board"]), slot, "area")
    social = read("src/profile/m11/social.toml")
    for source in social["clans"]["symbol"]["sources"]:
        child(layout("symbol_source"), source["button"], "button")
    for window, area in (("symbol_preview","area_crest"),("symbol_preview_char","area_chr")):
        for key, kind in ((area,"area"),("btn_ok","button"),("btn_cancel","button")):
            child(layout(window), key, kind)
    for binding in social["rankings"]["windows"]:
        tree = layout(binding["window"])
        for group in binding["groups"]:
            for index in {*range(binding["rows"]), binding["own_row"]}:
                for role, pattern in binding["ids"].items():
                    key = pattern.format(prefix=group["prefix"], n=index)
                    child(tree, group["group"]+"/"+key, "image" if role == "mark" else "text")
    cells = read("src/profile/m13/ui/item_extras.toml")["ixc"]["cells"]
    for control in cells["char_seal_items"]["copy"]:
        child(layout("char_seal_items"), control, "area")
    for row in cells["char_seal_info"]["places"]:
        child(layout("char_seal_info"), row["control"], "area")
    boards = read("src/profile/a8/boards.toml")["blc"]["board"]
    assert boards["rows"] == read("src/profile/m13/boards.toml")["sale_board"]["page_rows"]
    for column in boards["columns"]:
        for n in range(column["first"], column["first"] + boards["rows"]):
            child(layout("sale_board"), f"text_{n:02}", "text")
    party = read("src/profile/m10/ui/quests_party.toml")["nqp"]["board"]
    for column in party["columns"]:
        for n in range(column["first"], column["first"] + party["rows"]):
            child(layout("party_board"), f"text_{n:02}", "text")


def exchange_and_service_results():
    rows = read("package/profile/ui/items.toml")["iwn"]["area_kinds"]
    expected = {"trade":{"trade_own":12, "trade_partner":12, "inv":32}, "loot":{"loot":8},
                "shop":{"shop":24, "inv":32}}
    for key, groups in expected.items():
        tree = layout(key)
        for role, size in groups.items():
            row, = [r for r in rows if r.get("window") == key and r["role"] == role]
            cells = [n for n in tree["children"] if n.get("area_kind") == row["kind"]]
            assert len(cells) == size
            for i in range(size):
                child(tree, f"s_count_{i+row.get('count_offset',0)}", "text")
    tooltip = layout("item_info")
    assert tooltip["rect"] == child(tooltip, "mins", "image")["rect"]
    assert tooltip["rect"][3] <= 48
    for i in range(40):
        assert child(tooltip, f"string_{i}", "text")["hidden"]
    headings = {n.get("text",{}).get("literal") for n in layout("trade")["children"]}
    assert {"Your offer","Their offer"} <= headings
    for key, button in (("helper","btn_tab_quests"),("help","grp_page/btn_return"),("shop","btn_close"),
                        ("loot","btn_take_all"),("trade","btn_trade_my"),("sale_board","btn_trade")):
        assert child(layout(key),"heading","text")["font"] == {"role":"title","size":20}
        assert child(layout(key),button+"/label","text")["font"] == {"role":"ui","size":14}
    for key in ("familiar_service","item_service"):
        tree = layout(key)
        child(tree, "a_result", "area")
        for name in ("img_cover_01","img_cover_02","img_result","img_upgrade"):
            assert child(tree, name, "image")["hidden"]
        for outcome in ("s","f"):
            frames = [child(tree, f"img_{outcome}_load_{i}", "image") for i in range(19)]
            assert all(f["hidden"] for f in frames)
            assert len({tuple(f["rect"]) for f in frames}) == 19


def main():
    attributes = read("package/profile/items.toml")["stats"]
    status = read("package/profile/ui/items.toml")["iwn"]["status"]
    stats = {r["key"] for r in read("package/tables/stats.toml")["row"]}
    assert attributes["points_stat"] in stats
    assert {r["stat"] for r in status["raise"]} == set(attributes["raisable"]) <= stats
    for row in status["raise"]:
        child(layout("status_page"), row["control"], "button")
    lines = {r["control"]: r["text"] for r in status["lines"]}
    strings = read("package/strings/en/guide.toml")
    for stat in [attributes["points_stat"], *attributes["raisable"]]:
        assert any("{stat." + stat + "}" in strings[text] for text in lines.values())
    pages = {r["id"]: r for r in read("package/tables/help_pages.toml")["row"]}
    topics = read("package/tables/help_topics.toml")["row"]
    sections = {r["id"] for r in topics if r["kind"] == "menu"}
    assert len(topics) == 19 and len(pages) == 17
    assert all(r["parent"] in sections for r in topics if r["kind"] == "page")
    strings = read("src/profile/a8/strings/en/guide.toml")
    for row in [*topics, *pages.values()]:
        assert row["title"] in strings and ("body" not in row or row["body"] in strings)
    assert all(row["help"] in pages for row in read("package/tables/item_services.toml")["row"])
    for role in ("tree_help", "txt_help", "edit_find", "txt_back"):
        child(layout("helper"), read("package/profile/ui/screens.toml")["helper"][role],
              {"tree_help":"tree","edit_find":"entry"}.get(role, "text"))
    quay_and_hall()
    exchange_and_service_results()
    book = layout("help")
    child(book, "grp_page/area_body", "text")
    for group in ("grp_page","grp_list"):
        child(book, group+"/btn_close", "button")
    for index in range(16):
        child(book, f"grp_list/btn_row_{index}", "button")
        child(book, f"grp_list/txt_row_{index}", "text")
    commands = read("src/profile/a8/hud.toml")["cmd"]
    for row in commands["list"]:
        assert 0 <= row["category"] < len(commands["categories"])
        assert row["word"] in strings and row["tooltip"] in strings
    for name in ("list_categories", "list_commands"):
        child(layout("command_list"), name, "list")
    child(layout("command_prompt"), "edit_arg", "entry")
    notice = read("src/profile/a8/realm/war.toml")["war"]["notices_file"]
    lines = (ROOT/"src/profile/a8/realm"/notice).read_text().splitlines()
    assert 0 < len(lines) <= 40 and all(len(s.encode()) <= 256 for s in lines)
    assert 0 < lines.index("#") < len(lines)-1
    for name in ("txt_notice","txt_event","txt_tip","txt_event_heading"):
        child(layout("notice"), name, "text")
    for images in read("src/profile/a8/boards.toml")["blc"]["end_screen"]["sets"]:
        for name, texture in images.items():
            assert child(layout("end_screen"), name, "image")["texture"] == texture
            assert (ROOT/"package"/Path(texture).with_suffix(".png")).is_file()
    print(f"Field guide: {len(topics)} journal topics, {len(pages)} pages, {len(read('package/tables/item_services.toml')['row'])} service links, "
          f"{len(commands['list'])} commands in 3 categories, entry notice and quit art.")


if __name__ == "__main__":
    main()
