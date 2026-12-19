"""Check authored controls at native pixel scale, before client-driven resizing."""
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import tomllib

from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "package"
DEFAULT = (1600, 900)
SIZES = (DEFAULT, (1920, 1080), (1024, 768))


def read(path):
    return tomllib.loads(path.read_text())


def variants(row):
    paths = row["layout"]
    place = row["place"]
    if isinstance(place, dict) and "by_width" in place:
        # Check the controls and textures of every
        # variant at every size, including the fallback layout.
        return [paths, *(choice["layout"] for choice in place["by_width"])]
    return [paths] if isinstance(paths, str) else paths.values()


def scaled_box(rect, width, height):
    # LAY-041 truncates each non-negative design edge independently.
    assert min(rect) >= 0
    l, t, r, b = rect
    return l*width//1024, t*height//768, r*width//1024, b*height//768


def place_root(rect, place, frames, width, height):
    """LAY-041 at scale 1. Children are relative to the placed origin."""
    x, y, right, bottom = rect
    w, h = right - x, bottom - y
    if isinstance(place, dict) and "scaled" in place:
        assert place["scaled"] == {"fonts": False}
        return scaled_box(rect, width, height)
    if place == "file":
        return rect
    if place == "full_viewport":
        return (0, 0, width, height)
    if isinstance(place, dict) and "anchor" in place:
        anchor = place["anchor"]
        l, t, r, b = frames[anchor["after"]] if "after" in anchor else (0, 0, width, height)
        edge = anchor["edge"]
        dx, dy = anchor["offset"]
        x = dx + (l if "left" in edge else r - w if "right" in edge else l + int((r-l-w)/2))
        y = dy + (t if "top" in edge else b - h if "bottom" in edge else t + int((b-t-h)/2))
    else:
        if place == "centre":
            dx, dy = 0, 0
        elif "by_width" in place:
            dx, dy = 0, 0
        else:
            dx, dy = place["centre"]["offset"]
        x, y = int((width-w)/2) + dx, int((height-h)/2) + dy
        if "by_width" in place:
            x, y = max(0, x), max(0, y)
    return x, y, x + w, y + h


def descendants(root, x, y, hidden=False):
    for child in root.get("children", []):
        l, t, r, b = child["rect"]
        box = (x+l, y+t, x+r, y+b)
        inactive = hidden or child.get("hidden", False)
        yield child, box, inactive
        yield from descendants(child, x+l, y+t, inactive)


def separate(boxes, context):
    for (a, first), (b, second) in combinations(boxes, 2):
        l, t, r, bottom = first
        x, y, right, low = second
        assert min(r, right) <= max(l, x) or min(bottom, low) <= max(t, y), (
            context, a, first, b, second)


def check_contract_actions(root):
    viewer = read(PACKAGE / "profile/ui/quests_party.toml")["nqp"]["viewer"]
    assert viewer["dialogue_close"] is True
    groups = {c["id"]:c for c in root["children"]}
    middle = groups["group_middle"]
    assert middle["rect"][3] == groups["group_0"]["rect"][1]
    separate([(c["id"],c["rect"]) for c in middle["children"]], "contract headings")
    for i in range(4):
        row = {c["id"]:c for c in groups[f"group_{i}"]["children"]}
        cells = [c for key,c in row.items() if "_needs_" in key]
        assert len(cells) == 5
        separate([(c["id"], c["rect"]) for c in cells], "contract objectives")
        count = row[f"txt_needs_count_{i}"]
        assert count["font"]["size"] >= row[f"txt_needs_first_{i}"]["font"]["size"]
    actions = {c["id"]:c for c in groups["group_bottom"]["children"] if c["kind"]=="button"}
    # NQP-044 swaps the journal actions for one or two dialogue choices.
    for modes in (("accept","giveup","close"), ("menu_0","close"), ("menu_0","menu_1")):
        visible = [actions["btn_"+key] for key in modes]
        assert all(c["hidden"] for c in visible)
        separate([(c["id"],c["rect"]) for c in visible], "contract actions")


def check_menu(root):
    # CSC-101 subtracts one image height per missing row.
    children = {n["id"]: n for n in root["children"]}
    group = children["base_dynamic"]
    rows = {n["id"]: n["rect"] for n in group["children"]}
    step = rows["img_dynamic00"][3] - rows["img_dynamic00"][1]
    for i in range(16):
        button = rows[f"btn_dynamic{i:02}"]
        assert button == rows[f"img_dynamic{i:02}"]
        assert button[1::2] == [i*step, (i+1)*step]
    assert group["rect"][1] + 16*step == children["base_default"]["rect"][1]


