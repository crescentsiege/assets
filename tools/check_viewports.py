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
        # Only the scenery varies with width. Check the controls of every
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


def check_histories(root, roles):
    # Nation text is filled at runtime and can overflow even when the frame fits.
    labels = {child["id"]: child for child in root["children"]}
    strings = read(PACKAGE / "strings/en/nation.toml")
    for nation in read(PACKAGE / "tables/nations.toml")["row"]:
        label = labels[f"text_{nation['id']}"]
        l, t, r, b = label["rect"]
        style = label["font"]
        face = font(roles[style["role"]]["regular"], style["size"])
        lines = 1
        line = ""
        for word in strings[nation["history"]].split():
            assert face.getlength(word) <= r-l
            candidate = (line + " " + word).strip()
            if face.getlength(candidate) > r-l:
                lines += 1
                line = word
            else:
                line = candidate
        assert not label["single_line"] and lines * sum(face.getmetrics()) <= b-t, nation["history"]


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
                    if name == "task_bar" and key == "btn_change" and (key, box) in targets:
                        continue
                    targets.append((key, box))
                separate(targets, (width, path))
        assert checked == layouts.keys(), layouts.keys() - checked
        # Persistent windows on entering the world. HUD-150 starts the map closed.
        baseline = ("hp_bar", "chat", "task_bar", "hotkeys", "info_box", "buff_bar", "target_bar")
        # HUD stretches the task bar root across the viewport. Its two XP
        # variants and the menu occupy just the region above the hotkeys.
        bar = layouts[registry["task_bar"]["layout"]]
        rects = [scaled_box(node["rect"], width, height) for node in bar["children"]]
        _, y, _, bottom = frames["task_bar"]
        frames["task_bar"] = (min(r[0] for r in rects), y, max(r[2] for r in rects), bottom)
        separate([(name, frames[name]) for name in baseline], width)
        left, top, edge, low = frames["chat"]
        assert left == 0 and low == height
        assert frames["info_box"] == (edge, top, frames["info_box"][2], height)
        for name in ("chat", "info_box"):
            layout = registry[name]["layout"]
            assert read(PACKAGE / layout)["design_size"] == [1024, 768]
            root = layouts[layout]
            text = next(box for node, box, _ in descendants(root, *root["rect"][:2])
                        if node["id"] in ("text0", "text_message"))
            _, y, _, bottom = scaled_box(text, width, height)
            assert bottom - y >= {1024: 180, 1600: 214, 1920: 258}[width]
        print(f"{width} x {height} at scale 1, {len(frames)} windows, {len(checked)} layouts, {count} control bounds checked")


if __name__ == "__main__":
    check()
