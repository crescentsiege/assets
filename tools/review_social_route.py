"""Capture the charter and ferry recruitment windows with the shipped Crescent rows."""
import argparse
from pathlib import Path

import review_a1 as viewer
import review_a8_windows as ui
from check_exit_scenarios import fixture


def capture(store, channel, dest):
    strings = ui.Samples().strings
    def table(name):
        return ui.rows(ui.P / f"tables/{name}.toml")
    tiers = table("clan_tiers")
    duties = {r["id"]: strings[r["label"]] for r in table("clan_duties")}
    prices = {r["cloak"]: r for r in table("clan_cloak_prices")}
    scene = {}
    title = {}
    slots = {}
    def window(key, layout, caption, slot=None):
        frame = scene[key] = ui.root(layout)
        slots[key] = slot or layout
        title[key] = caption
        return frame

    name = window("creation", "clan_name", "Founding a charter")
    ui.fill(name, Text_Message=strings["clans.create.confirm"].format(cost=24), value="Moon Arch Pilots")
    ui.find(name, "Edit_Clan")["text"] = {"literal": "Moon Arch Pilots"}
    for i, (tier, slot) in enumerate(zip(tiers, ("clan", "charter_standings", "monthly_standings", "national_standings", "clan_alt"))):
        grade = (3, 2, 1, 1, 1)[i]
        label = strings[tier["label"]]
        frame = window(f"tier-{i+1}", "clan_alt" if "alt_page" in tier["features"] else "clan", label, slot)
        ui.fill(frame, Text_ClansName=("Moon Arch Pilots", "Canyon Post")[i%2],
                Text_clan_Duty=duties[1], Text_ClansGrade=strings[tier["grade_text"]].format(grade=grade),
                Text_clan_MemberCount=strings["clans.member_count"].format(count=4, max=tier["member_max"]),
                text_notice=label + " · Muster at the sounding desk.")
        ui.find(frame, f"image_grade{grade-1:02}")["hidden"] = False
        for control, values in (("Grade", [duties[k] for k in (1, 5, 3, 2)]),
                                ("ChrID", ["Tern", "Gannet", "Reed", "Wick"]),
                                ("Level", [18, 16, 12, 7]), ("Job", ["Warrior", "Priest", "Mage", "Rogue"])):
            block = ui.find(frame, f"List_clan_{control}")
            w, _ = ui.size(block)
            block["children"] = [ui.label("", 3, j*26, w-5, 25, str(text), 12) for j, text in enumerate(values)]
    window("cloak-counter", "cloak_list", "Charter cloak counter")
    cloaks = sorted(table("clan_cloaks"), key=lambda r: r["id"])
    for page, slot in enumerate(("cloak_shop", "shop", "showcase")):
        frame = window(f"cloaks-{page+1}", "cloak_shop", f"Cloak catalogue · page {page+1}", slot)
        for j, design in enumerate(cloaks[2*page:2*page+2]):
            i = design["id"]
            row = prices[i]
            swatch = ui.find(frame, f"img_cloak{j}")
            swatch["texture"] = design["texture"] if "texture" in design else f'item/cloaks/{("tide-key","ember-wheel")[i-1]}.ktx2'
            swatch["uv"] = [0, 0, 256, 256]
            ui.fill(frame, **{f"text_name{j}": strings[design["label"]],
                              f"text_price{j}": f'{row["price"]} copper · {row["clan_points"]} points'})
        ui.fill(frame, text_page=f"{page+1} / 3", text_grade=f'Tier {row["min_tier"]} · grade {row["max_grade"]}')
    board = window("crew-board", "party_board", "Sedge Ferry · recruitment")
    data = fixture("T-NQS-18", 10)
    ui.fill(board, text_kind="All", text_zone="Sedge Ferry", text_level="All", string_page="1 / 1",
            text_00="Traveller", text_12="Gannet", text_24=data["SEEKER_MESSAGE"],
            text_01="Crew", text_13="Tern", text_25=data["PARTY_MESSAGE"])
    for key, frame in scene.items():
        plate = ui.node("image", "quay", 0, 0, *ui.SIZE, texture="ui/review/quay.ktx2", uv=[0,0,*ui.SIZE])
        scene[key] = ui.group(key, 0, 0, *ui.SIZE, plate, ui.centre(frame))
    ui.render_populated(store, channel, dest, scene, "crescent.charter-review", "charter-review", slots)
    viewer.sheet(dest/"review.png", "Crescent · charter rolls and ferry recruitment",
                 [(title[k], dest/(k+".png")) for k in scene], 3, (440,330))
    (dest/"REVIEW.md").write_text("# Crescent charter and recruitment review\n\n"
        "Stock viewer at 1024 × 768 over Sedge Ferry. The review overlay supplies sample player names, "
        "members and recruitment messages. Fees, caps, rights, grades and cloak art come from the shipping profile. "
        "The party board starts empty in a fresh realm.\n\n" +
        "\n".join(f"- [{title[k]}]({k}.png)" for k in scene)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, default=ui.ROOT/"out")
    parser.add_argument("--channel", default="asset-check")
    parser.add_argument("--out", type=Path, default=Path("/tmp/cs-review/m10-m11"))
    args = parser.parse_args()
    capture(args.store, args.channel, args.out)