@lru_cache(maxsize=None)
def font(asset, points):
    return ImageFont.truetype(str(PACKAGE / asset), round(points * 96 / 72))


def check_label(node, width, roles, path):
    text = node.get("text")
    if not isinstance(text, dict) or not node.get("single_line", True):
        return
    literal = text["literal"].strip()
    if not literal:
        return
    style = node["font"]
    role = roles[style["role"]]
    # STR-025 at 96 DPI. Dynamic content still needs a populated client capture.
    assert role["size_basis"] == "em"
    advance = font(role["regular"], style["size"]).getlength(literal)
    assert advance <= width, (path, literal, advance, width)


def check_wrapped(label, roles, text, key, *, word_margin=False, line_gap=0):
    """Check runtime text against the space visible before scrolling."""
    left, top, right, bottom = label["rect"]
    style = label["font"]
    face = font(roles[style["role"]]["regular"], style["size"])
    width = right-left
    if word_margin:
        # A line can wrap earlier in the client than in a shaped Pillow run.
        # Reserve one space for the strip, where Reed silk filled a fifth line.
        width -= face.getlength(" ")
    lines = 0
    for paragraph in text.split("<br>"):
        lines += 1
        line = ""
        for word in paragraph.split():
            assert face.getlength(word) <= right-left, (key, word)
            candidate = (line + " " + word).strip()
            if face.getlength(candidate) > width:
                lines += 1
                line = word
            else:
                line = candidate
    height = lines * sum(face.getmetrics()) + (lines - 1) * line_gap
    assert not label["single_line"] and height <= bottom-top, (key, lines)
    return line


def check_histories(root, roles):
    labels = {child["id"]: child for child in root["children"]}
    strings = read(PACKAGE / "strings/en/nation.toml")
    for nation in read(PACKAGE / "tables/nations.toml")["row"]:
        key = nation["history"]
        check_wrapped(labels[f"text_{nation['id']}"], roles, strings[key], key)


def check_journal(root, roles):
    # Leave space under the first line for the live count and either
    # the required item or the first line of the current instructions.
    label, = (c for c in root["children"] if c["id"] == "txt_note")
    left, _, right, _ = label["rect"]
    style = label["font"]
    face = font(roles[style["role"]]["regular"], style["size"])
    strings = read(PACKAGE / "strings/en/vale.toml")
    quests = {q["id"]: q for q in read(PACKAGE / "tables/quests.toml")["row"]}
    for step in read(PACKAGE / "tables/quest_steps.toml")["row"]:
        quest = quests[step["quest"]]
        # The offer shares the same three visible lines as the hand-in.
        offer = strings[step["text_offer"]]
        check_wrapped(label, roles, offer, step["text_offer"], word_margin=True, line_gap=6)
        # At the counter the whole hand-in replaces the journal excerpt.
        # Allow for the 33 px spacing between baselines at size 14.
        ready = strings[step["text_ready"]]
        check_wrapped(label, roles, ready, step["text_ready"], word_margin=True, line_gap=6)
        if not step.get("kills"):
            # Travel and service contracts are ready on acceptance.
            # Fit the current task and next turn beneath the description,
            # and the whole hand-in when talking to the recipient.
            lines = ready.split("<br>")
            assert len(lines) >= 2
            page = "<br>".join([strings[quest["description"]], *lines[:2]])
            check_wrapped(label, roles, page, quest["title"], word_margin=True)
            continue
        description = strings[quest["description"]]
        assert not any(br in description for br in ("|", "<br>", "\n"))
        assert face.getlength(description) <= right-left, description
        if not step.get("needs"):
            for field in ("text_active", "text_ready"):
                line, _ = strings[step[field]].split("<br>", 1)
                assert face.getlength(line) <= right-left, line
            assert strings[step["text_active"]].replace("<br>", " ") == strings[quest["summary"]]


