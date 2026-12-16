"""Contract, conversation and crew windows for the ferry route."""
from layouts import GOLD, bar, cell, control, entry, group, img, inset, label, node, scroll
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
    return dict(img("portrait", x, y, size, size, id="img_npc"), hidden=True)


def interactions():
    result = []
    for long in (False,True):
        key = "npc_dialogue_menu" if long else "npc_dialogue"
        h = 632 if long else 391
        content = [img("seal",34,76,70,70), portrait(34,76,70),label("txt_title",122,66,470,38,"",17,"title",GOLD),
                   multiline("txt_talk",122,109,432,80),scroll("scroll" if long else "scroll_bar",572,99,18,93,True)]
        for i in range(14 if long else 2):
            x=28+286*(i%2) if long else 28
            y=207+46*(i//2 if long else i)
            name=f"group_menu_{i}" if long else f"group_{i}"
            choice=control(f"btn_{i}" if long else f"btn_normal_{i}",0,0,279 if long else 561,35," ","primary" if i==0 else "button",caption_size=11 if long else 14)
            content.append(group(name,x,y,279 if long else 561,35,choice))
        content.extend([img("separator",29,h-87,560,6,id="img_bottom"),button("btn_close",462,h-62,126,"Close")])
        result.append(sheet(key,"Conversation",620,h,content))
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
    content = [label("recipient",23,66,89,22,"Report to",13,"ui",GOLD,"centre"),
               dict(portrait(27,91,80),uv=[0,0,128,128]),
               button("btn_npc",26,180,83,"Location"),
               label("txt_title",118,69,509,33,"",18,"title",GOLD),
               multiline("txt_note",118,109,496,104),scroll("scroll",633,89,18,111,True),
               group("group_middle",26,224,628,25,label("",5,0,289,24,"Required",14,"title",GOLD),
                     label("",320,0,287,24,"Reward",14,"title",GOLD))]
    for i in range(4):
        row=[]
        for x,side in ((0,"needs"),(319,"return")):
            row.extend([node("area",f"area_{side}_{i}",x,0,40,40,area_kind="icon"),label(f"txt_{side}_first_{i}",x+48,0,160,20,""),
                        label(f"txt_{side}_second_{i}",x+48,20,165,19,"",10),
                        button(f"btn_{side}_{i}",x+220,5,75,"Details")])
        row.append(label(f"txt_needs_count_{i}",0,22,36,16,"",9,align="right"))
        content.append(group(f"group_{i}",29,258+49*i,628,46,*row))
        content.extend([dict(img("emblem.lunar",31,252+49*i,17,17,id=f"img_tag_{i+1}"),hidden=True),
                        dict(img("header_band",31,252+49*i,17,17,id=f"img_shade_{i+1}"),hidden=True)])
    content.append(group("group_bottom",26,475,632,80,*buttons((("menu_0"," "),("menu_1"," ")),0,0,632),
                         *buttons((("accept","Accept"),("giveup","Abandon"),("close","Close")),0,42,632)))
    content.append(button("btn_hide",552,12,103,"Minimize"))
    viewer=sheet("quest_viewer","Contract",682,574,content)
    marks = "ui/twinlight/waymark.ktx2"
    map_view=sheet("quest_map","Contract map",801,550,[
        node("image","img_map",26,75,385,385,texture="ui/twinlight/vale.ktx2",uv=[0,0,1024,1024]),
        node("image","img_point",0,0,32,56,texture=marks,uv=[0,0,64,112],hidden=True),
        node("image","destination_key",82,479,32,32,texture=marks,uv=[0,0,64,64]),
        label("",119,479,129,32,"Destination",14),
        node("image","player_key",260,483,24,24,texture=marks,uv=[72,0,120,48]),
        label("",290,479,84,32,"You",14),
        dict(portrait(532,83,128),uv=[0,0,128,128]),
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
    party=[button("btn_party",16,12,179,"Crew roster")]
    for i in range(8):
        y=58+i*47
        party.extend([node("area",f"area_{i}",12,y,283,44,area_kind=0),
                      node("static",f"static_name_{i}",48,y,119,22,[label("name",0,0,117,22,"")]),
                      label(f"txt_level_{i}",169,y,31,22,"",12,align="right"),
                      node("area",f"class_{i}",15,y+3,25,25,area_kind=0),
                      bar(f"progress_hp_{i}",48,y+22,152,7,"health"),bar(f"progress_mp_{i}",48,y+33,152,5,"mana"),
                      button(f"btn_up_{i}",207,y,36,"↑"),button(f"btn_down_{i}",248,y,36,"↓")])
    asking=sheet("party_ask","Crew invitation",415,191,[multiline("text_msg",28,67,358,48),
                 *buttons((("ok","Join"),("cancel","Decline")),26,134,364)])
    notice=group("party_ask_bar",25,253,342,49,button("btn_bar",0,4,220," "),label("txt_name",15,5,193,30,""),
                 button("btn_open",229,5,102,"Read"))
    board=[inset(25,147,696,417)]
    for col,(name,w) in enumerate((("kind",194),("zone",194),("level",146))):
        x=27+col*206
        board.extend([button("btn_"+name,x,68,w,name.capitalize()),label("text_"+name,x,104,w,26,"")])
    board.extend(buttons((("search","Find"),("refresh","Refresh")),525,103,195))
    for i in range(12):
        y=181+i*31
        board.append(button(f"btn_{i:02}",29,y,683,""))
        for j,(x,w) in enumerate(((42,120),(171,156),(339,354))):
            board.append(label(f"text_{j*12+i:02}",x,y+2,w,26,""))
    for x,title in ((40,"Entry"),(171,"Traveller"),(339,"Message")):board.append(label("",x,148,155,28,title,color=GOLD))
    board.extend([button("btn_page_down",28,580,100,"Previous"),label("string_page",138,580,104,29,"",align="centre"),
                  button("btn_page_up",253,580,100,"Next"),button("btn_exit",611,580,102,"Leave"),
                  *buttons((("auto","Auto"),("invite","Invite"),("whisper","Whisper"),("register","Post"),
                            ("cancel","Withdraw"),("edit","Edit"),("close","Close")),28,628,688)])
    for i,(name,w) in enumerate((("kind",194),("zone",194),("level",146))):
        board.append(dict(listing("list_"+name,27+i*206,100,w,168),hidden=True))
    dialogs=[]
    for key in ("board_party_dialog","board_seeker_dialog"):
        controls=[label("",27,69,425,27,"Message"),entry("edit_message",26,103,412)]
        if key=="board_party_dialog":
            for i,name in enumerate(("Warrior","Rogue","Mage","Priest")):
                controls.append(control(f"btn_class_{i}",26+105*i,163,100,32,name,"check",True))
        dialogs.append(sheet(key,"Crew board entry",470,277,[*controls,*buttons((("ok","Post"),("cancel","Cancel")),165,217,279)]))
    return [group("party",15,128,303,446,inset(0,0,303,446),*party),asking,notice,
            sheet("party_board","Crew board",748,689,board),*dialogs]


def windows():
    return {tree["id"]:tree for tree in interactions()+contracts()+crews()}
