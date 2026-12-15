"""Controls used by the national council and the Weir castle steward (WKC-090–106)."""
from siege_register import mark_heading
from layouts import control, entry, inset, label, node
from market_windows import window


def windows():
    result = {}

    def text(key, x=48, y=80, width=620, height=72):
        return dict(label(key, x, y, width, height, "", 14), single_line=False)

    def edit(key, limit, y=182):
        return dict(entry(key, 48, y, 624), max_bytes=limit)

    def buttons(*pairs, y=412):
        width = min(190, 630 // len(pairs) - 8)
        return [control("btn_" + name, 48 + i*(width+8), y, width, 38, caption, caption_size=14)
                for i, (name, caption) in enumerate(pairs)]

    def add(key, title, children):
        result[key] = mark_heading(window(key, title, children))

    ok, close, cancel = ("ok", "Confirm"), ("close", "Close"), ("cancel", "Cancel")
    for key in ("ruler_box", "ruler_choice"):
        children = [text("text_msg")]
        for i, (action, caption) in enumerate((("ok", "Confirm"), ("against", "Oppose"), cancel)):
            if key == "ruler_box" and i:
                continue
            x = 48 + i*204
            children.append(control("btn_"+action, x, 412, 190, 38, caption if action == "cancel" else ""))
            if action != "cancel":
                children.append(label("text_"+action, x, 412, 190, 38, caption, 14, align="centre"))
        add(key, "Council decision", children)
    children = [text(key, y=72+32*i, height=32) for i, key in enumerate((
        "textmain_full", "textmain_half", "textmain_half_up", "textmain_half_down",
        "textsub_full", "textsub_ext", "textsub_half01", "textsub_half02"))]
    for i in range(5):
        x, y = 48+(i%3)*210, 325+(i//3)*50
        children += [control(f"btn{i:02}", x, y, 196, 38, ""),
                     label(f"btnstr{i:02}", x, y, 196, 38, "", 14, align="centre")]
    add("election", "Council register", children)
    add("election_nominate", "Nominate a traveller", [text("text_main"), edit("edit_id", 80), *buttons(ok,cancel)])
    rows = [inset(40, 64, 638, 334)]
    for i in range(10):
        y = 69+i*32
        rows += [control(f"btn{i:02}", 48,y,620,31,"",toggle=True),
                 text(f"strid{i:02}",60,y,300,31), text(f"strclan{i:02}",367,y,280,31)]
    add("election_list", "Election candidates", [*rows, *buttons(("agree","Vote"),close)])
    add("election_board", "Candidates’ plans", [
        inset(40,70,640,315), node("list","list_board",54,78,245,290,font={"role":"ui","size":14}),
        text("str_board",311,78,353,290), *buttons(ok,close)])
    add("election_plan", "File a council plan", [edit("edit_board",1024), *buttons(ok,close)])
    children = [text("str_notice"), text("str_notice2",y=155)]
    for i,(action,tag,caption) in enumerate((("checktax","checktax","Treasury balance"),
            ("taxchange","taxchange","Tax rate"), ("taxcollection","taxcollection","Collect fund"),
            ("tribute","tribute","Term pennant"), ("introduce","in","Introduction"), ("close","close","Close"))):
        x,y = 48+i%3*210,263+i//3*58
        children += [control("btn_"+action,x,y,196,40,""),
                     label("str_"+tag,x,y,196,40,caption,14,align="centre")]
    add("treasury","National treasury",children)
    add("introduction","National introduction",[edit("edit_nation",200),*buttons(ok,("modify","Save and stay"),cancel)])
    for key,title in (("tax_rate","National shop tax"),("castle_rate","Weir town levy")):
        add(key,title,[text("text_message"),text("text_money",y=180),
                       *buttons(("down","Decrease"),("up","Increase"),y=265),*buttons(ok,cancel)])
    add("castle_admin","Double Sill stewardship",buttons(("taxchange","Town tariffs"),
        ("taxcollection","Collect copper"),("administration","Leave office"),close))
    add("castle_collect","Collect the town levy",[text("text_tax"),*buttons(("levy","Collect"),cancel)])
    add("castle_tariff","Double Sill tariffs",buttons(("town","Weir market"),("fee","Spill gate toll"),close))
    add("castle_rate_message","Weir market levy",[text("text_warfareTax"),*buttons(("alteration","Change rate"),ok)])
    return result
