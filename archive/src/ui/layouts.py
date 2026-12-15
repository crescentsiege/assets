"""Author the Bellwater layout trees in logical pixels. Screen art stays independent of live player data."""
from pathlib import Path
import json
import sys
import tomllib
from night_brass import ROOT,regions

R=regions()
GOLD=0xffffd68b;WHITE=0xfffffbee;MUTED=0xffbdd4df
def node(kind,id,x,y,w,h,children=(),**kwargs):
    result=dict(kind=kind,id=id,rect=[x,y,x+w,y+h],**kwargs)
    if children:result["children"]=list(children)
    return result
def group(id,x,y,w,h,*children,**kw):return node("window",id,x,y,w,h,children,**kw)
def img(sprite,x,y,w=None,h=None,role=0,id=""):
    uv=R[sprite]
    return node("image",id,x,y,w if w is not None else uv[2]-uv[0],h if h is not None else uv[3]-uv[1],role=role,texture="ui/skin/night-brass.ktx2",uv=list(uv))
def label(id,x,y,w,h,text,size=12,role="ui",color=WHITE,align="left"):
    return node("text",id,x,y,w,h,font={"role":role,"size":size},text={"literal":text},colour=color,align=align,valign="middle",single_line=True)
def control(id,x,y,w,h,text,kind="button",toggle=False,*,caption_size=11):
    children=[img(kind+"."+s,0,0,w,h,i) for i,s in enumerate(("normal","pressed","hover","disabled"))]
    if text:children.append(label("label",1,0,w-2,h,text,caption_size,color=0xff352110 if kind=="primary" else WHITE,align="centre"))
    return node("button",id,x,y,w,h,children,mode="toggle" if toggle else "push")
def window_button(id,x,y,w,h,text,kind="button",toggle=False):
    return control(id,x,y,w,h,text,kind,toggle,caption_size=14)

def window_heading(title,width):
    return label("heading",48,11,width-96,33,title,20,"title",GOLD)

def window_label(id,x,y,w,h,text="",**kwargs):
    return label(id,x,y,w,h,text,14,**kwargs)

def entry(id,x,y,w,password=False):
    return node("entry",id,x,y,w,37,[img("entry.normal",0,0,w,37),label("value",9,1,w-18,35,"")],
                password=password,max_bytes=128 if password else 32,font={"role":"ui","size":12})
FRAME_BORDER = 13
TITLE_INSET = 48

def sliced(sprite,w,h,border):
    # Keep engraved corners and the narrow edges of recessed surfaces at native scale.
    l,t,r,b=R[sprite]
    xx=[0,border,w-border,w];yy=[0,border,h-border,h]
    uu=[l,l+border,r-border,r];vv=[t,t+border,b-border,b]
    tiles=[]
    for j in range(3):
        for i in range(3):
            tiles.append(node("image","",xx[i],yy[j],xx[i+1]-xx[i],yy[j+1]-yy[j],
                        texture="ui/skin/night-brass.ktx2",uv=[uu[i],vv[j],uu[i+1],vv[j+1]]))
    return tiles
def panel(id,x,y,w,h,header_height=0):
    large = min(w,h) >= 180 and w >= 300
    tiles = sliced("folio", w, h, 44) if large else sliced("panel", w, h, FRAME_BORDER)
    if header_height and large:
        tiles.append(img("separator", 28, FRAME_BORDER+header_height-4, w-56, 7))
    elif header_height > 26:
        tiles.append(img("header_band", FRAME_BORDER, FRAME_BORDER, w-2*FRAME_BORDER, header_height))
    return group(id,x,y,w,h,*tiles)
def inset(x,y,w,h):
    return group("",x,y,w,h,*sliced("inset",w,h,3))
def background():return node("image","bellwater",0,0,1024,768,texture="ui/skin/bellwater.ktx2",uv=[0,0,1024,768])
def framed(title):
    return [background(),panel("frame",92,51,840,666),label("title",92+TITLE_INSET,74,840-2*TITLE_INSET,59,title,29,"title",GOLD),img("separator",125,141,772,7)]
