"""Contract, conversation and party windows."""
from layouts import GOLD, window_heading, bar, cell, control, entry, group, img, inset, label, node, panel, scroll, sliced
from guide_windows import multiline, sheet


def button(key, x, y, width, caption):
    return control(key, x, y, width, 31, caption, "primary" if key in ("btn_menu_0","btn_accept") else "button")


def buttons(choices, x, y, width):
    step = width // len(choices)
    return [button("btn_"+key, x+i*step, y, step-6, caption)
            for i,(key,caption) in enumerate(choices)]


def listing(key, x, y, w, h):
    return node("list", key, x, y, w, h, font={"role":"ui","size":13})


def portrait(x, y, size):
    # LAY-022 interprets UVs relative to an authored texture. Leave it
    # unset so NQP-024 uses the full 128 px portrait supplied at runtime.
    return node("image","img_npc",x,y,size,size,uv=[0,0,128,128],hidden=True)


def folio_band(width, height, *, bottom=False):
    """Return the sides and fill for one row, with optional lower corners."""
    border = 44
    extra = border if bottom else 2*border
    tiles = sliced("folio",width,height+extra,border)[3:]
    if not bottom:
        tiles = tiles[:3]
    for tile in tiles:
        l,t,r,b = tile["rect"]
        tile["rect"] = [l,t-border,r,b-border]
    return tiles


