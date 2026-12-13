"""Rehearse the launch merchants, drops and ground pick from the package tables."""
import argparse
import csv
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw

from check_bellwater_stock import packed_icon
from check_launch import ROOT, data, draw, index, read
from check_reach import collision_mesh, crossings, ground
from review_a1 import font

COUNTERS = {
    "warrior": (3,4,5,6,7), "rogue": (8,9,10,11), "priest": (12,13),
}
OWNERS = {1:201,2:204,3:214,4:216,5:216,6:218,7:218,8:221,9:221,10:232,11:232,12:242,13:242,14:244,15:244,16:247,17:247}


def save(path, header, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(header.split(","))
        writer.writerows(rows)


def stock_ledger():
    menus=index("npc_menus")
    shops=index("shops")
    npcs, combat = index("npc_templates"),index("npc_combat")
    items=index("items")
    zones = {s["template"]: zone.stem for zone in sorted((ROOT/"package/zones").glob("*.cszsrv"))
             for s in read(zone).get("spawn",[])}
    strings = {key: text for p in (ROOT/"package/strings/en").glob("*.toml") for key,text in read(p).items()}
    sedge = {e["id"]: e for e in read(ROOT/"src/events/sedge.csevt")["event"]}
    groups=defaultdict(list)
    for cell in data("shop_items"):
        shop=cell["shop"]
        groups[shop].append(cell)
    assert set(groups)==set(shops)==set(OWNERS)
    result=[]
    for shop, cells in sorted(groups.items()):
        owner=OWNERS[shop]
        counter=combat[owner]
        if counter.get("shop")!=shop:
            choices=menus[counter["menu"]]["choices"]
            if shop==5:
                gate,= [sedge[c["arg"]] for c in choices if c["action"]=="event"]
                assert gate["when"]==[{"op":"quest","quest":12,"status":["done"]}]
                assert {"op":"open","window":"shop","arg":shop} in gate["do"]
            else:
                assert any(c["action"]=="shop" and c["arg"]==shop for c in choices)
        ordered=sorted(cells,key=lambda c:(c["page"],c["place"]))
        if shop == 3:
            assert [cell["item"] for cell in ordered] == [700, 702, 703, 705, 707, 708, 710]
        else:
            assert len(ordered) == {1: 14, 2: 1}.get(shop, 16)
        assert [c["place"] for c in ordered]==list(range(len(cells)))
        for cell in ordered:
            item=items[cell["item"]]
            assert cell["page"]<shops[shop]["pages"] and cell["place"]<shops[shop]["page_size"]
            assert shops[shop]["currency"]==0
            result.append((shop,cell["page"],cell["place"],owner,strings[npcs[owner]["name"]],zones[owner],
                           cell["item"],strings[item["name"]],cell["price"],item.get("price",0),
                           item.get("durability_max",0),item["icon"]))
    for action,ids in (("storage",(206,251,254)),("repair",(203,252,255))):
        for owner in ids:
            assert owner in zones and any(c["action"]==action for c in menus[combat[owner]["menu"]]["choices"])
    # Exercise the exported package rule once across every listing.
    program='local s=dofile("package/profile/rules/sell_price.luau").sell_price; for p in io.lines() do print(s({}, {price=tonumber(p)}, {})) end'
    sale=list(map(int,subprocess.check_output(["lua","-e",program],cwd=ROOT,
                 input="".join(f"{r[9]}\n" for r in result),text=True).splitlines()))
    divisor=read(ROOT/"package/profile/items.toml")["repair"]["divisor"]
    for i,row in enumerate(result):
        maximum=row[10]
        repair=(row[9]*(maximum-maximum//2)+divisor*maximum-1)//(divisor*maximum) if maximum else None
        result[i]=(*row, sale[i] if shops[row[0]]["buys"] else None,repair)
    return result


def loot_ledger():
    npcs,combat,items=index("npc_templates"),index("npc_combat"),index("items")
    assert npcs.keys()==combat.keys()
    ledger=[]
    for number,npc in sorted(npcs.items()):
        c=combat[number]
        bag=Counter()
        if npc["kind"]=="monster":
            group=c["drop_table"]
            for nation in (1,2):
                rng=Random(number*10+nation)
                for _ in range(256):
                    draw(group,number,nation,rng,bag)
            assert bag and bag.keys()<=items.keys() and c["money_min"]<=c["money_max"]
        else:
            group=None
            assert not c.get("drop_table") and not c.get("money_min") and not c.get("money_max")
        ledger.append((number,npc["kind"],npc.get("level",1),group,c.get("money_min",0),c.get("money_max",0),
                       " ".join(f"{i}×{n}" for i,n in sorted(bag.items()))))
    regional = {r["id"] for r in read(ROOT/"src/homelands/wildlife.toml")["animal"]}
    stocked = {row[0] for row in ledger if row[3] is not None}
    starter = set(range(301, 309))
    road = {first + offset for first in (331, 340, 350, 360, 370) for offset in range(3)}
    assert regional | starter | road | {390} <= stocked
    assert combat[390]["drop_table"] == 390 and any(
        row["table"] == 390 and row["value"] == 1140 for row in data("drop_entries")
    )
    return ledger


def bundle_picks():
    config=read(ROOT/"package/profile/items.toml")["ground"]
    faces=collision_mesh(ROOT/"package"/config["model"])*config["model_scale"]
    result=[]
    # Sample two walkable Bellwater surfaces with different grades.
    walk=np.array(Image.open(ROOT/"src/zones/reach-walk.png"))
    for kind,low,high in (("flat",0,.015),("bank",.18,.60)):
        matched=False
        for iz,ix in zip(*np.where(walk>0)):
            x,z=float(ix)+.5,float(iz)+.5
            if x<2 or z<2 or x>125 or z>125:continue
            grade=float(np.hypot(ground(x+.5,z)-ground(x-.5,z),ground(x,z+.5)-ground(x,z-.5)))
            if not low<=grade<=high:continue
            for corpse in (False,True):
                xx=x+.6*config["model_offset"] if corpse else x
                pos=np.array([xx,ground(xx,z),z])
                posed=faces+pos
                centre=(posed.min(axis=(0,1))+posed.max(axis=(0,1)))/2
                assert crossings(centre+[0,2,0],np.array([0,-3,0]),posed)
                assert not crossings(centre+[3,2,0],np.array([0,-3,0]),posed)
                result.append((kind,round(grade,3),corpse,*pos.round(3),True,False))
            matched=True
            break
        assert matched,kind
    return result


def review(store,channel,stock,loot,picks):
    root=Path("/tmp/cs-review")
    manifest=json.loads(subprocess.check_output(["cs-pack","inspect",store,"--release",channel,"--json"]))
    assets={r["id"]:r for r in manifest}
    for role,counters in COUNTERS.items():
        selected=[r for r in stock if r[0] in counters]
        dest=root/("a7-"+role)
        save(dest/"merchants.csv","shop,page,place,template,counter,zone,item,name,buy,base,durability,icon,sell,half_repair",selected)
        sheet=Image.new("RGB",(len(counters)*278,676),"#1d2b31")
        pen=ImageDraw.Draw(sheet)
        for i,number in enumerate(counters):
            entries=[r for r in selected if r[0]==number]
            x=i*278+8
            pen.text((x,8),entries[0][4],font=font(18),fill="#ebdbb8")
            pen.text((x,34),f"Shop {number} · price in copper",font=font(15),fill="#bdd2ce")
            for j,r in enumerate(entries):
                y=65+j*37
                icon=packed_icon(store,assets[r[11]])
                sheet.paste(icon,(x,y),icon)
                pen.text((x+38,y+6),r[7],font=font(13),fill="#e9eadb")
                pen.text((x+260,y+6),str(r[8]),font=font(14),fill="#ebd18c",anchor="ra")
        sheet.save(dest/"merchants.png")
    save(root/"a7-mage"/"drops.csv","template,kind,level,drop_table,min_copper,max_copper,seeded_yields",loot)
    save(root/"a7-mage"/"bundle-picks.csv","surface,grade,corpse,x,y,z,hull_hit,off_hull_hit",picks)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--channel")
    cli.add_argument("--store",type=Path,default=ROOT/"out")
    args=cli.parse_args()
    stock,loot,picks=stock_ledger(),loot_ledger(),bundle_picks()
    if args.channel:review(args.store,args.channel,stock,loot,picks)
    print(f"{len(stock)} stock cells, three bankers, three smiths, {len(loot)} loot policies and {len(picks)} ground pick cases passed.")