def login(width=1024):
    height = width * 9 // 16
    panel_x = 218 if width == 1024 else 579
    fields=[panel("frame",0,0,396,510),img("emblem.lunar",25,19,47,47),
            label("",86,22,285,41,"Crescent Siege",24,"title",GOLD),img("separator",29,81,336,7),
            label("",30,100,330,40,"Enter Bellwater",20,"title"),
            label("",31,165,335,24,"Account",11,color=MUTED),entry("account",29,195,338),
            label("",31,247,335,24,"Password",11,color=MUTED),entry("password",29,277,338,True),
            control("submit",29,337,338,46,"Sign in","primary",caption_size=15),
            control("register",29,397,162,35,"Create account"),control("homepage",204,397,163,35,"Website"),
            control("options",29,446,162,35,"Settings"),control("quit",204,446,163,35,"Quit")]
    for f in fields:
        if f["id"]=="account":f["max_bytes"]=20
    hidden=[group("world_list",580,121,396,510,panel("",0,0,396,510,69),label("group_1",TITLE_INSET,24,300,42,"Bellwater",19,"title"),
                  control("connect",26,408,340,39,"Connect"),hidden=True)]
    dispatches = [panel("", 0, 0, 360, 376, 48), window_heading("Nation dispatches", 360)]
    for nation, emblem in enumerate(("lunar", "solar"), 1):
        y = 73 + (nation - 1) * 146
        dispatches.extend([
            img("emblem." + emblem, 24, y, 32, 32),
            window_label(f"king_{nation}", 66, y, 266, 32, color=GOLD),
            inset(23, y + 40, 314, 82),
            dict(window_label(f"text_{nation}", 35, y + 49, 290, 64), single_line=False, valign="top"),
        ])
    hidden.append(group("introduction", 543, 151, 360, 376, *dispatches, hidden=True))
    for k in range(1,4):
        contents=[panel("",0,0,480,410),inset(23,60,434,65+k*58)]
        for i in range(1,k+1):
            contents += [label(f"title_{i}",TITLE_INSET,20+i*58,384,24,""),label(f"body_{i}",TITLE_INSET,46+i*58,384,28,"")]
        hidden.append(group(f"notice_{k}",260,160,480,410,*contents,control("close",151,351,180,35,"Close"),hidden=True))
    for field in fields:
        x, y, right, bottom = field["rect"]
        field["rect"] = [panel_x + x, 121 + y, panel_x + right, 121 + bottom]
    account = group("panel_account", 0, 0, 1024, 768,
                    *([label("",48,595,495,52,"Bellwater Reach",31,"title",WHITE),
                       label("",50,653,477,29,"The road through the western marshes",13,color=WHITE)]
                      if width > 1024 else []), *fields)
    # The artwork and the interactive groups are siblings. Image children cannot receive mouse input.
    # LAY-041 picks a canvas wide enough to crop at intermediate widths. Taller windows see the
    # lower bank of the same painting below the 16:9 landscape.
    landscape = node("image", "landscape", 0, 0, width, height,
                     texture="ui/skin/bellwater.ktx2", uv=[0, 64, 1024, 640])
    # Continue the reed bed at the landscape scale before extending its foot.
    depth = width // 8
    reeds = node("image", "reeds", 0, height, width, depth,
                 texture="ui/skin/bellwater.ktx2", uv=[0, 640, 1024, 768])
    bank = node("image", "lower_bank", 0, height+depth, width, 16384-height-depth,
                texture="ui/skin/bellwater.ktx2", uv=[0, 767, 1024, 768])
    return group("login", 0, 0, width, 16384, landscape, reeds, bank, account, *hidden,
                 label("account_status", panel_x, 641, 390, 27, ""))
CREATION_BASE = {"strength": 8, "agility": 7, "intellect": 5, "spirit": 6}
CREATION_POINTS = 6