def dialogue(menu):
    """End the frame just below the last choice, including on a one-row page."""
    key = "npc_dialogue_menu" if menu else "npc_dialogue"
    w, top, row, border = 620, 189, 46, 44
    count = 14 if menu else 2
    columns = 2 if menu else 1
    h = top + row * (count // columns) + border
    # NQP-021/022 move img_bottom and hide unused groups. Divide the
    # folio at the same seams so its sides follow the visible rows.
    header = group("frame",0,0,w,top,*sliced("folio",w,top+border,border)[:6],
                   img("separator",28,54,w-56,7))
    content = [header,label("heading",48,11,346,33,"Conversation",20,"title",GOLD),
               button("btn_close",461,14,118,"Close"),
               img("seal",34,76,70,70),portrait(34,76,70),
               label("txt_title",122,66,435,38,"",17,"title",GOLD),
               multiline("txt_talk",122,109,432,top-109),
               scroll("scroll" if menu else "scroll_bar",572,96,18,93,True)]
    for i in range(count):
        y = top + row * (i // columns)
        left = i % columns == 0
        x = 0 if left else 314
        width = 279 if menu else 561
        name = f"group_menu_{i}" if menu else f"group_{i}"
        choice = control(f"btn_{i}" if menu else f"btn_normal_{i}",28 if left else 0,6,
                         width,35," ","primary" if i==0 else "button",caption_size=13 if menu else 14)
        sides = folio_band(w,row) if left else []
        content.append(group(name,x,y,w if left else width,row,*sides,choice))
    content.append(node("image","img_bottom",0,h-border,w,border,
                        texture="ui/twinlight/dialogue-edge.ktx2",uv=[0,0,w,border]))
    return group(key,0,0,w,h,*content)


def interactions():
    result = [dialogue(False),dialogue(True)]
    result.append(sheet("quest_popup","From the road",480,265,[portrait(24,77,66),
                        multiline("txt_talk",108,77,340,97),dict(multiline("txt_talk_ext",108,77,340,112),hidden=True),
                        *buttons((("0"," "),("1"," ")),25,206,433)]))
    result.append(sheet("npc_prompt","Reply",464,263,[label("txt_title",28,62,404,30,"",16,"title"),
                        multiline("txt_message",28,99,403,40),entry("edit_value",28,146,402),
                        *buttons((("ok","Reply"),("cancel","Cancel")),144,203,292)]))
    result.append(sheet("reset_bill","Reset quote",445,234,[label("string_gold",29,73,383,34,"",16,"title",GOLD),
                        dict(multiline("string_info",29,114,383,43), text="reset.bill"),*buttons((("ok","Accept"),("cancel","Cancel")),114,179,305)]))
    result.append(sheet("warp_list","Departures",533,375,[inset(25,68,482,162),listing("list_warps",36,79,461,138),
                        multiline("txt_notice",31,245,470,64),*buttons((("ok","Travel"),("cancel","Cancel")),213,319,292)]))
    return result


def contracts():
    # NQP-044 sizes the viewer to its used rows. Keep each piece of
    # the frame inside the group whose height it contributes.
    w,top,line,foot = 682,274,49,64
    header = group("frame",0,0,w,top,*sliced("folio",w,top+44,44)[:6],
                   img("separator",28,54,w-56,7),img("separator",28,230,w-56,7))
    content = [header,window_heading("Contract",w),
               label("recipient",23,66,89,22,"Report to",13,"ui",GOLD,"centre"),
               portrait(27,91,80),
               button("btn_npc",26,180,83,"Location"),
               label("txt_title",118,69,509,33,"",18,"title",GOLD),
               multiline("txt_note",118,109,496,104),scroll("scroll",633,89,18,111,True),
               group("group_middle",0,237,w,top-237,
                     label("objectives",29,1,295,32,"Objectives",14,"title",GOLD),
                     label("rewards",348,1,300,32,"Rewards",14,"title",GOLD))]
    for i in range(4):
        y = top + i*line
        row = folio_band(w,line)
        # NQP-044 draws the count again after the miniature. Leave it
        # its own strip of dark paper between the art and the two lines.
        for x,side,start,width in ((29,"needs",95,151),(348,"return",396,242)):
            row.extend([node("area",f"area_{side}_{i}",x,0,40,40,area_kind="icon"),
                        label(f"txt_{side}_first_{i}",start,0,width,20,""),
                        label(f"txt_{side}_second_{i}",start,20,min(width,165),19,"",10)])
        # Only the requirements open maps. The Vale grants every
        # listed reward, so its button is the icon frame.
        row.extend([button(f"btn_needs_{i}",249,5,75,"Details"),
                    node("button",f"btn_return_{i}",348,0,40,40,
                         [img("inset",0,0,40,40,role=j) for j in range(4)],mode="push"),
                    label(f"txt_needs_count_{i}",69,0,26,40,"",14,"ui",GOLD,"centre")])
        content.append(group(f"group_{i}",0,y,w,line,*row))
        content.extend([dict(img("emblem.lunar",31,y-6,17,17,id=f"img_tag_{i+1}"),hidden=True),
                        dict(img("header_band",31,y-6,17,17,id=f"img_shade_{i+1}"),hidden=True)])
    # NQP-044 shows either the journal actions or dialogue choices.
    # A dialogue with one choice also gets the journal's Close button.
    actions = buttons((("accept","Accept"),("giveup","Abandon"),("close","Close")),26,7,632)
    choices = buttons((("menu_0"," "),("menu_1"," ")),26,7,632)
    for action in actions + choices:
        action["hidden"] = True
    content.append(group("group_bottom",0,top+4*line,w,foot,*folio_band(w,foot,bottom=True),
                         *choices,*actions))
    content.append(control("btn_hide",594,12,52,31,"×",caption_size=16))
    viewer=group("quest_viewer",0,0,w,top+4*line+foot,*content)
    marks = "ui/twinlight/waymark.ktx2"
    map_view=sheet("quest_map","Contract map",801,550,[
        node("image","img_map",26,75,385,385,texture="ui/twinlight/vale.ktx2",uv=[0,0,1024,1024]),
        node("image","img_point",0,0,64,64,texture=marks,uv=[0,0,128,128],hidden=True),
        node("image","destination_key",77,477,36,36,texture=marks,uv=[0,0,72,72]),
        label("",119,479,129,32,"Destination",14),
        node("image","player_key",260,483,24,24,texture=marks,uv=[136,0,184,48]),
        label("",290,479,84,32,"You",14),
        portrait(532,83,128),
        dict(multiline("txt_talk",440,231,302,55),align="centre",colour=GOLD),
        scroll("scroll_bar",751,220,18,66,True),
        img("separator",457,291,276,6),
        multiline("txt_map_desc",436,318,321,138),*buttons((("back","Back"),("close","Close")),469,486,304)])
    # Leave the character and the level-up effect visible during a hand-in.
    reward=[]
    for i in range(4):
        reward.append(group(f"group_{i}",24,71+54*i,314,51,cell(f"area_{i}",0,0,"icon",43),
                            label(f"txt_first_{i}",54,3,257,25,""),label(f"txt_second_{i}",54,25,257,20,"")))
    reward.append(group("group_bottom",24,300,314,39,button("btn_close",187,0,127,"Close")))
    # The client hides unused rows and moves the foot to the last visible
    # one. Leave enough space for the two counts in Reed silk.
    completed=[group("group_top",0,0,352,32,img("header_band",0,0,352,32),
                     label("txt_title",12,0,328,32,"",16,"title",GOLD,"centre")),
               group("group_base",0,292,352,6,img("separator",0,0,352,6))]
    for i in range(10):
        completed.append(group(f"group_{i}",0,32+i*26,352,26,img("inset",0,0,352,26),
                               node("image",f"img_msg_{i}",12,1,24,24,
                                    texture="fx/twinlight/ready.ktx2",uv=[0,0,128,128]),
                               label(f"txt_msg_{i}",37,0,278,26,"",15,"ui",0xffebfffa,"centre")))
    # NQP-049 uses the authored root height to position the tracker.
    # The client grows the list with a copy of each tracked title and line.
    tracker=group("quest_tracker",718,164,306,112,
                  group("bar_title",0,0,306,36,img("header_band",0,0,306,36),
                        label("",10,2,101,31,"Contracts",13,"title",GOLD),
                        label("str_title",117,2,43,31,"",12),
                        button("btn_mini",173,2,36,"−"),dict(button("btn_max",173,2,36,"+"),hidden=True),
                        button("btn_close",215,2,82,"Close")),
                  group("bar_list",0,36,306,76,img("inset",0,0,306,72,id="img_middle"),
                        # The runtime draws the fold button after the title.
                        dict(control("btn_line_title",4,1,20,17,">",caption_size=10),
                             tooltip={"literal":"Show or hide progress"},hidden=True),
                        dict(label("txt_line",28,0,274,19,"",11),hidden=True),
                        img("separator",4,70,298,6,id="img_bottom")))
    return [viewer,map_view,sheet("quest_reward","Received",362,364,reward),
            group("quest_complete",0,0,352,298,*completed),tracker]


def crews():
    party=[button("btn_party",16,12,179,"Party roster")]
    for i in range(8):
        y=58+i*47
        party.extend([node("area",f"area_{i}",12,y,283,44,area_kind=0),
                      node("static",f"static_name_{i}",48,y,119,22,[label("name",0,0,117,22,"")]),
                      label(f"txt_level_{i}",169,y,31,22,"",12,align="right"),
                      node("area",f"class_{i}",15,y+3,25,25,area_kind=0),
                      bar(f"progress_hp_{i}",48,y+22,152,7,"health"),bar(f"progress_mp_{i}",48,y+33,152,5,"mana"),
                      button(f"btn_up_{i}",207,y,36,"↑"),button(f"btn_down_{i}",248,y,36,"↓")])
    asking=sheet("party_ask","Party invitation",415,191,[multiline("text_msg",28,67,358,48),
                 *buttons((("ok","Join"),("cancel","Decline")),26,134,364)])
    notice=group("party_ask_bar",25,253,342,49,button("btn_bar",0,4,220," "),label("txt_name",15,5,193,30,""),
                 button("btn_open",229,5,102,"Read"))
    board=[inset(25,147,696,417)]
    filters = (("kind",3), ("zone",2), ("level",3))
    filter_width = 156
    for col,(name,_) in enumerate(filters):
        x=27+col*166
        board.extend([button("btn_"+name,x,68,filter_width,name.capitalize()),
                      label("text_"+name,x,104,filter_width,26,"",align="centre")])
    board.extend(buttons((("search","Find"),("refresh","Refresh")),525,103,195))
    for i in range(12):
        y=181+i*31
        # Empty entries read as ruled lines, leaving the bright edge
        # to the rows a traveller can actually select.
        row = button(f"btn_{i:02}",29,y,683,"")
        blank = img("inset",0,0,683,31,role=3)
        l,t,r,b = blank["uv"]
        blank["uv"] = [l+3,t+3,r-3,b]
        row["children"][3] = blank
        board.append(row)
        for j,(x,w) in enumerate(((42,120),(171,156),(339,354))):
            board.append(label(f"text_{j*12+i:02}",x,y+2,w,26,""))
    for x,title in ((40,"Entry"),(171,"Traveller"),(339,"Message")):board.append(label("",x,148,155,28,title,color=GOLD))
    board.extend([button("btn_page_down",28,580,100,"Previous"),label("string_page",138,580,104,29,"",align="centre"),
                  button("btn_page_up",253,580,100,"Next"),button("btn_exit",611,580,102,"Leave"),
                  *buttons((("auto","Auto"),("invite","Invite"),("whisper","Whisper"),("register","Post"),
                            ("cancel","Withdraw"),("edit","Edit"),("close","Close")),28,628,688)])
    # NQP-070 toggles the whole group. Cover the selected label and
    # any rows under the list while the traveller chooses a filter.
    for i,(name,count) in enumerate(filters):
        h = count*27+14
        board.append(group("filter_"+name,27+i*166,100,filter_width,h,
                           panel("",0,0,filter_width,h),
                           listing("list_"+name,10,7,filter_width-20,h-14),hidden=True))
    dialogs=[]
    for key in ("board_party_dialog","board_seeker_dialog"):
        controls=[label("",27,69,425,27,"Message"),entry("edit_message",26,103,412)]
        if key=="board_party_dialog":
            for i,name in enumerate(("Warrior","Rogue","Mage","Priest")):
                controls.append(control(f"btn_class_{i}",26+105*i,163,100,32,name,"check",True))
        dialogs.append(sheet(key,"Party board entry",470,277,[*controls,*buttons((("ok","Post"),("cancel","Cancel")),165,217,279)]))
    return [group("party",15,128,303,446,inset(0,0,303,446),*party),asking,notice,
            sheet("party_board","Party board",748,689,board),*dialogs]


def windows():
    return {tree["id"]:tree for tree in interactions()+contracts()+crews()}
