"""Rehearse the lower-bank journal, drop draws and outfitting from the staged rows."""
from functools import cache
from pathlib import Path
from random import Random
import tomllib
import wave

import numpy as np
from PIL import Image
from quest_givers import giver_templates
from check_budgets import glb, triangle_count
from check_charter import ROOT, read, rows
from check_sedge import reachable


def tables(name):
    return read(f"src/tables/{name}.toml")["row"]


@cache
def triangles(asset):
    mesh = glb(asset)["meshes"][0]
    return sum(triangle_count(glb(asset), p) for p in mesh["primitives"])


def gear_counts(first_upper=1216):
    looks = tables("item_looks")
    base_items = read("package/tables/items.toml")["row"]
    all_items = {r["id"]:r for r in base_items + tables("items")}
    outfits = [r for r in all_items.values() if first_upper <= r["id"] < first_upper+16]
    fits = {(r["model"],r["body"]):r for r in read("package/tables/item_looks.toml")["row"]+looks}
    stats = []
    for item in outfits:
        model = item["model"]
        assert {r["body"] for r in looks if r["model"] == model} == set(item["races"])
        for body in item["races"]:
            src = fits[model,body]["part"]
            base = (Path(src).parent.parent / "base.cschr").as_posix()
            parts = read("package/"+base)["parts"]
            slot = item["slots"][0]
            other_slot = 5-slot
            rest = sum(triangles(v) for k,v in parts.items() if k not in ("upper","lower"))
            number = triangles(src)
            assert 0 < number <= (650 if slot == 2 else 450)
            other = [parts["lower" if slot == 2 else "upper"]]
            for candidate in all_items.values():
                if candidate.get("slots") != [other_slot] or body not in candidate.get("races",range(1,9)):continue
                if not set(candidate.get("classes",range(1,5))).intersection(item["classes"]):continue
                look = fits.get((candidate.get("model"),body))
                if look and "part" in look:other.append(look["part"])
            totals = [rest+number+triangles(half) for half in set(other)]
            assert min(totals)>=1500 and max(totals)<=3000, (src, totals)
            stats.append((src,number,min(totals),max(totals),len(totals)))
    assert len(stats)==64
    return stats


def rehearse(nation, calling):
    random = Random(807)
    levels = {r["level"]:r["experience"] for r in tables("levels")}
    settings = read("package/profile/level.toml")
    assert settings["experience_mode"] == "cumulative" and settings["max"] >= 30
    assert sorted(levels) == list(range(1, settings["max"] + 1))
    assert list(levels.values()) == sorted(set(levels.values()))
    quests = rows("quests")
    steps = sorted(tables("quest_steps"), key=lambda row:(row["quest"],row["step"]))
    loc = rows("quest_locations")
    templates, monsters = rows("npc_templates"), rows("npc_combat")
    items = rows("items")
    zones = {i:read(f"src/zones/{name}.cszsrv") for i,name in [(1,"reach"),(2,"sedge")]}
    seen = reachable(np.asarray(Image.open(ROOT/"src/zones/sedge-walk.png")), (25,49))
    for pin in loc.values():
        if pin.get("zone")==2:
            assert all((int(p["x"]),int(p["z"])) in seen for p in pin["points"])
    assert all(nation in {b["nation"] for b in z["bind"]} for z in zones.values())
    source_tables = rows("drop_tables")
    entries = sorted(tables("drop_entries"), key=lambda d:d["index"])
    stocks = {r["item"]:r for r in tables("shop_items") if r["shop"] in (4,5)}
    earned=xp=purse=0
    pack={};done=set();bought=[];at_purchase=[]
    def level():return min(settings["max"],1+sum(threshold<=xp for threshold in levels.values()))
    def weighted(choices,weight):
        pick=random.randint(1,sum(row[weight] for row in choices))
        for row in choices:
            pick-=row[weight]
            if pick<=0:return row
    def draw(table,creature):
        options=[r for r in entries if r["table"]==table]
        each=source_tables[table]["mode"]=="each"
        for _ in range(source_tables[table]["rolls"]):
            for r in options if each else [weighted(options,"chance")]:
                if each and random.randint(1,1000000)>r["chance"]:continue
                value=r["value"]
                if r["kind"]=="table":
                    draw(value,creature)
                    continue
                if r["kind"]=="produce":
                    options2=[p for p in tables("production") if p["code"]==value and p["nation"] in (0,nation)
                              and p["level_min"]<=templates[creature]["level"]<=p["level_max"]]
                    if not options2:continue
                    value=weighted(options2,"weight")["item"]
                if value:
                    low,high=r["count_min"],r["count_max"]
                    pack[value]=pack.get(value,0)+(low if high<=low else random.randint(low,high))
    def encounter(creature,zone):
        nonlocal xp,purse,earned
        assert any(s["template"]==creature for s in zones[zone]["spawn"])
        npc=monsters[creature];coins=random.randint(npc["money_min"],npc["money_max"])
        xp+=npc["experience"];purse+=coins;earned+=coins
        draw(npc["drop_table"],creature)
    def buy(ids):
        nonlocal purse
        for item in ids:
            row=items[item];price=stocks[item]["price"]
            assert row["level_min"]<=level() and calling in row["classes"] and (1 if nation==1 else 5) in row["races"]
            assert price<=purse
            purse-=price;bought.append(item)
        at_purchase.append(level())
    hand = [[0,1],[3,4],[6],[7]][calling-1]
    weapons=[1200+(nation-1)*8+i for i in hand]
    upper=1216+4*(calling-1)+2*(nation-1)
    itinerary=[1,5,7,9,6,8,10,11,2,3,4,14,15,12,16,17,13,18]
    for q in itinerary:
        quest=quests[q];zone=1 if q in [1,5,6,7,8,9,10,11] else 2
        assert set(quest.get("requires",[]))<=done and quest["level_min"]<=level(),(q,level())
        assert any(s["template"] in giver_templates(quest) for s in zones[1 if q==2 else zone]["spawn"])
        for s in [s for s in steps if s["quest"]==q]:
            assert any(r["template"]==s["npc"] for r in zones[zone]["spawn"])
            for kill in s.get("kills",[]):
                for _ in range(kill["count"]):encounter(kill["templates"][0],zone)
            for need in s.get("needs",[]):
                number=need["item"]
                for _ in range(300):
                    if pack.get(number,0)>=need["count"]:break
                    encounter(loc[need["source"]]["template"],zone)
                assert pack.get(number,0)>=need["count"] and need["consume"]
                pack[number]-=need["count"]
            for reward in s["rewards"]:
                if reward["kind"]=="experience":xp+=reward["count"]
                if reward["kind"]=="money":purse+=reward["count"];earned+=reward["count"]
        done.add(q)
        if zone==2 and not bought and level()>=6:buy(weapons)
        if 12 in done and upper not in bought and level()>=8:buy([upper,upper+1])
    assert len(done)==18 and bought==[*weapons,upper,upper+1]
    assert level()==10 and at_purchase==[6,8]
    used=set()
    for number in bought:
        piece=items[number]
        assert not used.intersection(piece["slots"]+piece.get("blocks",[]))
        used.update(piece["slots"]+piece.get("blocks",[]))
    return nation,calling,xp,level(),earned,purse,at_purchase,bought


