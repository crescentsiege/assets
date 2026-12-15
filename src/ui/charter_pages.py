"""Charter Hall rosters, clerk counters, correspondence and crew conversations."""
from siege_register import mark_heading
from layouts import GOLD, cell, control, entry, group, img, inset, label, node, scroll
from contracts import button, listing
from guide_windows import multiline, sheet


def actions(pairs, x, y, width, columns=5):
    step=width//min(columns,len(pairs))
    return [button(key,x+i%columns*step,y+i//columns*37,step-5,title)
            for i,(key,title) in enumerate(pairs)]


def picture(key,x,y,size,asset="rank"):
    return node("image",key,x,y,size,size,texture=f"ui/charter/{asset}.ktx2",uv=[0,0,32,32])


def clan_pages():
    result=[]
    for key,title in (("clan","Charter roll"),("clan_alt","Alliance charter")):
        body=[picture("img_symbol",29,74,48)]
        for i,asset in enumerate(("rank","keys","reed")):
            body.append(dict(picture(f"image_grade0{i}",86,76,38,asset),hidden=True))
        for i,key_id in enumerate(("Text_ClansName","Text_clan_Duty","Text_clan_MemberCount","Text_ClansGrade")):
            body.append(label(key_id,139+i%2*254,69+i//2*28,249,28,"",14))
        body += [multiline("text_notice",30,144,605,52),inset(24,207,642,194)]
        for x,w,field,heading in ((32,133,"Grade","Duty"),(171,206,"ChrID","Member"),(384,84,"Level","Level"),(480,148,"Job","Calling")):
            body += [label("",x,212,w,24,heading,12,"title",GOLD),listing("List_clan_"+field,x,241,w,146)]
        body += [scroll("scrollbar_list",640,238,18,151,True)]
        body += actions((("btn_clan_refresh","Refresh"),("btn_clan_admit","Admit"),("Btn_clan_Appoint","Appoint"),
                         ("Btn_clan_Remove","Remove"),("btn_clan_whisper","Whisper"),("btn_Clan_party","Invite to crew"),
                         ("Btn_clan_transfer","Transfer"),("btn_union","Alliance"),("btn_clan_save","Donate"),
                         ("btn_clan_point","Points")),26,421,643)
        result.append(sheet(key,title,694,515,body))
    for key,title in (("alliance_leader","Alliance office"),("alliance_member","Alliance roll")):
        body=[picture("img_symbol",30,72,48)]
        for i,field in enumerate(("text_knightsname","text_membercount","text_knights_duty","text_knightsgrade")):
            body.append(label(field,97+i%2*232,69+i//2*27,226,24,""))
        body += [inset(25,145,580,174),listing("list_member",38,158,350,140),listing("list_count",403,158,175,140)]
        body += actions((("btn_refresh","Refresh"),("btn_union_chat","Alliance chat"),("btn_knights_chat","Clan chat"),
                         ("btn_knights","Charter"),("btn_knights_admit","Admit"),("btn_remove","Remove"),
                         ("btn_knights_join","Join"),("btn_knights_leave","Leave")),26,339,581,4)
        result.append(sheet(key,title,634,435,body))
    transfer=[multiline("text_info",26,69,441,53)]
    for i in range(3):
        transfer.extend([button(f"btn_{i}",28,132+i*42,424,""),label(f"text_{i}",45,132+i*42,385,29,"")])
    result += [sheet("clan_transfer","Transfer the charter",483,337,transfer+actions((("btn_confirm","Confirm"),("btn_close","Close")),142,275,313)),
               sheet("clan_name","Found a charter",434,242,[multiline("Text_Message",28,70,377,45),entry("Edit_Clan",29,121,374),
                      *actions((("btn_yes","Register"),("btn_no","Cancel")),122,181,282)]),
               sheet("clan_points","National point donation",477,263,[label("text_realm",30,66,407,31,""),label("text_clan",30,102,407,31,""),
                      entry("edit_point",31,151,192),*actions((("btn_save","Donate"),("btn_close","Close")),151,205,293)]),
               sheet("clan_donations","Donation register",554,376,[inset(24,68,505,223),listing("List_clan_ID",37,82,279,193),
                      listing("List_clan_Point",331,82,147,192),scroll("scrollbar_list",496,80,18,194,True),
                      *actions((("btn_confirm","Confirm"),("btn_close","Close")),210,311,319)]),
               sheet("clan_points_menu","Charter points",502,167,actions((("btn_method","Method"),("btn_list","Register"),("btn_cancel","Close")),25,87,455)),
               sheet("clan_points_method","Donation method",509,216,
                     actions((("btn_autosave","Automatic"),("btn_freesave","Manual")),32,72,444)+
                     actions((("btn_confirm","Confirm"),("btn_close","Close")),159,153,318))]
    return result


def contacts():
    result=[sheet("friends","Contacts",627,388,[label("",28,66,280,29,"Friends",15,"title",GOLD),label("",328,66,240,29,"Blocked",15,"title",GOLD),
                  inset(20,100,297,174),listing("List_Friends",30,109,251,154),scroll("scrollbar_list",287,110,18,150,True),
                  inset(322,100,281,174),listing("List_Blocked",333,109,259,154),
                  *actions((("Btn_Add","Add friend"),("Btn_Delete","Remove"),("Btn_Whisper","Whisper"),("Btn_Party","Invite"),
                            ("Btn_Refresh","Refresh"),("Btn_Block","Block"),("Btn_Unblock","Unblock")),24,289,581,4)])]
    # CSC-101 shrinks the menu by the image height for each unused row.
    # Keep the artwork, hit rectangles and row spacing on that same grid.
    rows=[]
    step=27
    height=16*step
    for i in range(16):
        rows.extend([img("header_band",0,step*i,202,step,id=f"img_dynamic{i:02}"),
                     control(f"btn_dynamic{i:02}",0,step*i,202,step," ")])
    result.append(group("player_menu",0,0,220,28+height+31,img("header_band",8,3,202,20,id="img_head"),
                        group("base_dynamic",8,28,202,height,*rows),
                        group("base_default",8,28+height,202,31,button("btn_message",0,0,202,"Whisper")),styles=["hide_on_move"]))
    result.append(sheet("whisper_open","Private letter line",480,325,[
        button("btn_bar",27,66,220," "),label("exit_id",40,68,185,27,""),button("btn_hide",274,66,76,"Fold"),
        button("btn_close",362,66,86,"Close"),multiline("exit_chat",30,112,385,106),scroll("scroll",428,111,18,109,True),
        entry("edit_chat",27,247,307),button("btn_chat",345,250,105,"Send")]))
    result.append(group("whisper_folded",15,300,326,45,button("btn_bar",3,4,220," "),label("exit_id",12,4,191,28,""),
                        button("btn_open",233,4,86,"Read")))
    return result


def correspondence():
    tabs=actions((("btn_receive_item","Received"),("btn_remove_item","Withdraw"),("btn_mailsend","Write"),("btn_close","Close")),24,64,655)
    groups=[]
    for delete in (False, True):
        lines=[]
        for i in range(8):
            controls=[node("area","area_remove_mail" if delete else "area_mail",0,0,633,35,area_kind=0)]
            if delete:controls.append(control("btn_check",3,5,24,24,"","check",True))
            fields=(("str_remove_subject","str_remove_sender","str_remove_date") if delete else
                    ("str_subject","str_sendretext","str_date"))
            for x,w,field in zip((45,257,424),(202,156,103),fields):
                controls.append(label(field,x,2,w,29,""))
            controls.extend([cell("area_remove_item" if delete else "area_item",596,0,"icon",32),
                             label("str_eliminateday",530,3,64,28,"",10)])
            if not delete:controls.append(label("str_count",595,17,28,15,"",9,align="right"))
            lines.append(group(("group_remove_mail" if delete else "group_mail")+f"{i:02}",7,12+i*35,632,34,*controls))
        if delete:
            lines+=actions((("btn_remove_check_all","Select all"),("btn_remove_pre","Previous"),("btn_remove_next","Next"),
                            ("btn_remove_delete","Remove")),8,338,636)
            lines.append(label("str_remove_page",16,298,210,31,""))
        else:
            lines+=actions((("btn_pre","Previous"),("btn_next","Next")),350,325,289)
            lines.extend([label("str_page",17,302,178,29,""),label("str_mailcount",17,337,248,27,"")])
        groups.append(group("group_remove_item" if delete else "group_receive_item",24,113,653,389,
                            inset(0,0,650,295),*lines,hidden=delete))
    compose=[label("",13,6,93,29,"To"),entry("edit_receivername",107,4,307),
             button("btn_address_list",427,6,191,"Address book"),label("",13,56,92,29,"Subject"),entry("edit_subject",107,51,512),
             dict(entry("edit_text",12,108,578),rect=[12,108,590,214],multi_line=True,max_bytes=512),
             scroll("scroll",603,106,18,112,True),cell("area_item",12,239,"bag",44),cell("area_sendmoney",84,239,"icon",44),
             label("str_count",13,259,39,21,"",10),label("str_mymoney",146,233,219,29,""),label("str_sendmoney",373,233,243,29,""),
             label("str_mailmoney",146,268,385,29,""),button("btn_mailsend",475,328,147,"Post letter")]
    groups.append(group("group_mailsend",24,113,653,389,*compose,hidden=True))
    reader=[label("str_mailsubject",30,64,500,35,"",17,"title",GOLD),label("str_sendername",30,106,477,26,""),
            multiline("str_mailtext",31,152,467,139),scroll("scroll",509,150,18,140,True),cell("area_mailitem",31,316,"icon",43),
            label("str_itemcount",32,337,38,17,"",9),label("str_mailmoney",90,319,410,28,""),
            *actions((("btn_receive_item","Collect"),("btn_remove","Delete"),("btn_remail","Reply"),("btn_close","Close")),24,390,509)]
    return [sheet("mail","Charter post",709,530,tabs+groups),sheet("mail_read","Open letter",560,449,reader),
            sheet("mail_alarm","Post horn",414,213,[label("str_username",29,66,356,30,""),multiline("str_text",29,103,356,52),
                  button("btn_ok",274,156,105,"Read")]),sheet("mail_address","Address book",349,313,
                  [listing("list_address",26,69,295,215)])]


def rooms():
    nickname=[sheet("name_change","Register a new name",446,253,[multiline("text_explanation",28,71,388,66),
              entry("edit_id",29,140,386),*actions((("btn_ok","Register"),("btn_cancel","Cancel")),111,193,304)])]
    for key,title,choices in (("name_change_ok","Registry reply",(("btn_ok","Close"),)),
                              ("name_change_confirm","Confirm new name",(("btn_ok","Confirm"),("btn_cancel","Cancel")))):
        nickname.append(sheet(key,title,414,202,[multiline("text_01",29,66,355,58),*actions(choices,87,140,296)]))
    room_actions = actions((("btn_secret_change","Change code"),("btn_small","Fold"),("btn_cancel","Leave room")),26,447,581)
    room_actions[0]["children"][-1]["id"] = "text_btn_secret"
    room=[img("header_band",24,65,625,33,id="img_room_name_bg"),label("text_room_name",35,66,363,29,""),
          label("text_user_now_count",419,67,201,27,""),img("separator",23,105,622,5,id="img_move"),
          multiline("text_chat",30,129,392,173),scroll("scr_main",431,127,18,177,True),
          multiline("exit_user_name",465,129,132,173),scroll("scr_id",615,127,18,177,True),
          entry("edit_chat",28,325,413),label("text_name",465,328,158,30,""),img("inset",27,381,386,51,id="img_seret_bg"),
          label("text_secret",37,388,79,29,"Code"),entry("exit_room_secret",118,387,155,True),
          img("separator",609,479,25,5,id="img_size_change"),*room_actions]
    return nickname+[sheet("room","Crew room",675,501,room),
            sheet("room_create","Open a crew room",463,301,[label("",26,72,121,29,"Room name"),entry("edit_room_name",152,65,279),
                  label("",26,126,121,29,"Capacity"),entry("edit_limit",152,122,91),label("",26,177,121,29,"Passcode"),
                  entry("edit_password",152,172,279,True),*actions((("btn_ok","Create"),("btn_cancel","Cancel")),149,241,283)]),
            sheet("room_enter","Enter crew room",448,245,[label("str_room_name",28,64,387,32,""),img("inset",27,108,389,60,id="img_secret_bg"),
                  label("text_secret",37,122,113,27,"Passcode"),entry("edit_secret_num",159,117,243,True),
                  *actions((("bt_ok","Enter"),("bt_cancel","Cancel")),147,183,269)]),
            group("room_title",0,0,244,40,img("emblem.lunar",4,5,28,28,id="img_secret"),label("str_room_name",41,3,192,32,"")),
            sheet("room_menu","Room member",448,157,actions((("btn_add_friend","Add friend"),("btn_wisper","Whisper"),("btn_out","Remove")),25,85,402))]


def windows():
    return {tree["id"]:tree for tree in clan_pages()+contacts()+correspondence()+rooms()+status_pages()+cloak_counter()}


def standings(window, title):
    sections=[]
    for i,(nation,heading) in enumerate((("accord","Lunar Accord"),("dominion","Solar Dominion"))):
        cells=[label("",13,6,396,31,heading,17,"title",GOLD),inset(0,46,427,307)]
        for n in range(9):
            y=54+n*31+(15 if n==8 else 0)
            cells.extend([label(f"{nation}_place_{n}",9,y,30,24,"",11),
                          dict(picture(f"{nation}_mark_{n}",43,y,21),hidden=True),
                          label(f"{nation}_name_{n}",74,y,130,24,"",11),
                          label(f"{nation}_clan_{n}",210,y,122,24,"",11),
                          label(f"{nation}_score_{n}",340,y,77,24,"",11,align="right")])
        sections.append(group(nation,24+i*441,74,427,360,*cells))
    return sheet(window,title,916,457,sections)


def status_pages():
    tabs=[button("btn_page",24,63,135,"Traveller"),button("btn_friends",172,63,135,"Contacts"),
          button("btn_close",546,63,119,"Close")]
    for key in ("btn_clan","btn_knights","btn_clan_active","btn_knights_active"):
        tabs.append(dict(button(key,318,63,200,"Charter"),hidden=key!="btn_clan"))
    page=[inset(25,70,625,328)]
    for i,key in enumerate(("name","calling","level","health","mana","burden","purse")):
        page.append(label("value_"+key,49,84+i*41,351,33,"",15))
    page.append(label("value_points",407,84,220,33,"",14))
    for i,key in enumerate(("strength","agility","intellect","spirit")):
        y=132+i*52
        page.append(label("value_"+key,407,y,166,33,"",14))
        page.append(button("raise_"+key,581,y,43,"+"))
    return [sheet("status","Traveller register",694,110,tabs),sheet("status_page","Traveller",678,426,page),
            standings("charter_standings","Company standings"),standings("national_standings","National honours"),
            standings("monthly_standings","This month’s honours")]


def cloak_counter():
    offer=sheet("cloak_list","Charter clothier",482,199,actions((("btn_mantle","Cloaks"),("btn_application","Register seal"),
                ("btn_close","Close")),26,96,435))
    fields=[]
    for i,asset in enumerate(("tide-key","ember-wheel")):
        y=83+93*i
        fields += [button(f"btn_cloak{i}",26,y,136,"Choose"),node("image",f"img_cloak{i}",177,y,68,68,
                   texture=f"item/cloaks/{asset}.ktx2",uv=[0,0,512,512]),
                   label(f"text_name{i}",261,y,267,29,"",15,"title"),label(f"text_price{i}",261,y+34,266,27,"")]
    for i,title in enumerate(("Reed","Indigo","Copper","Limestone")):
        fields.append(control(f"btn_colour{i}",26+i*125,303,118,30,title,"tab",True))
    fields += [label("text_grade",28,280,206,30,""),label("text_page",244,280,124,30,"",align="centre"),
               *actions((("btn_prev","Previous"),("btn_next","Next"),("btn_buy","Purchase"),("btn_close","Close")),23,347,510)]
    return [mark_heading(offer),mark_heading(sheet("cloak_shop","Cloak register",560,410,fields))]
