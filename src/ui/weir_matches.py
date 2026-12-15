"""Spillway bout bookings, stakes, and the authorities’ report ledger."""
from siege_register import mark_heading
from layouts import cell, control, entry, group, img, inset, label, node, scroll
from market_windows import window, buttons


def windows():
    def field(key,x,y,width,height=30):
        return label(key,x,y,width,height,"",14)

    def edit(key,x,y,w,limit):
        return dict(entry(key,x,y,w,password="password" in key),max_bytes=limit)

    out = {}
    def add(key,title,parts):
        out[key] = mark_heading(window(key,title,parts))

    rows = [inset(30,106,660,188)]
    for n in range(1,6):
        y = 111+(n-1)*36
        rows.append(control(f"btn_game{n}",36,y,646,33,"",toggle=True))
        for key,x,w in (("gamename",47,212),("Manager",269,163),("battle_type",440,107),("battle_state",555,121)):
            rows.append(field(f"text_{key}{n}",x,y,w))
    add("arena_list","Sounding Court bookings",[
        *rows,*[label("",x,72,155,30,caption,14) for x,caption in ((46,"Bout"),(269,"Steward"),(440,"Groups"),(555,"State"))],
        field("text_page",340,303,56),*buttons([("pre","Previous"),("next","Next")],y=343),
        *buttons([("refresh","Refresh"),("create","Book"),("visit","Spectate"),("join","Join"),("close","Close")])])
    add("arena_create","Book the court",[
        label("",44,79,270,30,"Bout name",14),edit("edit_name",44,113,625,32),
        label("",44,168,270,30,"Password (optional)",14),edit("edit_password",44,202,625,16),
        control("btn_clan",44,279,240,37,"Clan groups",toggle=True),
        control("btn_individual",310,279,240,37,"Individual entrants",toggle=True),
        *buttons([("ok","Book"),("cancel","Cancel")])])
    for key,title in (("arena_message","Court notice"),("arena_password","Enter this bout"),("arena_count","Set your stake")):
        parts=[field("message" if key=="arena_count" else "text_message",44,85,627,80)]
        if key!="arena_message":
            parts.append(edit("edit_password" if key=="arena_password" else "edit_count",44,201,627,16))
        add(key,title,parts+buttons([("ok","Confirm")]+([("cancel","Cancel")] if key!="arena_message" else [])))
    lobby=[field("text_gamename",42,60,305),field("text_managername",367,60,306),
           img("slot.normal",42,98,73,71,id="img_stadium"),field("text_stadium",124,98,185),
           field("text_gamerule",319,98,167),field("text_money",503,98,160)]
    for i,kind in enumerate(("stadium","game","money")):
        for j,(direction,caption) in enumerate((("down","−"),("up","+"))):
            lobby.append(control(f"btn_{kind}_{direction}",124+i*186+j*45,132,40,31,caption))
    for g in (0,1):
        x=42+326*g
        lobby.extend([label(f"text_team_{g}",x,175,141,26,("West group","East group")[g],14),
            node("list",f"list_duelusers_{g}",x,204,195,92,font={"role":"ui","size":13}),
            control(f"btn_groupready_{g}",x+202,174,105,28,"Ready",toggle=True)])
        for j in (0,1):
            n=g*2+j
            lobby.extend([cell(f"ba{n}",x+202+49*j,211,"bag",44),field(f"bs{n}",x+207+49*j,235,32)])
    bag=[]
    for n in range(32):
        x,y=12+n%8*44,10+n//8*44
        bag.extend([cell(f"a{n}",x,y,"bag",40),field(f"s{n}",x+4,y+16,32)])
    bag.extend([control("btn_ok",12,187,113,30,"Done"),control("btn_cancel",147,187,113,30,"Cancel")])
    lobby.extend([field("text00",42,298,614,66),scroll("scroll_chat",660,298,17,65,True),
                  edit("edit_chat",42,368,628,256),*buttons([("start","Start bout"),("ready","Ready"),("exit","Leave")]),
                  group("Inventory",165,85,376,225,inset(0,0,376,225),*bag,hidden=True)])
    add("arena_lobby","Court muster",lobby)
    rows=[inset(36,68,301,251)]
    for n in range(8):
        for key,x,w in (("user",44,172),("agree",222,45),("opposite",280,44)):
            rows.append(field(f"text_{key}{n}",x,73+n*30,w))
    for n,key in enumerate(("target","reporting","agreement","date","contents")):
        rows.append(dict(field("text_"+key,351,75+n*38,317,79 if key=="contents" else 32),single_line=False))
    rows.extend([dict(field("text_waring",351,312,310),hidden=True),
                 field("text_cur_page",126,332,50),field("text_total_page",194,332,50),
                 *buttons([("prev","Previous"),("next","Next")],y=369)])
    for i,caption in enumerate(("Consent","Object")):
        b=control(f"btn_doing{i}",330+i*112,413,106,35,"")
        b["children"].extend([label("text_forward",0,0,106,35,caption,13,align="centre"),
                              dict(label("text_back",0,0,106,35,caption,13,align="centre"),hidden=True)])
        rows.append(b)
    rows.append(control("btn_close",555,413,109,35,"Close"))
    add("report_check","Report ledger",rows)
    return out
