"""Projected wares, familiar pages and the charter seal workflow."""
from layouts import GOLD, bar, cell, window_button as control, window_label, group, img, inset, label, node, panel
from guide_windows import multiline, sheet


def goods_board(key, emblem):
    slots = [cell(f"good_{i}", 49+i*47, 11, "board", 43) for i in range(4)]
    return group(key, 0, 0, 248, 66, panel("", 0, 0, 248, 66),
                 img(emblem, 12, 19, 28, 28), *slots, styles=["never_focus"])


def seals():
    source = sheet("symbol_source", "Charter seal", 446, 212, [
        multiline("", 32, 72, 379, 52, "Choose the seal drawing saved for this realm."),
        control("btn_png", 37, 149, 206, 36, "Open symbol.png"), control("btn_cancel", 274, 149, 132, 36, "Cancel")])
    result = [source]
    for key, area, title, caption in (("symbol_preview","area_crest","Inspect the seal","View on coat"),
                                      ("symbol_preview_char","area_chr","Seal on the wearer","Register seal")):
        result.append(sheet(key, title, 480, 455, [
            inset(62, 72, 356, 285), node("area", area, 77, 87, 326, 255, area_kind=0),
            control("btn_ok", 52, 387, 219, 36, caption), control("btn_cancel", 289, 387, 135, 36, "Cancel")]))
    return result


def familiar():
    tabs = []
    for i,(name,title) in enumerate((("state","Condition"),("items","Pannier"),("skills","Orders"))):
        for suffix in ("","_active"):
            tabs.append(dict(control("btn_"+name+suffix, 24+i*149, 64, 141, 33, title, "tab", True),
                             hidden=bool(suffix)))
    frame = sheet("familiar", "Familiar harness", 633, 475, tabs+[control("btn_close", 491, 63, 113, 33, "Close")])
    state = [inset(0, 0, 601, 346), inset(12, 10, 181, 163),
             node("image", "img_familiar", 48, 36, 110, 110, texture="ui/icons/market/wick-otter.ktx2", uv=[0,0,32,32])]
    for i,(key,title,fill) in enumerate((("hp","Health","health"),("mp","Spirit","mana"),
                                          ("satiety","Satiety","experience"),("progress","Experience","experience"))):
        y=16+i*41
        state.extend([window_label("",209,y,100,25,title),bar("bar_"+key,313,y+5,115,13,fill),
                      window_label("txt_"+key,440,y,150,25)])
    for i,(key,title) in enumerate((("name","Name"),("level","Level"),("attack","Attack"),("defence","Defence"))):
        x,y=14+(i%2)*300,186+36*(i//2)
        state.extend([window_label("",x,y,95,27,title,color=GOLD),window_label("txt_"+key,x+94,y,185,27)])
    for i in range(8):
        state.append(label("txt_resist_"+str(i),13+(i%4)*146,274+(i//4)*24,138,22,"",11))
    items=[]
    for i in range(32):
        x,y=12+i%8*35,41+i//8*37
        items.extend([cell(f"area_place_{i}",x,y,"companion",32),cell(f"area_bag_{i}",x+304,y,"bag",32),
                      label(f"txt_count_{i}",x+305,y+14,28,15,"",9,align="right")])
    items.extend([label("",12,5,275,29,"Pannier",16,"title",GOLD),label("",316,5,275,29,"Travel pack",16,"title",GOLD),
                  cell("area_feed",17,220,"bag",54),label("",86,230,193,30,"Feed your familiar"),
                  group("group_feed_confirm",122,138,380,135,panel("",0,0,380,135),
                        multiline("text_msg",19,13,343,46),control("btn_ok",23,77,151,32,"Feed"),
                        control("btn_cancel",198,77,157,32,"Cancel"),hidden=True)])
    skills=[cell(f"area_skill_{i}",12+i%8*37,25+i//8*37,"skill",34) for i in range(32)]
    for i,key in enumerate(("name","info","mp","level","auto","item")):
        skills.append(label("txt_"+key,333,20+i*38,260,33,"",13))
    skills.extend([control("btn_prev",12,211,125,33,"Previous"),control("btn_next",170,211,125,33,"Next")])
    # FAM-030 mounts the selected page in the frame under its tabs.
    pages=[group("familiar_"+key,16,106,601,346,*controls) for key,controls in (("state",state),("items",items),("skills",skills))]
    return [frame,*pages]


def windows():
    trees=[goods_board("stall_board", "emblem.lunar"), goods_board("solar_stall_board", "emblem.solar"),*seals(),*familiar(),*field_controls()]
    return {tree["id"]:tree for tree in trees}


def field_controls():
    vitals = [panel("",0,0,298,160,33),label("txt_name",36,9,176,24,"",14,"title",GOLD),
              label("txt_level",222,10,49,22,""),node("area","area_statuses",15,127,265,23,area_kind=0)]
    for i,(key,tint) in enumerate((("hp","health"),("mp","mana"),("satiety","experience"),("progress","experience"))):
        y=49+i*18
        vitals.append(bar("bar_"+key,17,y,168,9,tint))
        if key!="progress":
            vitals.append(label("txt_"+key,190,y-6,89,23,"",10))
    orders=[node("list","list_commands",34,175,338,173,font={"role":"ui","size":14}),
            inset(25,61,359,99), label("txt_message",35,135,335,24,"",12), control("btn_close",246,363,128,34,"Close")]
    for i,key in enumerate(("name","level","hp","mp","progress")):
        orders.append(label("txt_"+key,88+(i%2)*144,65+(i//2)*21,142,20,"",11))
    for i,nation in ((1,"lunar"),(2,"solar")):
        orders.append(dict(img("emblem."+nation,37,75,40,40,id=f"img_nation_{i}"),hidden=True))
    balloon=group("familiar_balloon",0,0,252,86,
                  img("header_band",0,0,252,12,id="img_top"),img("inset",0,12,252,61,id="img_middle"),
                  img("header_band",0,73,252,13,id="img_bottom"),
                  dict(img("portrait",9,22,36,36,id="img_emoticon"),hidden=True),
                  multiline("txt_text",54,20,190,52))
    groups=[]
    for variant,columns in ((0,8),(1,4)):
        w=columns*38+114
        h=16//columns*38+16
        cells=[panel("",0,0,w,h)]
        for i in range(16):
            x,y=9+i%columns*38,8+i//columns*38
            cells.extend([cell(f"area_slot_{i}",x,y,"hotkey",35),label(f"txt_count_{i}",x,y+17,32,15,"",9,align="right")])
        x=w-103
        cells.extend([control("btn_attack",x,7,91,23,"Attack"), control("btn_layout",x,59,91,22,"Arrange")])
        for i,name in enumerate(("assist","protect","loot")):
            cells.append(dict(control("btn_stance_"+name,x,32,91,23,name.capitalize()),hidden=i!=1))
        groups.append(group(f"group_layout_{variant}",0,0,w,h,*cells,hidden=bool(variant)))
    return [group("familiar_vitals",18,154,298,160,*vitals),
            group("familiar_bar",20,405,418,168,*groups),
            sheet("companion_commands","Companion orders",412,425,orders), balloon]
