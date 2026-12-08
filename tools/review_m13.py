"""Capture Crescent's M13 familiars and populated quay windows with the stock viewer."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import textwrap

from PIL import Image

import review_a1 as viewer
import review_a8_windows as ui


def windows():
    samples = ui.Samples()
    layouts = {}
    for key in ("stall_board", "solar_stall_board"):
        board = layouts[key] = ui.root(key)
        for index, item in enumerate((410, 702, 703, 705)):
            samples.icon(board, f"good_{index}", item)

    setup = layouts["stall_setup"] = ui.root("stall_setup")
    samples.icon(setup, "wares_0", 410)
    samples.icon(setup, "bag_0", 410)
    ui.find(setup, "edit_title")["text"] = {"literal": "Nursery provisions"}
    ui.fill(setup, n_0="3", text_money="100 copper each")

    mall = layouts["mall"] = ui.root("mall")
    offers = ui.rows(ui.P / "tables/mall_offers.toml")
    for offer in offers:
        index = offer["place"]
        samples.icon(mall, f"wares_{index}", offer["item"])
        ui.fill(mall, **{f"n_{index}": offer["count"]})
    first = offers[0]
    ui.fill(mall, text_balance="9 points", string_page="1 / 1",
            text_title=samples.strings[samples.items[first["item"]]["name"]],
            text_money=f'{first["price"]} points')

    layouts["fortune_pick"] = ui.root("fortune")
    fortune = layouts["fortune_result"] = ui.root("fortune")
    row = next(r for r in ui.rows(ui.P / "tables/fortunes.toml") if r["id"] == 2)
    ui.find(fortune, "base_pick")["hidden"] = True
    ui.find(fortune, "base_result")["hidden"] = False
    card = next(r for r in ui.rows(ui.P / "tables/fortune_cards.toml") if r["card"] == row["card"])
    ui.find(fortune, "img_card")["texture"] = card["picture"]
    ui.fill(fortune, str_title=samples.strings[row["title"]])
    lines = [line for paragraph in samples.strings[row["text"]].splitlines()
             for line in textwrap.wrap(paragraph, width=33)]
    for i in range(8):
        ui.find(fortune, f"img_star_{i}")["hidden"] = i >= row["stars"]
        ui.fill(fortune, **{f"str_line_{i}": lines[i] if i < len(lines) else ""})
    result = {}
    for key, window in layouts.items():
        plate = ui.node("image", "quay", 0, 0, *ui.SIZE, texture="ui/review/quay.ktx2", uv=[0, 0, *ui.SIZE])
        result[key] = ui.group(key, 0, 0, *ui.SIZE, plate, ui.centre(window))
    return result


def capture(store, channel, dest):
    dest.mkdir(parents=True, exist_ok=True)
    viewer.STORE, viewer.CHANNEL = store, channel
    panels = []
    for name, label, height, distance in (("wick-otter", "Wick Otter · familiar 1", .24, 2.05),
                                          ("sillback", "Sillback · guard 2", .54, 3.85)):
        clipped = viewer.capture((name, dest, f"npc/{name}/creature.cschr", "idle", 4, 38,
                                  (0, height, -.08), distance, 9, (640, 420)))
        if clipped:
            raise ValueError(f"Familiar touches the frame edge: {name}")
        panels.append((label, dest / (name + ".png")))
    # The viewer enumerates registered layouts. Use two temporary slots for the same fortune window.
    ui.render_populated(store, channel, dest, windows(), "crescent.m13-review", "m13-window-review",
                        slots={"fortune_pick": "fortune", "fortune_result": "showcase"})
    for key, label in (("stall_board", "Lunar Accord · four wares"), ("solar_stall_board", "Solar Dominion · four wares"),
                       ("stall_setup", "Sedge Ferry · three spurs for sale"), ("mall", "Quay catalogue · four offers"),
                       ("fortune_pick", "Pilot’s table · choose a card"), ("fortune_result", "Lantern · two stars")):
        panels.append((label, dest / (key + ".png")))
    # Enlarge the small projected boards on the sheet; retain each native-scale view alongside it.
    with TemporaryDirectory(prefix="m13-boards-") as folder:
        detail = []
        for label, path in panels:
            if path.stem in ("stall_board", "solar_stall_board"):
                cropped = Path(folder) / path.name
                with Image.open(path) as frame:
                    frame.crop((315, 253, 709, 515)).save(cropped)
                path = cropped
            detail.append((label, path))
        viewer.sheet(dest / "review.png", "Sedge Ferry · familiars and markets", detail, 2, (600, 420))
    manifest = (store / "packages/crescent.base/0.1.0.manifest").read_text().strip()
    (dest / "REVIEW.md").write_text(f"""# Sedge Ferry M13 review

[Review sheet](review.png) · [Wick Otter](wick-otter.png) · [Sillback](sillback.png)

Base channel `{channel}`, manifest `{manifest}`. Both models use frame 4 of their packaged idle clip. The stock viewer rendered the following native-scale layouts over the Sedge Ferry quay. The review supplies sample transaction state from the authored rows. Use the multiplayer tests to verify live transactions.

| Frames | What to inspect |
|---|---|
| [Accord](stall_board.png) and [Dominion](solar_stall_board.png) | The respective standard and four item cells. |
| [Stall](stall_setup.png) and [catalogue](mall.png) | A three-spur listing at 100 copper each and four mall offers. The pennant costs nine points. |
| [Fortune pick](fortune_pick.png) and [result](fortune_result.png) | Three card choices and the two-star Lantern. Its self-heal gives 1 HP immediately and 18 HP over 18 seconds. |
""")
    for path in dest.iterdir():
        if path.is_file():
            path.chmod(0o644)
    dest.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, default=ui.ROOT / "out")
    parser.add_argument("--channel", default="asset-check")
    parser.add_argument("--out", type=Path, default=Path("/tmp/cs-review/m13-prep"))
    args = parser.parse_args()
    capture(args.store.resolve(), args.channel, args.out.resolve())
