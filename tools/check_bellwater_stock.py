"""Rehearse the Bellwater listings and optionally draw their packed icons at native size."""
import argparse
import csv
import json
import struct
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from check_charter import ROOT, read

P = ROOT / "package"
FIELDS = ("shop", "page", "place", "item", "name", "buy", "sell", "durability", "half_repair", "icon")


def rows(table):
    return read(f"package/tables/{table}.toml")["row"]


def keyed(table):
    return {r["id"]: r for r in rows(table)}


def check():
    shops, items = keyed("shops"), keyed("items")
    stock = sorted((r for r in rows("shop_items") if r["shop"] in (1, 2)),
                   key=lambda r: (r["shop"], r["page"], r["place"]))
    names = read("package/strings/en/item.toml")
    ids = [400, 203, 208, 220, 225, 501, 502, 503, 504, 521, 522, 523, 524, 530, 400]
    assert [r["item"] for r in stock] == ids
    assert [r["price"] for r in stock] == [7, 12, 12, 12, 12, 18, 18, 18, 18, 16, 12, 16, 12, 6, 7]
    assert shops[1]["buys"] and not shops[2]["buys"]
    assert [(r["shop"], r["page"], r["place"]) for r in stock] == [(1, 0, i) for i in range(14)] + [(2, 0, 0)]
    assert all(r["place"] < shops[r["shop"]]["page_size"] and shops[r["shop"]]["currency"] == 0
               and "stock" not in r for r in stock)

    combat = keyed("npc_combat")
    zone = read("package/zones/reach.cszsrv")
    assert {201, 203, 204, 206} <= {s["template"] for s in zone["spawn"]}
    assert combat[201]["shop"] == 1
    look = keyed("looks")[keyed("npc_templates")[201]["look"]]
    merchant = read("package/" + look["character"])
    assert (P / merchant["collision"]).is_file(), "INP-052 requires a right-click mesh to open the shop"
    menu = next(r for r in read("src/tables/npc_menus.toml")["row"] if r["id"] == combat[204]["menu"])
    assert any(c["action"] == "shop" and c["arg"] == 2 for c in menu["choices"])
    skills = keyed("skills")
    dressing = items[400]
    skill = skills[dressing["use_skill"]]
    assert (dressing["use_consume"], dressing["stack_max"], dressing["use_cooldown"]) == (1, 16, 6)
    assert (skill["aim"], skill["cooldown"]) == ("self", 6)
    heal, = (r for r in rows("skill_effects") if r["skill"] == skill["id"])
    assert (heal["kind"], heal["amount"]) == ("spell", 9)

    models = {items[i]["model"] for i in range(501, 505)} | {items[i]["model"] for i in range(521, 525)}
    looks = [r for r in rows("item_looks") if r["model"] in models]
    for i in range(501, 505):
        plug, = (r for r in looks if r["model"] == i)
        assert plug["body"] == 0 and (P / plug["plug"]).is_file()
    for i in range(521, 525):
        parts = [r for r in looks if r["model"] == i]
        assert sorted(p["body"] for p in parts) == items[i]["races"]
        assert all((P / p["part"]).is_file() for p in parts)
    creation_items = {i for r in rows("creation") for i in [*r["parts"], r["left_hand"], r["right_hand"]] if i}
    assert all(items[i].get("price", 0) == 0 for i in creation_items)

    # Execute the package's actual shared quote rule for each base price.
    prices = ''.join(f'{items[r["item"]].get("price", 0)}\n' for r in stock)
    sales = subprocess.check_output(["lua", "-e", """
local rule = dofile("package/profile/rules/sell_price.luau").sell_price
for price in io.lines() do print(rule({}, {price=tonumber(price)}, {})) end
"""], input=prices, cwd=ROOT, text=True).splitlines()
    repair = read("package/profile/items.toml")["repair"]
    assert repair == read("src/profile/m8/items.toml")["repair"]
    smith_rate = combat[203].get("repair_percent", 100)
    ledger = []
    for entry, sale in zip(stock, sales, strict=True):
        item = items[entry["item"]]
        maximum = item.get("durability_max", 0)
        # ISV-140 rounds up only after applying the durability and smith fractions.
        if maximum:
            numerator = item["price"] * (maximum - maximum // 2) * smith_rate
            divisor = maximum * 100 * repair["divisor"]
            fee = (numerator + divisor - 1) // divisor
        else:
            fee = None
        ledger.append(dict(shop=entry["shop"], page=entry["page"], place=entry["place"], item=item["id"],
                           name=names[item["name"]], buy=entry["price"],
                           sell=int(sale) if shops[entry["shop"]]["buys"] else None,
                           durability=maximum, half_repair=fee, icon=item["icon"]))
    assert [r["sell"] for r in ledger] == [3, 6, 6, 6, 6, 9, 9, 9, 9, 8, 6, 8, 6, 3, None]
    assert [r["half_repair"] for r in ledger[5:13]] == [5, 5, 5, 5, 4, 3, 4, 3]
    dressing, hanger = ledger[0], ledger[5]
    purse = 40 - 2 * dressing["buy"] - hanger["buy"] + dressing["sell"] - hanger["half_repair"]
    assert purse == 6
    return ledger


def packed_icon(store, record):
    digest = record["hash"]
    data = subprocess.check_output(["zstd", "-dc", store / "blobs" / digest[:2] / digest])
    assert data[:12] == b"\xabKTX 20\xbb\r\n\x1a\n"
    fmt, _, width, height, _, _, _, levels, compression = struct.unpack_from("<9I", data, 12)
    assert (fmt, width, height, levels, compression) == (43, 32, 32, 1, 0)
    offset, length, _ = struct.unpack_from("<3Q", data, 80)
    return Image.frombytes("RGBA", (width, height), data[offset:offset+length])


def review(ledger, dest, store, channel):
    from review_a1 import font
    manifest = json.loads(subprocess.check_output(["cs-pack", "inspect", store, "--release", channel, "--json"]))
    assets = {r["id"]: r for r in manifest}
    for name in ("shops", "shop_items"):
        assert assets[f"tables/{name}.cstbl"]["role"] == "server"
    dest.mkdir(parents=True, exist_ok=True)
    with (dest/"stock.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(ledger)
    image = Image.new("RGB", (740, 784), "#17282c")
    draw = ImageDraw.Draw(image)
    title, body, small = font(22), font(16), font(14)
    for index, row in enumerate(ledger):
        y = 77 + index*40 + (70 if row["shop"] == 2 else 0)
        if row["place"] == 0:
            draw.text((25, y-64), "Pella Reed · Bellwater Green" if row["shop"] == 1 else "Anet Moss · Dressing counter",
                      fill="#faf0cf", font=title)
            for x, label in ((26, "Slot"), (125, "Item"), (472, "Buy"), (545, "Sell"), (615, "Half repair")):
                draw.text((x, y-26), label, fill="#c7c3a8", font=small)
        draw.line((24,y+37,711,y+37), fill="#384b4d")
        icon = packed_icon(store, assets[row["icon"]])
        image.paste(icon, (76, y), icon)
        for x, value in ((26, row["place"]), (125, row["name"]), (472, row["buy"]), (545, row["sell"]), (615, row["half_repair"])):
            draw.text((x,y+4), str(value) if value is not None else "—", fill="#e3e8df", font=body)
    draw.text((25,749), "Prices in copper. Half repair uses the item at half durability and Lera’s standard rate.",
              fill="#c7c3a8", font=small)
    image.save(dest/"counters.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--store", type=Path, default=ROOT/"out")
    parser.add_argument("--channel", default="review-a7-bellwater")
    args = parser.parse_args()
    ledger = check()
    if args.review:
        review(ledger, args.review, args.store, args.channel)
    print("Bellwater stock: 14 Pella listings, 1 Anet listing, 4 plugs, 16 garment fits and 1 dressing action. "
          "Buy/sell values and all 8 half-worn repair quotes passed.")
