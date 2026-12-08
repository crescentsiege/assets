"""Check the playable Crescent HUD, with the direct-child lookups of HUD-002."""
from pathlib import Path
import tomllib
from PIL import Image

PACKAGE = Path(__file__).resolve().parents[1] / "package"


def read(path):
    return tomllib.loads((PACKAGE / path).read_text())


def child(group, name, kind):
    for control in group.get("children", []):
        if control["id"].casefold() == name.casefold() and control["kind"] == kind:
            return control
    raise ValueError(f"{group['id']}: missing {kind} control {name}")


def check():
    registry = read("profile/ui/windows.toml")
    # UIS-023: validate the authored restore list even on engines that cannot load it yet.
    audit = PACKAGE.parent / "src/profile/audit"
    ui_values = PACKAGE / "profile/ui.toml"
    restore = read(ui_values if ui_values.exists() else audit / "ui.toml")["hide_all"]["restore"]
    conditions = {row["window"]: row.get("when", []) for row in restore}
    assert len(conditions) == len(restore) <= 64
    for name in ("hp_bar", "minimap", "chat", "info_box", "hotkeys", "buff_bar", "task_bar"):
        assert conditions[name] == [], name
    assert conditions["party"] == ["party_min:2"] and conditions["target_bar"] == ["target"]
    assert conditions["familiar_bar"] == conditions["familiar_vitals"] == ["familiar"]
    for name in conditions:
        assert {"never_focus", "keep_on_hide_all"} <= set(registry[name]["styles"]), name

    party = read("profile/ui/quests_party.toml")["nqp"]["party"]
    clans = read("profile/social.toml")["clans"]
    titles = clans.get("title_symbols")
    if titles is None:
        titles = read(audit / "social.toml")["clans"]["title_symbols"]
    king = read("profile/war.toml")["ruler"]["title"]
    king_symbol, = [row["texture"] for row in titles if row["title"] == king]
    assert king_symbol != party["leader_symbol"]
    for texture in (king_symbol, party["leader_symbol"]):
        with Image.open(PACKAGE / Path(texture).with_suffix(".png")) as image:
            assert image.size == (32, 32) and image.getchannel("A").getextrema() == (0, 255)

    login = registry["login"]
    variants = [(640, login["layout"])] + [
        (v["min_width"], v["layout"]) for v in login["place"]["by_width"]]
    for index, (minimum, layout) in enumerate(variants):
        maximum = variants[index + 1][0] - 1 if index + 1 < len(variants) else 16384
        root = read(layout)["root"]
        children = {child["id"]: child for child in root["children"]}
        assert root["kind"] == "window" and children["panel_account"]["kind"] == "window"
        assert children["landscape"]["rect"][2] >= maximum
        assert children["lower_bank"]["rect"][3] == root["rect"][3] == 16384
        assert {n["id"] for n in children["panel_account"]["children"] if n["kind"] == "entry"} == {"account", "password"}
    def window(role):
        return read(registry[role]["layout"])["root"]

    vital = window("hp_bar")
    for name in ("Progress_HP", "Progress_MSP", "Progress_HP_slow", "Progress_HP_drop", "Progress_HP_lasting"):
        child(vital, name, "progress")
    for name in ("Text_HP", "Text_MSP", "text_id", "text_level"):
        child(vital, name, "text")
    location = child(vital, "group_minimap", "window")
    child(location, "btn_maximize", "button")
    for name in ("text_zoneid", "text_position"):
        child(location, name, "text")

    minimap = window("minimap")
    picture = child(minimap, "Group_MiniMap", "window")
    child(picture, "Img_MiniMap", "image")
    child(picture, "Img_MiniMapBackground", "image")
    zone = next(row for row in read("tables/zones.toml")["row"] if row["id"] == 1)
    with Image.open((PACKAGE / zone["minimap"]).with_suffix(".png")) as chart:
        assert chart.size == (512, 512)

    chat = window("chat")
    child(child(chat, "edit0", "entry"), "str_Ch", "text")
    child(chat, "text0", "text")
    child(chat, "scroll", "scrollbar")
    for channel in read("profile/hud.toml")["chat"]["channels"]:
        child(child(chat, "base_filter", "window"), channel["filter_toggle"], "button")
    child(window("info_box"), "text_message", "text")
    child(window("target_bar"), "pro_target", "progress")
    child(window("buff_bar"), "img_bar", "image")
    child(window("top_notice"), "text_notice", "text")
    task = window("task_bar")["rect"]
    hotkeys = window("hotkeys")["rect"]
    task_edge = registry["task_bar"]["place"]["anchor"]["offset"][0] + task[2] - task[0]
    bar_start = (1024 - (hotkeys[2] - hotkeys[0])) // 2 + registry["hotkeys"]["place"]["anchor"]["offset"][0]
    assert task_edge < bar_start, "The travel controls overlap the first hotkey at 1024 pixels"
    desk = window("task_bar_sub")
    for button in read("profile/ui/helper.toml")["hlp"]["subbar"]["buttons"]:
        group, control = button["control"].split("/")
        child(child(desk, group, "window"), control, "button")
        assert button["arg"] in registry
    for name in ("base_task00", "base_task01"):
        variant = child(window("task_bar"), name, "window")
        child(variant, "progress_exp", "progress")
        child(variant, "str_exp", "text")

    for row in read("profile/skills.toml")["hotkeys"]["window"]["layouts"]:
        group = child(window("hotkeys"), row["group"], "window")
        for key, kind in (("slots", "area"), ("icons", "image"), ("names", "text"), ("counts", "text")):
            assert len(set(row[key])) == 8
            for name in row[key]:
                child(group, name, kind)
        for slot in range(8):
            assert child(group, f"key_{slot}", "text")["text"]["literal"] == str(slot + 1)
        child(group, row["page"], "text")
    print("Bellwater HUD: live vitals, target, buffs, XP, chat, information, minimap and eight hotkeys resolved.")


if __name__ == "__main__":
    check()
