"""The field atlas and minimap share the same three objective indices."""
CHARTS = ((2, 1, "Twinlight Vale", 1024),)
from layouts import group, panel, label, img, node, control, inset, entry, scroll, GOLD, MUTED, trim

CHART = "ui/twinlight/vale.ktx2"
FORTS = ((5,"Reedcut",132),(0,"Crown",256),(6,"Kiln",380))


def area(name,x,y,w,h):
    return node("area",name,x,y,w,h,area_kind=0)


def overlay(size):
    side=round(size*24/512)
    return group("war_marks",0,0,size,size,*(
        area(f"a{index:02}",(size-side)//2,round(z*size/512)-side//2,side,side)
        for index,_,z in FORTS),hidden=True)


def notes_tip():
    return group("grp_note_tip",14,50,184,32,inset(0,0,184,32),
                 label("txt_note",8,2,168,28,""),hidden=True)


def totals(x,y,width):
    out=[label("",x,y,width,23,"Holds  /  Score",12,color=GOLD)]
    for i,name in enumerate(("Accord","Dominion"),1):
        line=y+23*i
        out.extend([label("",x,line,width-65,22,name,11),label(f"total_{i}",x+width-65,line,30,22,"",align="centre"),
                    label(f"score_{i}",x+width-32,line,30,22,"",align="centre")])
    return group("standing",0,0,x+width,y+75,*out,hidden=True)


def minimap():
    # Leave the first 38 pixels for the available-contract strip (WKC-050).
    # A square inset and a side strip fit above the tracker even at 768 px.
    size, w, h = 100, 302, 110
    chart = group("Group_MiniMap", 5, 5, size, size,
                  node("image", "Img_MiniMap", 0, 0, size, size, texture=CHART, uv=[0,0,1024,1024]),
                  node("image", "Img_MiniMapBackground", 0, 0, size, size,
                       texture="ui/front/owners.ktx2", uv=[0,0,1,1]))
    actions = group("Group_Toggle", 0, 0, w, h,
                    dict(control("btn_minimize", 269, 5, 26, 24, "−"), tooltip={"literal":"Hide minimap  [N]"}),
                    control("Btn_ZoomOut", 114, 76, 32, 28, "−"),
                    control("Btn_ZoomIn", 149, 76, 32, 28, "+"),
                    dict(control("btn_globalmap", 187, 76, 108, 28, "Map  [M]"),
                         tooltip={"literal":"Full map  [M]"}))
    alpha = node("slider", "scroll_alpha", 208, 42, 86, 17,
                 [img("track_h",0,5,86,7),img("thumb_h",0,0,15,17,1)],vertical=False)
    return group("minimap", 716, 42, w, h, trim("map"),
                 label("str_zoneid", 114, 5, 153, 25, "", 13, "title", GOLD),
                 chart, area("area_notes", 5, 5, size, size), actions,
                 label("Text_Position", 114, 35, 90, 28, "", 12), alpha, notes_tip())


def vale_key():
    # Sample the actual atlas symbols, so the key shows the same silhouettes
    # and colours as the map. The bottom edge clears both pop-up lists.
    entries = [
        ('Bellrest', 'Village centre', (530,530,15)),
        ('Glasswater', 'West road', (120,498,21)),
        ('Crown Elm', 'East road', (838,464,20)),
        ('Split Crown', 'North road', (512,206,20)),
        ('Red pennants', 'Tavi · one light', (0,0,64,64)),
        ('Blue pennants', 'Moths · two lights', (64,0,128,64)),
        ('Indigo stall', 'Pella · west road', (426,485,13)),
        ('Green cottage', 'Sen · west market', (428,458,16)),
        ('East forge', 'Orin · east road', (600,552,16)),
        ('Scout’s awning', 'Nara · northeast', (612,422,16)),
        ('Field dressings', 'Ves · southwest', (438,582,16)),
        ('Store items', 'Enna · southeast', (580,586,16)),
        ('Turn lamps', 'West and north', (499,414,15)),
    ]
    rows = [label("",0,0,176,26,"Map key",15,"title",GOLD,align="centre"),
            img("separator",6,27,164,6)]
    step = 31
    for i,(name,hint,symbol) in enumerate(entries):
        top = 33+i*step
        if len(symbol) == 4:
            mark = node("image","",7,top+1,28,28,
                        texture="ui/twinlight/pennants.ktx2",uv=list(symbol))
        else:
            x,z,r = symbol
            mark = node("image","",8,top+2,26,26,texture=CHART,uv=[x-r,z-r,x+r,z+r])
        rows.extend((img("slot.normal",6,top,30,30),mark,
                     label("",49,top,126,17,name,12),
                     label("",49,top+17,126,14,hint,10,color=MUTED)))
    return group("vale_key",510,119,176,33+step*len(entries),*rows)


def world_map():
    size=480
    field=group("field",20,56,size,size,node("image","chart",0,0,size,size,texture=CHART,uv=[0,0,1024,1024]),
                area("ground",0,0,size,size),overlay(size))
    maps={1: CHART}
    pages=[]
    cards=[label("",10,0,440,34,"Field charts",18,"title",GOLD)]
    for i,(page,zone,title,side) in enumerate(CHARTS):
        x,y=(i%2)*236+5,(i//2)*68+46
        texture=maps[zone]
        # Both court instances use the survey plan, without the callout frame.
        uv=([0,0,1024,1024] if page==2 else [0,0,512,512]) if side else [15,67,183,183]
        target,highlight=("weir","highlight") if page==2 else (f"to_{zone}",f"over_{zone}")
        cards.extend([
            panel("",x,y,228,62),
            dict(img("header_band",x+2,y+2,224,58,id=highlight),hidden=True),
            node("image","",x+9,y+(9 if side else 16),44,44 if side else 30,texture=texture,uv=uv),
            label("",x+62,y+4,162,53,title,12,"title"),
            area(target,x,y,228,62),
        ])
        if page!=2:
            top,height=(0,size) if side else (75,330)
            pages.append(group(f"chart_{zone}",20,56,size,size,
                               node("image","chart",0,top,size,height,texture=texture,uv=uv),
                               area("ground",0,top,size,height),hidden=True))
    world=group("index",20,56,size,size,*cards,hidden=True)
    listing=group("grp_page_list",502,94,198,462,panel("",0,0,198,462),
                  node("list","list_pages",9,10,180,442,font={"role":"ui","size":11}),hidden=True)
    # HLP-067 scrolls by the number of row controls. The fifteen Vale
    # entries fit on one page with room for a full-height click target.
    finder=group("grp_finder",502,117,198,439,panel("",0,0,198,439),
                 *(label(f"txt_find_{i}",10,10+26*i,158,26,"",11) for i in range(16)),
                 scroll("scroll",171,8,18,423,True),hidden=True)
    editor=group("grp_note_edit",140,168,380,126,panel("",0,0,380,126),
                 entry("edit_note",14,15,288),control("btn_kind",306,16,60,30,"Kind"),
                 *(control("btn_"+key,10+i*60,72,58,28,text) for i,(key,text) in enumerate(
                     (("save","Save"),("revise","Revise"),("send","Send"),("cancel","Cancel"),("delete","Delete"),("close_edit","Close")))),hidden=True)
    kind=group("grp_kind",150,298,126,40,control("btn_kind_0",4,4,116,32,"Field note"),hidden=True)
    message=group("grp_msg",170,210,316,96,panel("",0,0,316,96),label("txt_msg",12,6,292,42,""),
                  control("btn_msg_ok",106,56,104,29,"OK"),hidden=True)
    return group("world_map",157,92,710,577,panel("frame",0,0,710,577,37),
                 label("txt_page",48,9,550,34,"",21,"title",GOLD),control("btn_close",654,9,43,30,"×"),
                 world,field,*pages,area("area_notes",20,56,size,size),vale_key(),totals(517,332,160),
                 node("image","",35,546,16,16,texture="ui/twinlight/resident.ktx2",uv=[0,0,16,16]),
                 label("",59,540,434,28,"Point at a dot for a name. Choose Find to mark a location.",11),
                 control("btn_page_list",506,56,92,32,"Charts"),control("btn_finder",603,56,92,32,"Find"),
                 label("txt_finder",508,89,185,26,"",11,align="centre"),
                 listing,finder,notes_tip(),editor,kind,message)