def check_map_directions(root, roles):
    label, = (c for c in root["children"] if c["id"] == "txt_map_desc")
    strings = read(PACKAGE / "strings/en/vale.toml")
    for row in read(PACKAGE / "tables/quest_locations.toml")["row"]:
        key = row["caption"]
        # The contract map advances 29 px per row in the client.
        # Five 27 px font boxes fit on paper, but the last row clips.
        check_wrapped(label, roles, strings[key], key, word_margin=True, line_gap=2)


def check_summaries(root, roles):
    # Opening the strip should reveal the hand-in name on the first page.
    label, = (c for c in root["children"] if c["id"] == "text_content")
    strings = read(PACKAGE / "strings/en/vale.toml")
    for quest in read(PACKAGE / "tables/quests.toml")["row"]:
        key = quest["summary"]
        last = check_wrapped(label, roles, strings[key], key, word_margin=True)
        if key == "vale.q3.summary":
            # Keep the loot button name together even if the client fits
            # one more word than the conservative line estimate.
            full = check_wrapped(label, roles, strings[key], key)
            assert last == full and last.startswith("Take all."), (last, full)


def tip_boxes(width, roles, tip):
    # BLC-033 centres each line independently. Check the longest one
    # against the map and the tracker's full occupied area.
    style = read(PACKAGE / "profile/ui/boards.toml")["blc"]["tips"]
    strings = read(PACKAGE / "strings/en/vale.toml")
    # HUD-004 paints all eight neighbours for the BLC-033 outline.
    assert style["effect"] == "outline"
    y = style["y"]
    boxes = []
    for i, key in enumerate([tip["title"], *tip["lines"]]):
        points = style["title_size"] if i == 0 else style["line_size"]
        face = font(roles[style["role"]]["regular"], points)
        half = int(face.getlength(strings[key]) / 2) + 3
        boxes.append((key, (width//2-half, y-1, width//2+half, y+sum(face.getmetrics())+1)))
        y += style["first_gap"] if i == 0 else style["line_gap"]
    return boxes


def check_contract_list(root, roles):
    tab, = (c for c in root["children"] if c["id"] == "grp_quests")
    fields = {c["id"]: c for c in tab["children"]}
    count = fields["txt_quest_count"]
    separate([(key, fields[key]["rect"]) for key in ("txt_quest_count", "contract_hint")], "Contracts")
    label = read(PACKAGE / "strings/en/quests.toml")["quests.journal.count"]
    width = count["rect"][2] - count["rect"][0]
    for n in range(len(read(PACKAGE / "tables/quests.toml")["row"]) + 1):
        check_label(dict(count, text={"literal": label.format(count=n)}), width, roles, "Contracts")


def check_by_level(root, roles):
    tab, = (c for c in root["children"] if c["id"] == "grp_guide")
    controls = {c["id"]: c for c in tab["children"] if c["id"]}
    separate([(name, c["rect"]) for name, c in controls.items()], "By level")
    assert read(PACKAGE / "profile/ui/quests_party.toml")["nqp"]["guide"]["per_page"] == 1
    strings = read(PACKAGE / "strings/en/vale.toml")
    # The client supplies the title through the button's text child.
    caption, = (c for c in controls["btn_title0"]["children"] if c["id"] == "label")
    width = caption["rect"][2] - caption["rect"][0]
    for quest in read(PACKAGE / "tables/quests.toml")["row"]:
        title = quest["title"]
        check_label(dict(caption, text={"literal": strings[title]}), width, roles, title)
        key = quest["summary"]
        check_wrapped(controls["text_guide0"], roles, strings[key], key)


def check_field_guide(root, roles):
    tab, = (c for c in root["children"] if c["id"] == "grp_help")
    labels = {c["id"]: c for c in tab["children"]}
    body = labels["txt_help"]
    assert body["rect"][3] < labels["txt_back"]["rect"][1]
    strings = read(PACKAGE / "strings/en/guide.toml")
    for topic in read(PACKAGE / "tables/help_topics.toml")["row"]:
        if topic["kind"] == "page":
            key = topic["body"]
            check_wrapped(body, roles, strings[key], key)


def check_finder(root, roles):
    # Verify every dynamically assigned name against every visible row.
    finder, = (c for c in root["children"] if c["id"] == "grp_finder")
    slots = [c for c in finder["children"] if c["id"].startswith("txt_find_")]
    strings = read(PACKAGE / "strings/en/vale.toml")
    names = {strings[r["name"]] for r in read(PACKAGE / "tables/world_map_finds.toml")["row"]}
    assert len(names) <= len(slots)
    bottom = 0
    for i, slot in enumerate(slots):
        assert slot["id"] == f"txt_find_{i}"
        l,t,r,b = slot["rect"]
        assert t >= bottom and b-t >= 24
        bottom = b
        style = slot["font"]
        face = font(roles[style["role"]]["regular"], style["size"])
        assert sum(face.getmetrics()) <= b-t
        for name in names:
            assert face.getlength(name) <= r-l, name


def inventory_frame(registry, layouts, width, height):
    # Use the live variant at each width and protect its visible foreground.
    row = registry["inventory"]
    options = [v for v in row["place"]["by_width"] if width >= v["min_width"]]
    path = max(options, key=lambda v: v["min_width"])["layout"] if options else row["layout"]
    root = layouts[path]
    position = place_root(root["rect"], row["place"], {}, width, height)
    children = list(descendants(root, *position[:2]))
    frame = next(box for node, box, _ in children if node["id"] == "frame")
    left, top, right, bottom = frame
    slots = []
    for node, box, hidden in children:
        if node["kind"] in ("area", "button", "text", "image"):
            l, t, r, b = box
            assert left <= l <= r <= right and top <= t <= b <= bottom, (width, path, node["id"], box)
        if node["kind"] == "area" and not hidden:
            slots.append((node["id"], box))
    assert len(slots) == 44  # portrait, ten worn, 32 pack and discard
    separate(slots, (width, path))
    return frame


def check():
    settings = read(PACKAGE / "profile/ui/settings.toml")
    assert settings == read(ROOT / "src/profile/a8/settings.toml")
    assert settings["defaults"]["video.resolution"] == list(DEFAULT)
    assert "video.resolution" not in settings.get("locked", {})
    roles = read(ROOT / "src/ui/font-roles.toml")["roles"]
    registry = read(PACKAGE / "profile/ui/windows.toml")
    layouts = {f.relative_to(PACKAGE).as_posix(): read(f)["root"]
               for f in (PACKAGE / "ui/layouts").glob("*.cslayout")}
    for path, root in layouts.items():
        textures = {node.get("texture") for node, _, _ in descendants(root, 0, 0)}
        assert "ui/skin/night-brass.ktx2" in textures and "ui/skin/enamel.ktx2" not in textures, path
    nursery = layouts[registry["familiar_service"]["layout"]]
    positions = {node["id"]: box for node, box, _ in descendants(nursery, 0, 0)}
    assert positions["egg"] == positions["img_upgrade"]
    assert positions["a_result"] == positions["img_result"]
    check_menu(layouts[registry["player_menu"]["layout"]])
    check_contract_actions(layouts[registry["quest_viewer"]["layout"]])
    check_journal(layouts[registry["quest_viewer"]["layout"]], roles)
    check_map_directions(layouts[registry["quest_map"]["layout"]], roles)
    check_summaries(layouts[registry["event_content"]["layout"]], roles)
    check_finder(layouts[registry["world_map"]["layout"]], roles)
    check_contract_list(layouts[registry["helper"]["layout"]], roles)
    check_by_level(layouts[registry["helper"]["layout"]], roles)
    check_field_guide(layouts[registry["helper"]["layout"]], roles)
    for width, height in SIZES:
        frames = {}
        checked = set()
        count = 0
        for name, row in registry.items():
            for path in variants(row):
                checked.add(path)
                root = layouts[path]
                if name == "nation_select":
                    check_histories(root, roles)
                frame = place_root(root["rect"], row["place"], frames, width, height)
                frames[name] = frame
                targets = []
                scaled = isinstance(row["place"], dict) and "scaled" in row["place"]
                origin = root["rect"] if scaled else frame
                for node, box, hidden in descendants(root, *origin[:2]):
                    if scaled:
                        box = scaled_box(box, width, height)
                    key, kind = node["id"], node["kind"]
                    # Front scenery bleeds beyond the screen. IWN-053 measures and
                    # reflows hidden tooltip lines only when an item is inspected.
                    if name in ("login", "nation_select") and kind == "image" and key in (
                            "landscape", "lower_bank", "upper_sky", "reeds"):
                        continue
                    if name == "item_info" and hidden and kind == "text" and key.startswith("string_"):
                        continue
                    l, t, r, b = box
                    assert 0 <= l <= r <= width and 0 <= t <= b <= height, (width, path, key, box)
                    if kind == "text":
                        check_label(node, r-l, roles, path)
                    count += 1
                    # Ignore alternate faces of the same control and mutually
                    # exclusive actions. Drop areas may contain other controls.
                    if hidden or kind not in ("button", "entry", "list", "slider"):
                        continue
                    if (name, key) in {("quest", "collapse"), ("class_change", "accept")}:
                        continue
                    if name == "task_bar" and (key, box) in targets:
                        continue
                    targets.append((key, box))
                separate(targets, (width, path))
        assert checked == layouts.keys(), layouts.keys() - checked
        # Persistent windows on entering the world. Check the minimap with the tracker below.
        baseline = ("hp_bar", "chat", "task_bar", "hotkeys", "info_box", "buff_bar", "target_bar")
        # HUD-031 moves base_right, grows the variants and stretches XP.
        # Only the visible children occupy screen space, not the empty root.
        bar = layouts[registry["task_bar"]["layout"]]
        _, y, _, bottom = frames["task_bar"]
        left, top, right, low = frames["hotkeys"]
        assert left + right == width
        for variant in bar["children"]:
            if variant["id"] == "base_menu":
                assert variant["hidden"]
                continue
            rects = {n["id"]: scaled_box(n["rect"], width, height) for n in variant["children"]}
            menu = rects["base_right"]
            edge = menu[0]
            start, first, end, last = rects["progress_exp"]
            assert first+y >= low and last+y <= height
            assert abs(start + edge - width) <= 1 and start <= left and edge >= right
            assert end == edge and rects["img_bg"] == rects["progress_exp"]
            assert rects["str_usernotice"][3]+y <= top
            assert right < edge
        frames["task_bar"] = (start, y+first, edge, bottom)
        active = [(name, frames[name]) for name in baseline]
        active.append(("shortcuts", (edge,y+menu[1],width,y+menu[3])))
        active.append(("inventory", inventory_frame(registry, layouts, width, height)))
        separate(active, width)
        # A hand-in may level the player. Keep the receipt beside the effect.
        receipt = frames["quest_reward"]
        assert receipt[2] <= width//2-128 and receipt[1] > frames["hp_bar"][3]
        assert receipt[3] < frames["chat"][1]
        # WKC-050 stacks the available quest at y=0. NQP-049 places the
        # tracker from its authored height, regardless of its current rows.
        mini = frames["minimap"]
        track = frames["quest_tracker"]
        track_top = (height - (track[3]-track[1]))//4
        assert mini[2] == width-6 and mini[3] <= track_top
        strip = frames["event_strip_quest"]
        assert strip[3]-strip[1] <= mini[1]
        field = [(name,box) for name,box in active if name!="inventory"]
        # BLC-033 displays one queued tip at a time.
        for tip in read(PACKAGE / "tables/tips.toml")["row"]:
            boxes = tip_boxes(width, roles, tip)
            if tip.get("quest") and tip["quest"]["status"] == "done":
                # Hand-in directions are drawn behind the reward window.
                separate(boxes + [("quest_reward", receipt)], width)
                if tip["quest"]["quest"] == 2:
                    # Leave room for both lamps at Tavi’s post in the hand-in view.
                    for (_, (left, _, right, _)), limit in zip(boxes[1:], [126, 90, 90], strict=True):
                        assert right - left <= limit, (left, right, limit)
            separate(field + boxes + [("minimap",mini),("tracker",(width-306,track_top,width,track_top+112))],width)
        left, top, edge, low = frames["chat"]
        assert left == 0 and low == int(696*height/768) and low <= y
        assert frames["info_box"] == (edge, top, frames["info_box"][2], low)
        for name in ("chat", "info_box"):
            layout = registry[name]["layout"]
            assert read(PACKAGE / layout)["design_size"] == [1024, 768]
            root = layouts[layout]
            text = next(box for node, box, _ in descendants(root, *root["rect"][:2])
                        if node["id"] in ("text0", "text_message"))
            _, y, _, bottom = scaled_box(text, width, height)
            assert bottom - y >= {1024: 152, 1600: 177, 1920: 213}[width]
        print(f"{width} x {height} at scale 1, {len(frames)} windows, {len(checked)} layouts, {count} control bounds checked")


if __name__ == "__main__":
    check()
