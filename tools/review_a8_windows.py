"""Render populated A8 windows at one logical pixel per screen pixel with the stock viewer."""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "package"
sys.path.insert(0, str(ROOT / "src/ui"))
from layouts import GOLD, group, img, label, node, serialize

SIZE = (1024, 768)
CAMERA = """zone="zones/sedge.cszone"
zone_row=2
time_of_day=36000
weather={preset=1,percent=0}
[viewport]
width=1024
height=768
[camera]
position=[37,6.2120707098,61]
look_at=[31,5.0407061964,52]
up=[0,1,0]
vertical_fov_deg=58
near=0.05
far=450
"""
READERS = ("helper","help","command_list","notice","symbol_preview","stall_board","familiar_state","sale_board","end_screen")
SERVICES = ("trade","shop","loot","item_service","familiar_service","item_info","tooltip")


def read(path):
    return tomllib.loads(path.read_text())


def rows(path):
    return read(path)["row"]


def root(key):
    return read(P/"ui/layouts"/(key+".cslayout"))["root"]


def descendants(tree):
    yield tree
    for child in tree.get("children", []):
        yield from descendants(child)


def find(tree, key):
    matches = [n for n in descendants(tree) if n["id"] == key]
    if len(matches) != 1:
        raise ValueError(f"{tree['id']} / {key} has {len(matches)} matches")
    return matches[0]


def size(tree):
    x,y,r,b = tree["rect"]
    return r-x,b-y


def place(tree,x,y):
    w,h = size(tree)
    tree["rect"] = [x,y,x+w,y+h]
    return tree