def check():
    stats=gear_counts()
    shops=rows("shops")
    stock=tables("shop_items")
    events={e["id"]:e for e in read("src/events/sedge.csevt")["event"]}
    menu=rows("npc_menus")[216]["choices"]
    assert any(c["action"]=="shop" and c["arg"]==4 for c in menu)
    gate, = [events[c["arg"]] for c in menu if c["action"]=="event"]
    assert gate["when"] == [{"op":"quest","quest":12,"status":["done"]}]
    assert gate["do"] == [{"op":"open","window":"shop","arg":5}]
    assert events[gate["else"]]["do"][0]["op"]=="say"
    for shop in (4,5):
        assert {r["place"] for r in stock if r["shop"]==shop}==set(range(shops[shop]["page_size"]))
    for zone,name in [(1,"reach"),(2,"sedge")]:
        chart=rows("quest_maps")[zone]
        terrain = read(f"package/terrain/{name}.terrain.toml")
        side = (terrain["samples_per_side"]-1)*terrain["cell_size"]
        assert chart["zones"]==[zone] and chart["area"]==[0,0,side,side]
        with Image.open((ROOT/"package"/chart["image"]).with_suffix(".png")) as image:assert image.size==(512,512)
    strings=read("src/profile/a5/strings/en/lower-banks.toml")
    for quest in (q for q in tables("quests") if 5<=q["id"]<=18):
        assert isinstance(quest["giver"],list) and quest["repeat"]=="once"
        assert all(quest[k] in strings for k in ("title","summary","description"))
        assert rows("quest_locations")[quest["location"]]["template"] in giver_templates(quest)
        for step in (s for s in tables("quest_steps") if s["quest"]==quest["id"]):
            assert all(step[k] in strings for k in ("text_offer","text_active","text_ready","text_done"))
            assert rows("quest_locations")[step["location"]]["template"]==step["npc"]
    for nation in (1,2):
        for calling in range(1,5):rehearse(nation,calling)
    new=[r for r in tables("items") if 1200<=r["id"]<=1231]
    assert len(new)==32 and len({r["icon"] for r in new})==32
    for r in new:
        with Image.open((ROOT/"package"/r["icon"]).with_suffix(".png")) as im:assert im.size==(32,32)
    arms=[r for r in tables("item_looks") if 1200<=r["model"]<1216]
    meshes=set()
    for r in arms:
        plug=read("package/"+r["plug"]);meshes.add(plug["mesh"])
        assert plug["joint"]==("hand_l" if rows("items")[r["model"]]["slots"]==[1] else "hand_r")
        if rows("items")[r["model"]]["kind"] not in (2,5):assert plug["trail"]["point_b"]>plug["trail"]["point_a"]
    assert len(arms)==16 and len(meshes)==14
    with wave.open(str(ROOT/"package/sound/ambience/lower-banks/south-bank-rushes.wav")) as wav:
        assert (wav.getnchannels(), wav.getframerate(), wav.getnframes())==(2,48000,24*48000)
    print(f"Lower banks: 18 quests including 14 additions, eight outfitted rehearsal routes, {len(stats)} fits and {len(meshes)} arm meshes.")


if __name__=="__main__":check()
