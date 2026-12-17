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
    assert "ui" in read("profile/profile.toml")["parts"]["values"]
    restore = read("profile/ui.toml")["hide_all"]["restore"]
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
    titles = clans["title_symbols"]
    symbols = [r["texture"] for r in titles]
    assert party["leader_symbol"] not in symbols
    for texture in (*symbols, party["leader_symbol"]):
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

    glass = "ui/twinlight/field-trim.ktx2"
    with Image.open(PACKAGE/"ui/twinlight/field-trim.png") as atlas:
        assert atlas.mode == "RGBA" and atlas.size == (512,384)
        for key in ("hp_bar", "target_bar", "minimap"):
            frame, = [n for n in window(key)["children"] if n.get("texture") == glass]
            x,y,r,b = frame["uv"]
            assert [0,0,r-x,b-y] == frame["rect"]
            assert 160 <= atlas.getpixel(((x+r)//2,(y+b)//2))[3] < 225
    hot = child(window("hotkeys"), "bar", "window")
    config = read("profile/skills.toml")["hotkeys"]["window"]
    assert config["frame_over_slots"]
    for i, name in enumerate(config["layouts"][0]["icons"]):
        area = child(hot, f"hotkey_{i}", "area")
        background = child(hot, name, "image")
        assert background["texture"] == glass and not background.get("hidden")
        assert area["rect"] == background["rect"] == [5+40*i,1,43+40*i,39]
    for key in ("chat","info_box"):
        base = child(window(key),"base_chat" if key=="chat" else "base_msgwnd","window")
        assert child(base,"handle","image")["texture"] == glass
    vital = window("hp_bar")
    for name in ("Progress_HP", "Progress_MSP", "Progress_HP_slow", "Progress_HP_drop", "Progress_HP_lasting"):
        child(vital, name, "progress")
    for name in ("Text_HP", "Text_MSP", "text_id", "text_level"):
        child(vital, name, "text")
    location = child(vital, "group_minimap", "window")
    child(location, "btn_maximize", "button")
    for name in ("text_zoneid", "text_position"):
        child(location, name, "text")

    assert registry["check_button"]["template"]
    check = child(window("check_button"), "btn_check", "button")
    assert check["mode"] == "toggle" and check["rect"] == [0,0,17,17]
    journal = child(window("helper"), "grp_quests", "window")
    tree = child(journal, "tree_list", "tree")
    heading = child(tree, "template", "tree_node")
    assert [b["role"] for b in heading["children"]] == [0,1]
    text = child(journal, "txt_default", "text")["rect"]
    assert text[2]-text[0]+20 <= tree["rect"][2]-tree["rect"][0]

    rows = child(window("quest_tracker"), "bar_list", "window")
    fold = child(rows, "btn_line_title", "button")
    line = child(rows, "txt_line", "text")
    assert fold["hidden"] and line["hidden"]
    assert fold["rect"][2] < line["rect"][0] and fold["rect"][3] <= line["rect"][3]

    minimap = window("minimap")
    picture = child(minimap, "Group_MiniMap", "window")
    child(picture, "Img_MiniMap", "image")
    child(picture, "Img_MiniMapBackground", "image")
    assert picture["rect"] == [5,5,105,105]
    for key in ("Text_Position","str_zoneid"):
        child(minimap,key,"text")
    controls = child(minimap,"Group_Toggle","window")
    for key in ("Btn_ZoomIn","Btn_ZoomOut","btn_minimize","btn_globalmap"):
        child(controls,key,"button")
    assert read("profile/hud.toml")["minimap"] == {"attached": False, "zoom": 4.0, "start_visible": True}
    for zone in read("tables/zones.toml")["row"]:
        with Image.open((PACKAGE / zone["minimap"]).with_suffix(".png")) as chart:
            assert chart.width == chart.height and chart.width >= 512, zone["name"]

    strip = read("profile/wkc.toml")["wkc"]["strip"]
    quests = read("profile/ui/quests_party.toml")["nqp"]["notice"]
    assert strip["styles"][quests["style"]] == "quest"
    assert strip["styles"][clans["notice_style"]] == "notice"
    for style in strip["styles"]:
        name = "event_strip_" + style
        assert registry[name]["template"] and name in conditions
        box = window(name)
        button = child(box, "btn_item", "button")
        for index, caption in enumerate(("text_normal", "text_down", "text_on", "text_disable")):
            face, = [n for n in button["children"] if n["kind"] == "image" and n["role"] == index]
            title = child(face, caption, "text")
            if style == "quest":
                assert not title["single_line"] and title["rect"][3] - title["rect"][1] >= 36
                assert title["rect"][2] - title["rect"][0] >= 242
        child(box, "btn_fold", "button")
        child(box, "btn_unfold", "button")
    assert all(q.get("notice") for q in read("tables/quests.toml")["row"])
    target = window("target_bar")["rect"]
    notice = window("event_strip_quest")["rect"]
    assert (1024+target[2]-target[0])//2 < 1024-(notice[2]-notice[0]), "quest strip covers target"
    # The open summary shares the top right corner with the minimap.
    assert "always_on_top" in registry["event_content"]["styles"]
    assert "always_on_top" not in registry["minimap"]["styles"]
    assert not child(window("event_content"), "text_content", "text")["single_line"]
    child(window("event_content"), "scroll", "scrollbar")

    chat = window("chat")
    child(child(chat, "edit0", "entry"), "str_Ch", "text")
    for view, name in ((chat, "text0"), (window("info_box"), "text_message")):
        output = child(view, name, "text")
        assert output["font"] == {"role": "chat", "size": 7.5, "bold": True}
        assert output["valign"] == "bottom" and not output["single_line"]
        assert output["rect"][3] - output["rect"][1] >= 150
        child(child(view, "base_option", "window"), "btn_option", "button")
    profile = read("profile/hud.toml")
    # Test the ten-pixel Activity text over its glass on a mid-grey
    # field. Check the actual views separately for lighter backgrounds.
    vitals = profile["vitals"]
    gain, loss = vitals["gain_colour"], vitals["loss_colour"]
    assert read("profile/ui/items.toml")["iwn"]["fail_colour"] == loss
    assert gain != loss
    pane = child(window("info_box"), "base_area", "window")
    veil = child(pane, "glass", "image")
    with Image.open((PACKAGE / veil["texture"]).with_suffix(".png")) as atlas:
        x,y,r,b = veil["uv"]
        *rgb, alpha = atlas.getpixel(((x+r)//2, (y+b)//2))
    backing = [128 + (c-128)*alpha/255 for c in rgb]

    def luminance(channels):
        def linear(c):
            v = c / 255
            return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
        return sum(k*linear(c) for k,c in zip((.2126,.7152,.0722), channels))

    for ink in (gain, loss):
        assert ink >> 24 == 255
        letters = [(ink >> shift) & 255 for shift in (16,8,0)]
        assert (luminance(letters)+.05)/(luminance(backing)+.05) >= 4.5

    assert profile["chat"]["entry_controls"] == ["edit0"]
    assert child(chat, "edit0", "entry")["hidden"]
    for tab in profile["chat"]["tabs"]:
        child(chat, tab["button"], "button")
    assert profile["info"]["dock"] == 10
    for key, output in (("chat", "text0"), ("info", "text_message")):
        section = profile[key]
        assert section["drag_handles"] == [{"control": output, "views": [0, 1]}]
        assert section["snap"] == 10
        assert output in profile["chat"]["stretch"]
    desk = child(window("task_bar"), "base_menu", "window")
    assert desk["hidden"]
    child(desk, "btn_menu", "button")
    actions = profile["taskbar"]["buttons"]
    assert profile["taskbar"]["exp_overlap"] == 0
    names = ("status", "inventory", "skills", "helper", "world_map", "board", "settings")
    assert [row["arg"] for row in actions] == list(names)
    bindings = read("profile/controls/bindings.toml")["bind"]
    keys = {key: row["action"] for row in bindings for key in row["keys"]}
    assert len(keys) == sum(len(row["keys"]) for row in bindings)
    for i, (action, key) in enumerate(zip(actions, "UIKJMPO")):
        assert action["arg"] in registry or action["arg"] == "board"
        assert action["control"] == f"btn_{i:02d}"
        assert action["action"] == ("window_open" if i == 0 else "server" if key == "P" else "window")
        assert keys["Key"+key] == ("hud.world_map" if key == "M" else "window:party_board" if key == "P" else "window:"+names[i])
    assert keys["F10"] == "window:exit_menu" and keys["KeyL"] == "window:command_list"
    assert keys["KeyN"] == "hud.minimap"
    with Image.open(PACKAGE/"ui/twinlight/medallions.png") as atlas:
        assert atlas.size == (280,160) and atlas.mode == "RGBA"
    tabs = [c for c in window("skills")["children"] if c["id"].startswith("tab_")]
    assert tabs and all(c["mode"] == "push" for c in tabs)
    viewer = window("quest_viewer")
    for i in range(4):
        row = child(viewer, f"group_{i}", "window")
        for kind in ("needs", "return"):
            area = child(row, f"area_{kind}_{i}", "area")
            assert not area.get("children"), "Empty contract areas must have no visible frame"
    progress = window("quest_complete")
    assert progress["rect"][2] <= 360 and not any(c["kind"] == "image" for c in progress["children"])
    first = [child(progress, "group_"+k, "window")["rect"] for k in ("top", "0", "base")]
    assert sum(r[3] - r[1] for r in first) <= 64
    child(chat, "scroll", "scrollbar")
    notice = read("profile/ui/quests_party.toml")["nqp"]["complete"]
    assert notice["progress"] and notice["hold"] >= 4 and notice["fade_in"] <= .15
    assert notice["y"] > window("target_bar")["rect"][3]
    two_lines = sum(r[3] - r[1] for r in first) + first[1][3] - first[1][1]
    assert notice["y"] + two_lines < read("profile/hud.toml")["banner"]["y"]
    strings = read("strings/en/quests.toml")
    for kind in ("kill","item"):
        assert strings["quests.progress."+kind] == "{name} : {done} / {count}"
        assert "Completed" in strings["quests.progress."+kind+"s_done"]
    assert strings["quests.progress.title"] == "{title}"
    for channel in read("profile/hud.toml")["chat"]["channels"]:
        child(child(chat, "base_filter", "window"), channel["filter_toggle"], "button")
    child(window("target_bar"), "pro_target", "progress")
    child(window("buff_bar"), "img_bar", "image")
    child(window("top_notice"), "text_notice", "text")
    task = window("task_bar")["rect"]
    hotkeys = window("hotkeys")["rect"]
    for name in ("chat", "info_box"):
        assert registry[name]["place"] == {"scaled": {"fonts": False}}
    anchor = registry["hotkeys"]["place"]["anchor"]
    assert anchor == {"edge": "bottom", "offset": [0, -21]}
    assert registry["task_bar"]["place"] == {"scaled": {"fonts": False}}
    assert task[3] == 768 and hotkeys[3]-hotkeys[1] == 40
    desk = window("task_bar_sub")
    for button in read("profile/ui/helper.toml")["hlp"]["subbar"]["buttons"]:
        group, control = button["control"].split("/")
        child(child(desk, group, "window"), control, "button")
        assert button["arg"] in registry
        if control == "btn_character":
            # The status frame and its active page close together through the Close control.
            assert button["action"] == "window_open"
    for name in ("base_task00", "base_task01"):
        variant = child(window("task_bar"), name, "window")
        child(variant, "progress_exp", "progress")
        child(variant, "str_exp", "text")
        menu = child(variant, "base_right", "window")
        for i, (action,key) in enumerate(zip(actions,"UIKJMPO")):
            button = child(menu,action["control"],"button")
            assert button["tooltip"]["literal"].endswith(f"[{key}]")
            assert [face["role"] for face in button["children"]] == list(range(4))
            for face in button["children"]:
                n = face["role"]
                assert face["texture"] == "ui/twinlight/medallions.ktx2"
                assert face["uv"] == [40*i,40*n,40*i+40,40*n+40]

    for row in read("profile/skills.toml")["hotkeys"]["window"]["layouts"]:
        group = child(window("hotkeys"), row["group"], "window")
        assert row["names"] == []  # SKC-032 falls back to a tooltip.
        assert not any(n["id"].startswith("name_") for n in group["children"])
        for key, kind in (("slots", "area"), ("icons", "image"), ("counts", "text")):
            assert len(set(row[key])) == 8
            for name in row[key]:
                child(group, name, kind)
        for slot in range(8):
            key = child(group, f"key_{slot}", "text")
            assert key["text"]["literal"] == str(slot + 1)
            left, top, right, bottom = child(group, row["slots"][slot], "area")["rect"]
            # UIS-040 places the tooltip ten pixels above the pointer.
            x, y, r, b = key["rect"]
            assert left <= x < r <= (left + right) // 2
            assert (top + bottom) // 2 - 10 < y < b <= bottom
            assert any(n["kind"] == "image" and n["rect"] == key["rect"] for n in group["children"])
        child(group, row["page"], "text")
    print("Twinlight HUD: live vitals, target, buffs, XP, chat, information, minimap and eight hotkeys resolved.")


if __name__ == "__main__":
    check()