def centre(tree):
    w,h = size(tree)
    return place(tree,(1024-w)//2,(768-h)//2)


def fill(tree, **values):
    for key,value in values.items():
        target = find(tree,key)
        assert target["kind"] == "text"
        target["text"] = {"literal":str(value)}


class Samples:
    def __init__(self):
        self.strings = {}
        for path in sorted((ROOT/"src/profile").glob("*/strings/en/*.toml")) + sorted((P/"strings/en").glob("*.toml")):
            self.strings.update(read(path))
        self.items = {row["id"]:row for row in rows(P/"tables/items.toml")}
        self.stock = [r for r in rows(P/"tables/shop_items.toml") if r["shop"]==1 and r["page"]==0]

    def icon(self,tree,slot,number):
        area = find(tree,slot)
        assert area["kind"] == "area"
        w,h = size(area)
        side = min(32,w-4,h-4)
        area.setdefault("children",[]).append(node("image","", (w-side)//2,(h-side)//2,side,side,
                texture=self.items[number]["icon"],uv=[0,0,32,32]))

    def merchant(self):
        tree = root("shop")
        for row in self.stock:
            self.icon(tree,f"a_slot_{row['place']}",row["item"])
        for i,(number,count) in enumerate(((400,4),(501,1),(530,2))):
            self.icon(tree,f"bag_{i}",number)
            if count > 1:
                fill(tree,**{f"s_count_{24+i}":count})
        fill(tree,string_item_name="64 copper",text_weight="Pack weight   15 / 60",string_page="1 / 1")
        return tree

    def journal(self):
        tree = root("helper")
        quests = {r['id']:r for r in rows(ROOT/'src/tables/quests.toml')}
        titles = [self.strings[quests[i]["title"]] for i in (2,3,4)]
        heading = next(r for r in rows(ROOT/"src/tables/quest_headings.toml") if r["id"]==quests[2]["heading"])
        # The viewer opens empty tree/list controls. Attach their server-fed rows to the review copy.
        branch = find(tree,"tree_list")
        entries = [self.strings[heading["title"]], *titles]
        branch["children"] = [
            node("tree_node",f"entry_{i}",0,i*31,540,31,[
                label("",0,0,525,31,text if i==0 else "    "+text,16 if i==0 else 14,
                      "title" if i==0 else "ui",GOLD if i==0 else 0xfff2ecdb)])
            for i,text in enumerate(entries)]
        fill(tree,txt_quest_count=f"{len(titles)} contracts in this chapter")
        return tree

    def handbook(self):
        tree = root("help")
        page = rows(ROOT/"src/tables/help_pages.toml")[0]
        fill(tree,txt_title=self.strings[page["title"]],area_body=self.strings[page["body"]].replace("|","\n\n"))
        return tree

    def commands(self):
        tree = root("command_list")
        cmd = read(ROOT/"src/profile/a8/hud.toml")["cmd"]
        for key, labels in [("list_categories",[self.strings[r["text"]] for r in cmd["categories"]]),
                            ("list_commands",[self.strings[r["word"]] for r in cmd["list"] if r["category"]==0])]:
            target = find(tree,key)
            w,_ = size(target)
            target["children"] = [img("row.selected",0,0,w,31)] if key=="list_categories" else []
            target["children"] += [label("",7,i*34,w-14,30,text,14) for i,text in enumerate(labels)]
        return tree

    def familiar(self):
        frame,page = root("familiar"),root("familiar_state")
        position = read(ROOT/"src/profile/m13/ui/companions.toml")["fam"]["window"]["page_offset"]
        frame["children"].append(place(page,*position))
        find(frame,"btn_state")["hidden"] = True
        find(frame,"btn_state_active")["hidden"] = False
        kind = rows(ROOT/"src/tables/companion_kinds.toml")[0]
        stats = next(r for r in rows(P/"tables/npc_combat.toml") if r["id"]==kind["template"])
        fill(page,txt_name="Wick",txt_level=1,txt_attack=stats["attack"],txt_defence=stats["defence"])
        for key,current,maximum in [("hp",28,stats["hp_max"]),("mp",14,stats["mp_max"]),("satiety",10000,10000),("progress",35,100)]:
            bar = find(page,"bar_"+key)
            w,h = size(bar)
            bar["kind"]="window"
            bar.pop("direction")
            fg = bar["children"][1]
            fg["rect"]=[0,0,round(w*current/maximum),h]
            fill(page,**{"txt_"+key:f"{current:,} / {maximum:,}"})
        return frame

    def tooltip(self,quote):
        tree = root("item_info")
        number = quote["item"]
        item = self.items[number]
        config = read(P/"profile/ui/items.toml")["tooltip"]
        entries = []
        for row in config["lines"]:
            context = dict(item,name=self.strings[item["name"]],buy_price=quote["price"])
            when = row.get("when","")
            if when.endswith(" > 0") and not item.get(when.split()[0],0):
                continue
            if when == "description != null":
                if not item.get("description"):
                    continue
                context["description"] = self.strings[item["description"]]
            text = row["text"].format(**context)
            for line in text.split("|") if row.get("split") else [text]:
                entries.append((line,row.get("style","body"),row.get("align","centre")))
        # IWN-053 sizes the frame from used lines, title metrics and profile padding.
        styles = config["styles"]
        face = P/"fonts/notosans/regular.ttf"
        title_font = ImageFont.truetype(str(face), round(styles["title"]["size"]*96/72))
        width = math.ceil(max(title_font.getlength(line) for line,_,_ in entries))+config.get("pad_width",42)
        y = 8
        for i,(line,sty,align) in enumerate(entries):
            target = find(tree,f"string_{i}")
            style = styles[sty]
            ascent,descent = ImageFont.truetype(str(face), round(style["size"]*96/72)).getmetrics()
            h=ascent+descent
            target.update(hidden=False,rect=[8,y,width-8,y+h],align=align,
                          font={"role":"ui","size":style["size"],"bold":style["bold"]},
                          text={"literal":line if align=="centre" else "  "+line})
            y += h+2
        height = y-2+config.get("pad_bottom",9)
        tree["rect"] = find(tree,"mins")["rect"] = [0,0,width,height]
        return tree

    def compose(self):
        scene = {"helper":self.journal(),"help":self.handbook(),"command_list":self.commands(),
                 "familiar_state":self.familiar(),"shop":self.merchant()}
        notice, event = (ROOT/"src/profile/a8/realm/notice.txt").read_text().strip().split("\n#\n")
        scene["notice"]=root("notice")
        fill(scene["notice"],txt_notice=notice,txt_event=event)
        symbol = scene["symbol_preview"] = root("symbol_preview")
        find(symbol,"area_crest").setdefault("children",[]).append(img("emblem.lunar",98,61,132,132))
        stall = scene["stall_board"] = root("stall_board")
        for index,number in enumerate((501,502,530,702)):
            self.icon(stall,f"good_{index}",number)
        board = scene["sale_board"] = root("sale_board")
        for index,(trader,number,price) in enumerate((("Pella Reed",530,4),("Lera Flint",501,18),("Oris Till",702,3))):
            for col,value in enumerate((trader,self.strings[self.items[number]["name"]],f"{price} copper")):
                fill(board,**{f"text_{6*col+index:02}":value})
        fill(board,string_page="1 / 1")
        trade = scene["trade"] = root("trade")
        fill(trade,text_id_my="Pella Reed",text_id_other="Lera Flint",string_money_my="4 copper",
             string_money_other="2 copper",string_money_inv="60 copper",s_count_44="2")
        for slot,number in (("trade_own_0",501),("trade_partner_0",530),("bag_0",400)):
            self.icon(trade,slot,number)
        loot = scene["loot"] = root("loot")
        for i,number in enumerate((400,530)):
            self.icon(loot,f"loot_{i}",number)
        fill(loot,s_count_0=2,text_money="6 copper")
        for key,slot,number,prompt in [("item_service","target_0",501,"Preview the temper before paying."),
                                       ("familiar_service","egg",700,"Choose a name for the hatchling.")]:
            tree = scene[key] = root(key)
            self.icon(tree,slot,number)
            self.icon(tree,"a_slot_0",702 if key=="familiar_service" else 400)
            fill(tree,text_gold="64 copper",text_prompt=prompt)
            if key=="item_service":
                self.icon(tree,"ferrule_0",530)
            else:
                find(tree,"edit_name")["text"]={"literal":"Wick"}
        scene["end_screen"] = root("end_screen")
        out={}
        for key,window in scene.items():
            plate = node("image","quay",0,0,*SIZE,texture="ui/review/quay.ktx2",uv=[0,0,*SIZE])
            if key=="stall_board":
                place(window,392,260)
            else:
                centre(window)
            out[key]=group(key,0,0,*SIZE,plate,window)
        for key,number in (("item_info",501),("tooltip",400)):
            quote=next(r for r in self.stock if r["item"]==number)
            shop=centre(self.merchant())
            target=find(shop,f"a_slot_{quote['place']}")
            x=shop["rect"][0]+target["rect"][0]+24
            y=shop["rect"][1]+target["rect"][1]+24
            tip=self.tooltip(quote)
            w,h=size(tip)
            left=x+26 if x+26+w<1024 else x-w
            out[key]=group(key,0,0,*SIZE,out["shop"]["children"][0],shop,place(tip,left,y-h),
                           img("cursor.normal",x-2,y-2,21,21))
        return out


def contact(keys,dest,output):
    # Fixed ratio across every thumbnail. Each individual PNG retains native scale.
    width,height = 384,288
    sheet = Image.new("RGB",(width*3,(height+32)*math.ceil(len(keys)/3)),"#1a282c")
    pen=ImageDraw.Draw(sheet)
    font=ImageFont.truetype(str(P/"fonts/notosans/regular.ttf"),15)
    names={"helper":"Traveller’s journal","help":"Counter handbook","item_info":"Weapon tooltip","tooltip":"Supply tooltip",
           "stall_board":"Projected stall wares","familiar_state":"Familiar condition","shop":"Merchant counter",
           "loot":"Ground bundle","trade":"Exchange","symbol_preview":"Charter seal","end_screen":"Departure"}
    for i,key in enumerate(keys):
        x,y=i%3*width,i//3*(height+32)
        with Image.open(dest/(key+".png")) as frame:
            assert frame.size==SIZE
            sheet.paste(frame.resize((width,height),Image.Resampling.LANCZOS),(x,y))
        pen.text((x+10,y+height+4),names.get(key,key.replace("_"," ").capitalize()),font=font,fill="#edd9b2")
    sheet.save(output)


def render_populated(store,channel,dest,windows,package_name,review_channel,slots=None):
    slots = slots or {}
    store,dest=store.resolve(),dest.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="crescent-windows-") as tmp:
        work=Path(tmp)
        source=work/"source"
        layout_dir=source/"ui/layouts"
        layout_dir.mkdir(parents=True)
        backdrop=source/"ui/review/quay.png"
        backdrop.parent.mkdir()
        camera=work/"camera.toml"
        camera.write_text(CAMERA)
        subprocess.run(["cs-viewer",store,"--channel",channel,"--unsigned","--capture",camera,"--out",backdrop],check=True)
        (source/"package.toml").write_text(f'name="{package_name}"\n' 'version="0.1.0"\ndepends={"crescent.base"="=0.1.0"}\n[textures]\n"ui/**/*.png"={encode="rgba8",mips=false}\n')
        for key,tree in windows.items():
            (layout_dir/(slots.get(key,key)+".cslayout")).write_text(serialize(tree))
        # Pin the overlay to the same base manifest used by the supplied world release.
        base=(store/"packages/crescent.base/0.1.0.manifest").read_text().strip()
        release=json.loads(subprocess.check_output(["zstd","-dc",store/"channels"/(channel+".release")]))
        if not any(r["name"]=="crescent.base" and r["manifest_hash"]==base for r in release["packages"]):
            raise ValueError("The base release and current crescent.base manifest differ")
        subprocess.run(["cs-pack","build",source,"--profile",P,"--out",store],check=True)
        now=datetime.now(timezone.utc)
        subprocess.run(["cs-pack","release","--out",store,"--realm","crescent-dev","--channel",review_channel,
                        "--number",str(int(now.timestamp())),"--created",now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "--package","crescent.base@0.1.0","--package",package_name+"@0.1.0"],check=True)
        with (dest/"viewer.log").open("w") as log:
            subprocess.run(["cs-viewer","--render-layouts",store,"--channel",review_channel,"--out",work/"frames",
                            "--viewport","1024x768","--ui-scale","1"],stdout=log,stderr=subprocess.STDOUT,check=True)
        for key in windows:
            shutil.copyfile(work/"frames/ui/layouts"/(slots.get(key,key)+".cslayout.png"),dest/(key+".png"))


def capture(store,channel,dest):
    render_populated(store,channel,dest,Samples().compose(),"crescent.a8-windows","a8-window-review")
    contact(READERS,dest,dest/"reader-windows.png")
    contact(SERVICES,dest,dest/"service-windows.png")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store",type=Path,default=ROOT/"out")
    parser.add_argument("--channel",required=True)
    parser.add_argument("--out",type=Path,default=Path("/tmp/cs-review/a8/populated"))
    args=parser.parse_args()
    capture(args.store,args.channel,args.out)