def creation(solar=False):
    # GST-116 slides these three groups independently relative to the actual viewport.
    race=[panel("frame",0,0,302,614,66),
          label("heading",TITLE_INSET,14,245,45,"Create a traveller",20,"title",GOLD),
          label("",17,76,268,28,"Ancestry",15,"title")]
    for nation, ancestry in enumerate(("Elf", "Beastfolk")):
        for i,name in enumerate(("Human woman", "Human man", ancestry+" woman", ancestry+" man")):
            button = control(f"race_{i+1+4*nation}",17,111+i*41,267,34,name,"tab",True)
            button["hidden"] = nation != int(solar)
            race.append(button)
    race += [dict(label("description",17,293,268,164,"Solar Dominion" if solar else "Lunar Accord",14,color=GOLD),
                  single_line=False,valign="top"),
              control("create",17,485,267,44,"Create character","primary",caption_size=14),control("cancel",17,544,267,34,"Back")]
    cls=[label("heading",TITLE_INSET-17,0,246,39,"Calling",18,"title",GOLD)]
    for i,name in enumerate(("Warrior","Rogue","Mage","Priest")):
        cls.append(control(f"class_{i+1}",(i%2)*136,50+(i//2)*40,126,33,name,"tab",True))
        cls.append(dict(img("slot.disabled",(i%2)*136,50+(i//2)*40,126,33,id=f"class_{i+1}_off"),hidden=True))
    cls += [label("",0,152,266,30,"Attributes",15,"title"),
            label("",0,185,166,24,"Unspent points",11,color=GOLD),
            label("points",184,185,62,24,"",13,color=GOLD,align="right"),
            label("",86,217,45,21,"Base",10,color=MUTED,align="centre"),
            label("",130,217,47,21,"Total",10,color=MUTED,align="centre")]
    for i,(key,base) in enumerate(CREATION_BASE.items()):
        y=243+i*41
        cls += [node("area",f"stat_{key}_area",0,y,175,28,area_kind=0),
                label(f"stat_{key}_plain",0,y,88,28,key.title(),11),
                dict(label(f"stat_{key}_favoured",0,y,88,28,key.title(),11,"title",GOLD),hidden=True),
                label("base_"+key,88,y,41,28,str(base),11,color=MUTED,align="centre"),
                label("stat_"+key,133,y,40,28,"",12,align="centre"),
                control("stat_"+key+"_down",181,y,29,27,"−"),control("stat_"+key+"_up",219,y,29,27,"+")]
    for i,what in enumerate(("face","hair")):
        y=433+i*41;cls += [label("",0,y,118,28,what.title()),control(what+"_prev",168,y,34,27,"‹"),control(what+"_next",214,y,34,27,"›")]
    for item in cls:
        x,y,r,b = item["rect"]
        item["rect"] = [x+17,y+16,r+17,b+16]
    classes = group("classes",672,76,302,614,panel("frame",0,0,302,614,64),
                    inset(10,63,282,93),*cls)
    name = group("name",370,650,284,79,panel("frame",0,0,284,79),
                 label("",15,6,250,24,"Character name",12),entry("name",13,33,258))
    return group("character_create",0,0,1024,768,group("races",50,76,302,614,*race),classes,name)


def traveller_select():
    children = [panel("frame",24,40,300,570,68),
                label("heading",62,55,235,42,"Your travellers",21,"title",GOLD),
                inset(38,131,270,133)]
    for i,role in enumerate(("info_name","info_class","info_level")):
        children.append(label(role,53,137+i*40,246,38,"",15))
    for role,x,y,width,caption in (
        ("left",41,288,127,"Previous"), ("right",179,288,127,"Next"),
        ("create",41,351,127,"Create"), ("delete",179,351,127,"Delete"),
        ("start",41,423,265,"Enter world"), ("back",41,530,127,"Back"), ("exit",179,530,127,"Exit")):
        children.append(control(role,x,y,width,39,caption,"primary" if role=="start" else "button",caption_size=14))
    return group("character_select",0,0,1024,768,*children)


def nation_screen(width):
    height = width * 9 // 16
    # GST-070 centres the nation window again after registry placement. Keep
    # its hit area around the choices and centre the overhanging painting on it.
    left, top = (658-width)//2, (640-height)//2
    art = [node("image","upper_sky",left,-8192,width,8192+top,
                texture="ui/skin/bellwater.ktx2",uv=[0,63,1024,64]),
           node("image","landscape",left,top,width,height,
                texture="ui/skin/bellwater.ktx2",uv=[0,64,1024,640]),
           node("image","reeds",left,top+height,width,width//8,
                texture="ui/skin/bellwater.ktx2",uv=[0,640,1024,768]),
           node("image","lower_bank",left,top+height+width//8,width,16384-top-height-width//8,
                texture="ui/skin/bellwater.ktx2",uv=[0,767,1024,768])]
    content = [panel("frame",38,58,582,524,67),
               label("title",38+TITLE_INSET,72,475,43,"Choose a nation",23,"title",GOLD)]
    for i,(nation,caption) in enumerate((("lunar","Lunar Accord"),("solar","Solar Dominion")),1):
        y = 149+(i-1)*151
        content += [img("emblem."+nation,62,y,70,70),
                    control(f"nation_{i}",152,y,435,41,caption,"tab",True),
                    dict(label(f"text_{i}",153,y+46,430,98,"",12),single_line=False)]
    content.append(control("back",440,519,147,37,"Back"))
    return group("nation_select",0,0,658,640,*art,*content)

def cell(id,x,y,kind="bag",size=44):
    return node("area",id,x,y,size,size,[img("slot.normal",0,0,size,size)],area_kind=kind)
def counted_cell(id, x, y, kind, size, count):
    return [cell(id, x, y, kind, size),
            label(f"s_count_{count}", x+2, y+size-19, size-5, 17, "", 11, align="right")]

def inventory_discard():
    width, height = 329, 106
    parts = [inset(0, 0, width, height),
             window_label("", 12, 30, width-24, 45, "Drop an item here to discard", align="centre", color=MUTED)]
    left, top, right, bottom = R["dialog"]
    for name, y, h, v1, v2 in (("top", 0, 13, top, top+13),
                               ("middle", 13, height-26, top+13, bottom-13),
                               ("bottom", height-13, 13, bottom-13, bottom)):
        parts.append(node("image", "img_Destroy_"+name, 0, y, width, h, hidden=True,
                          texture="ui/skin/night-brass.ktx2", uv=[left, v1, right, v2]))
    parts.extend([dict(window_label("string_Destroy", 12, 10, width-24, 35, align="centre"), hidden=True),
                  dict(window_button("btn_Destroy_cancel", 15, 53, 145, 38, "Keep item"), hidden=True),
                  dict(window_button("btn_Destroy_ok", 169, 53, 145, 38, "Destroy"), hidden=True)])
    return node("area", "area_samma", 119, 582, width, height, parts, area_kind="trash")

def inventory():
    out=[img("veil",0,0,1024,768),panel("frame",92,51,840,666),
         label("title",372,74,280,59,"Inventory",30,"title",GOLD,"centre"),
         img("separator",141,101,220,7),img("separator",636,101,66,7),img("separator",125,141,772,7)]
    out += [inset(119,215,329,360),inset(477,223,369,301),
            label("",128,166,284,33,"Equipped",19,"title",GOLD),label("",491,166,368,33,"Travel pack",19,"title",GOLD),
            img("dial",181,282),
            node("area","area_char",183,215,204,351,area_kind="portrait"),img("separator",485,211,373,5),
            label("text_weight",491,545,356,28,"Pack weight",12,color=MUTED),label("text_gold",491,582,350,28,"Copper",12,color=GOLD),
            control("btn_close",735,633,127,36,"Close","primary",caption_size=14),control("btn_gold",491,633,168,36,"Coin pouch",caption_size=14)]
    for i in range(10):out.extend(counted_cell(f"worn_{i}",131+262*(i//5),229+(i%5)*65,"worn",46,32+i))
    for i in range(32):out.extend(counted_cell(f"a_slot_{i}",487+i%8*45,245+i//8*68,"bag",40,i))
    # Crescent's additional storage is at a banker or in the familiar harness.
    out.extend([
        group("base_cos", 123, 65, 308, 69, inset(0, 0, 308, 69),
              dict(img("inset", 0, 0, 308, 69, id="img_hide"), hidden=True),
              label("", 12, 6, 284, 27, "Visit a banker to store spare gear."),
              label("", 12, 34, 284, 27, "Open the harness for the pannier."), hidden=True),
        window_button("btn_open_cos", 721, 79, 146, 39, "Storage guide"),
        dict(window_button("btn_close_cos", 721, 79, 146, 39, "Hide guide"), hidden=True),
        inventory_discard(),
        group("base_bag", 119, 582, 329, 106, panel("", 0, 0, 329, 106),
              window_label("string_Bag", 12, 10, 305, 35, align="centre"),
              window_button("btn_bag_cancel", 15, 53, 145, 38, "Cancel"),
              window_button("btn_bag_ok", 169, 53, 145, 38, "Equip bag"), hidden=True),
    ])
    return group("inventory",0,0,1024,768,*out)
def bar(id,x,y,w,h,kind):
    return node("progress",id,x,y,w,h,[img("bar.empty",0,0,w,h),img("bar."+kind,0,0,w,h,1)],direction="right")
def scroll(id,x,y,w,h,vertical):
    k=h if vertical else w
    children=[control("start",0,0,18,18,"","scroll_up" if vertical else "scroll_left"),
              dict(control("end",0 if vertical else w-18,h-18 if vertical else 0,18,18,"","scroll_down" if vertical else "scroll_right"),role=1)]
    tw,th=(18,k-36) if vertical else (k-36,18)
    children.append(node("slider","position",0 if vertical else 18,18 if vertical else 0,tw,th,
                         [img("track_v" if vertical else "track_h",0,0,tw,th),img("thumb_v" if vertical else "thumb_h",0,0,18,18,1)],vertical=vertical))
    return node("scrollbar",id,x,y,w,h,children,vertical=vertical)
def hud():
    parts=[panel("",18,17,277,98,24),node("area","portrait",30,30,57,64,[img("portrait",0,0,57,64)],area_kind="portrait"),label("name",97,28,182,22,"",13,"title",GOLD)]
    for i,k in enumerate(("health","mana","experience")):parts.append(bar(k,98,50+i*15,176,10,k))
    parts += [panel("target",376,18,272,50,18),label("target_name",401,28,222,20,"Target",11,align="centre"),bar("target_health",399,48,227,8,"health"),
              panel("minimap",843,18,162,163),node("area","map",855,30,138,138,[map_image(0,0,138,138)],area_kind="minimap"),panel("chat",18,580,274,156,26),
              label("chat_title",18+TITLE_INSET,593,202,25,"Local chat",12,"title"),entry("chat_entry",30,689,249),
              inset(30,622,248,60),node("list","messages",36,625,236,54,font={"role":"chat","size":11}),group("party",18,135,188,114,panel("",0,0,188,114,23),label("party_title",31,12,140,22,"Party",11,color=GOLD),label("member_0",21,42,150,21,"",11),bar("party_hp_0",22,64,142,6,"health"),label("member_1",21,72,150,21,"",11),bar("party_hp_1",22,94,142,6,"health")),
              inset(305,77,296,43)]
    for i in range(8):
        parts.append(cell(f"buff_{i}",311+i*36,83,"buff",31))
    return group("hud",0,0,1024,768,*parts)
def map_image(x,y,w,h):
    return node("image","map_art",x,y,w,h,texture="ui/skin/bellwater.ktx2",uv=[2,780,242,1020])
def skill_book():
    width, height = 748, 506
    controls = [
        panel("frame", 0, 0, width, height, 56), window_heading("Skill journal", width),
        window_button("close", 633, 15, 85, 31, "Close"),
        inset(22, 120, 339, 274), inset(372, 120, 353, 274),
        window_label("", 28, 416, 106, 32, "Free points"),
        window_label("points_free", 151, 416, 38, 32),
        window_button("prev", 38, 350, 65, 31, "Prev"),
        window_label("page_number", 131, 349, 74, 32, align="centre"),
        window_button("next", 247, 350, 65, 31, "Next"),
    ]
    def read(relative):
        return tomllib.loads((ROOT / relative).read_text())

    names = read("src/profile/encounter-strings.toml") | read("src/profile/m9/strings/en/tree.toml")
    for tree in read("src/tables/skill_trees.toml")["row"]:
        page = tree.get("page", 0)
        column = 4 if tree["id"] == 13 else 3 if page > 8 else (1 + (page - 1) % 2 if page else 0)
        name = names[tree["label"]]
        hidden = 1 not in tree["classes"]
        controls.append(dict(window_button(f"tab_{tree['button']}", 22 + column*141, 73, 138, 35,
                                           name, "tab", toggle=True), hidden=hidden))
        if page:
            x = 185 + (column - 1)*181
            controls.extend([
                dict(control(f"spend_{page}", x, 416, 133, 34, "Train " + name, caption_size=12), hidden=hidden),
                dict(window_label(f"page_points_{page}", x+136, 416, 39, 34, align="centre"), hidden=hidden),
            ])
    for slot in range(6):
        y = 130 + slot*36
        controls.extend([cell(f"slot_{slot}", 34, y, "skill", 32),
                         window_label(f"slot_name_{slot}", 78, y, 268, 32)])
    controls.append(dict(window_label("tip_0", 390, 132, 313, 82),
                         single_line=False, valign="top"))
    for line in range(1, 6):
        controls.append(window_label(f"tip_{line}", 390, 218+(line-1)*31, 313, 28))
    return group("skills", 0, 0, width, height, *controls)


def class_change():
    width, height = 520, 270
    return group("class_change", 0, 0, width, height,
                 panel("frame", 0, 0, width, height, 54), window_heading("Wharf commission", width),
                 dict(window_label("message", 30, 65, 460, 52), single_line=False),
                 window_label("info", 30, 119, 460, 33, color=GOLD),
                 dict(window_label("warning", 30, 154, 460, 49), single_line=False),
                 window_button("ok", 354, 212, 130, 36, "Close"),
                 window_button("cancel", 197, 212, 140, 36, "Later"),
                 window_button("accept", 354, 212, 130, 36, "Accept"), drag=[16, 8, 504, 54])


def other(key):
    title,rows,action={
        "npc_menu":("Conversation",["Trade supplies","Ask about Bellwater","Leave","Fittings","Charters"],"Speak"),
        "bank":("Counting house",["Deposit","Withdraw","Coin ledger"],"Confirm"),
        "quest":("Quest journal",["The broken watch","On the ridge","Return to the surveyor"],"Track quest"),
        "settings":("Settings",["Interface scale","Sound volume","Music volume"],"Apply"),
        "message_box":("Confirm",["Return to Bellwater Green?"],"Continue"),
        "map":("Bellwater map",["Bellwater Green","Forest verge","Ruined watchtower","Cave mouth"],"Set marker")
    }[key]
    transparent=key in {"settings","message_box","npc_menu"}
    out=framed(title)
    if transparent:out=out[1:]
    if key=="npc_menu":
        next(n for n in out if n["id"]=="title")["id"]="Text_Title"
    if key=="settings":
        out.append(inset(125,166,688,302))
    else:
        out.append(inset(135,171,380,49*(len(rows)-1)+61))
    if key=="bank":
        out.append(inset(523,171,298,235))
    if key=="quest":
        out.append(inset(523,171,320,330))
    for i,name in enumerate(rows):
        y=182+i*49
        if key == "settings" and i == 0:
            out.extend([label("", 138, y, 250, 34, name),
                        control("scale_down", 427, y, 60, 34, "−"),
                        label("scale_value", 496, y, 226, 34, "", align="centre"),
                        control("scale_up", 731, y, 60, 34, "+")])
        elif key=="settings":
            out.extend([label("",138,y,250,34,name),node("slider","slider_"+str(i),427,y+4,364,22,[img("track_h",0,6,364,9),img("thumb_h",0,0,21,22,1)],vertical=False)])
        elif key=="npc_menu":
            button_id = f"choice_{i+1}"
            button = control(button_id,146,y,358,39,"","tab",True)
            caption = label(button_id+"_label",147,y,356,39,"",11,align="centre")
            out.extend([dict(button,hidden=True),dict(caption,hidden=True)])
        else:
            out.append(control("choice_"+str(i+1),146,y,358,39,name,"tab",True))
    if key=="bank":
        for i in range(24):
            out.extend(counted_cell(f"a_slot_{i}",532+i%6*47,183+i//6*55,"storage",42,i))
        out.extend([control("btn_page_up",534,420,46,33,"‹"),label("string_page",585,420,171,33,"",align="centre"),
                    control("btn_page_down",762,420,46,33,"›")])
        out.append(label("text_gold",535,474,250,32,"Copper",12,color=GOLD))
    if key=="map":out.extend([map_image(522,178,329,329),label("",524,523,332,30,"Bellwater Reach",15,"title",GOLD,align="centre")])
    if key=="settings":
        out.extend([control("fullscreen",138,377,23,23,"","check",True),label("",176,371,360,36,"Fullscreen"),
                    control("show_names",138,421,23,23,"","check",True),label("",176,415,360,36,"Show character names")])
    if key=="quest":out.append(node("tree","objectives",535,180,293,312,[node("tree_node","ridge",0,0,279,29,
             [dict(control("expand",0,4,18,18,"","expander"),role=0),dict(control("collapse",0,4,18,18,"","expander"),role=1),label("",26,0,238,29,"The western ridge")])]))
    if key=="quest":out.append(scroll("scroll",871,185,18,373,True))
    if key!="npc_menu":
        out.append(control("btn_ok",574,634,160,38,action))
    out.append(control("btn_close",749,634,108,38,"Close"))
    return group(key,0,0,1024,768,*out)
def cursor():
    states=("normal","click","attack","repair","repairing")
    return group("cursor",0,0,32,32,*[dict(img("cursor."+state,0,0,32,32,idx,id=state),hidden=idx!=0) for idx,state in enumerate(states)],styles=["never_focus","always_on_top"])
def tooltip():
    return node("tooltip","tooltip",0,0,242,56,[*sliced("tooltip",242,56,FRAME_BORDER),label("text",24,4,194,46,"Field dressing",12)])
def message_box():
    return group("message_box",284,237,456,275,panel("",0,0,456,275,48),
                 label("title",TITLE_INSET,18,456-2*TITLE_INSET,38,"Return to town",19,"title",GOLD),img("separator",25,65,405,7),
                 dict(label("message",26,78,405,58,"Return to Bellwater Green?",14), single_line=False),
                 dict(entry("entry",26,139,400),hidden=True),control("yes",238,199,92,37,"Yes"),
                 control("no",340,199,90,37,"No"),dict(control("ok",172,199,112,37,"OK"),hidden=True),
                 dict(control("cancel",172,199,112,37,"Cancel"),hidden=True))
def ferry_story():
    backdrop=node("image","img_background",0,0,1024,640,
                  texture="ui/sedge/drowned-weir.ktx2",uv=[0,105,1024,745])
    top=group("story_top",0,128,1024,640,backdrop,panel("",12,535,1000,85),
              label("str_story",32,548,960,58,"",19,"title",WHITE,"centre"))
    middle=group("story_middle",0,240,1024,288,img("panel",0,0,512,288,id="img_left"),
                 img("panel",512,0,512,288,id="img_right"),label("str_intro",24,190,976,64,""))
    bottom=group("story_bottom",0,0,1024,128,img("panel",0,0,1024,128,id="img_background"),
                 *[control(f"btn_{i}",88+440*i,40,372,46,"") for i in range(2)],
                 *[img("separator",90+440*i,89,368,4,id=f"img_{i}") for i in range(2)],
                 label("txt_skip",824,2,176,28,"Esc  ·  Return",12,align="right"))
    return {"story_top":top,"story_middle":middle,"story_bottom":bottom}
def hotkeys():
    children = [panel("", 0, 0, 436, 73), label("page", 396, 7, 34, 45, "1", align="centre")]
    for i in range(8):
        x = 6+i*49
        children.extend([cell(f"hotkey_{i}", x, 6, "hotkey", 45),
                         dict(img("slot.normal", x+6, 12, 32, 32, id=f"icon_{i}"), hidden=True),
                         dict(label(f"name_{i}", x, 7, 45, 35, ""), hidden=True),
                         label(f"count_{i}", x+2, 30, 40, 18, "", 10, align="right"),
                         label(f"key_{i}", x, 50, 45, 19, str(i+1), 12, color=GOLD, align="centre")])
    return group("hotkeys", 306, 673, 436, 73, group("bar", 0, 0, 436, 73, *children))

def count_dialog():
    field = entry("edit_trade", 94, 85, 190)
    field.update(digits=True, replace_on_first_key=True, max_bytes=20)
    body = group("base_tradeedit", 0, 0, 322, 204, panel("", 0, 0, 322, 204, 48),
                 label("String_PersonTradeEdit_Msg", 48, 14, 230, 35, "", 17, "title"),
                 cell("area_trade_icon", 35, 81, "icon"), field,
                 control("btn_ok", 35, 147, 112, 32, "Accept"),
                 control("btn_cancel", 161, 147, 123, 32, "Cancel"))
    return group("count_dialog", 0, 0, 322, 204, body, styles=["exclusive_mouse"])

def layouts():
    from world_hud import windows as hud_windows
    from charter_pages import windows as charter_windows
    from contracts import windows as contract_windows
    from quay_services import windows as quay_windows
    from guide_windows import windows as guide_windows
    from weir_matches import windows as match_windows
    from weir_council import windows as council_windows
    from siege_register import standings, register_windows
    from town_services import storage, repair_tip, exchange_windows
    from front_maps import minimap, world_map
    from market_windows import windows as market_windows
    return {**exchange_windows(),**charter_windows(),**contract_windows(),**quay_windows(),**guide_windows(),"minimap":minimap(),"world_map":world_map(),"storage":storage(),"repair_tip":repair_tip(),"hotkeys":hotkeys(),"count_dialog":count_dialog(),"vote_board":standings(),**register_windows(),**council_windows(),**match_windows(),**market_windows(),**ferry_story(),"login":login(),**{f"login-{w}": login(w) for w in (1280, 1920, 2560, 3840, 7680, 16384)},"skills":skill_book(),"class_change":class_change(),"character_create":creation(),"character_create_solar":creation(True),"inventory":inventory(),"hud":hud(),**hud_windows(),"nation_select":nation_screen(1024),**{f"nation-select-{w}":nation_screen(w) for w in (1280,1920,2560,3840,7680,16384)},"character_select":traveller_select(),"cursor":cursor(),"tooltip":tooltip(),"message_box":message_box(),**{k:other(k) for k in ("npc_menu","bank","quest","settings","map")}}
def literal(v):
    if isinstance(v,dict):return "{ "+", ".join(k+" = "+literal(val) for k,val in v.items())+" }"
    if isinstance(v,list):return "["+", ".join(map(literal,v))+"]"
    return json.dumps(v,ensure_ascii=False)
def serialize(root):
    rows=["format = 1","design_size = [1024, 768]",""]
    def emit(n,path):
        rows.append("[root]" if path=="root" else "[["+path+"]]")
        rows.extend(k+" = "+literal(v) for k,v in n.items() if k!="children");rows.append("")
        for child in n.get("children",[]):emit(child,path+".children")
    emit(root,"root")
    return "\n".join(rows)
def build(target):
    dest=Path(target)/"ui/layouts";dest.mkdir(parents=True,exist_ok=True)
    for key,root in layouts().items():(dest/(key+".cslayout")).write_text(serialize(root))
def registry():
    return (ROOT/"src/ui/windows.toml").read_text()
if __name__=="__main__":build(sys.argv[1] if len(sys.argv)>1 else ROOT/"package")
