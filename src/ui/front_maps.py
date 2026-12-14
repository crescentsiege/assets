"""The field atlas and minimap share the same three objective indices."""
from zone_pages import CHARTS, rows
from layouts import group, panel, label, img, node, control, inset, entry, scroll, GOLD

CHART = "ui/front/upper-weir.ktx2"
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
    size=204
    map_group=group("Group_MiniMap",12,43,size,size,
                    node("image","Img_MiniMap",0,0,size,size,texture=CHART,uv=[0,0,1024,1024]),
                    node("image","Img_MiniMapBackground",0,0,size,size,texture="ui/front/owners.ktx2",uv=[0,0,1,1]),
                    node("image","war_view",0,0,size,size,texture=CHART,uv=[0,0,1024,1024],hidden=True),
                    overlay(size))
    actions=group("Group_Toggle",0,0,228,378,control("btn_minimize",194,9,24,24,"−"),
                  control("Btn_ZoomOut",12,249,27,25,"−"),control("Btn_ZoomIn",41,249,27,25,"+"),
                  control("btn_globalmap",71,249,68,25,"Atlas"),control("flags",142,249,74,25,"Flags",toggle=True))
    alpha=node("slider","scroll_alpha",132,276,79,17,[img("track_h",0,5,79,7),img("thumb_h",0,0,15,17,1)],vertical=False)
    return group("minimap",782,14,228,378,panel("frame",0,0,228,378,28),
                 label("str_zoneid",18,7,173,25,"",12,"title",GOLD),map_group,area("area_notes",12,43,size,size),actions,
                 label("Text_Position",13,275,112,20,"",10),alpha,totals(17,298,194),notes_tip())


def world_map():
    size=480
    field=group("field",20,56,size,size,node("image","chart",0,0,size,size,texture=CHART,uv=[0,0,1024,1024]),
                area("ground",0,0,size,size),overlay(size))
    maps={z["id"]:z["minimap"] for z in rows("zones")}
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
    listing=group("grp_page_list",502,94,198,349,panel("",0,0,198,349),
                  node("list","list_pages",9,10,180,329,font={"role":"ui","size":11}),hidden=True)
    finder=group("grp_finder",502,117,198,406,panel("",0,0,198,406),
                 *(label(f"txt_find_{i}",10,10+12*i,158,12,"",8) for i in range(32)),
                 scroll("scroll",171,8,18,390,True),hidden=True)
    editor=group("grp_note_edit",140,168,380,126,panel("",0,0,380,126),
                 entry("edit_note",14,15,288),control("btn_kind",306,16,60,30,"Kind"),
                 *(control("btn_"+key,10+i*60,72,58,28,text) for i,(key,text) in enumerate(
                     (("save","Save"),("revise","Revise"),("send","Send"),("cancel","Cancel"),("delete","Delete"),("close_edit","Close")))),hidden=True)
    kind=group("grp_kind",150,298,126,40,control("btn_kind_0",4,4,116,32,"Field note"),hidden=True)
    message=group("grp_msg",170,210,316,96,panel("",0,0,316,96),label("txt_msg",12,6,292,42,""),
                  control("btn_msg_ok",106,56,104,29,"OK"),hidden=True)
    guide=group("legend",517,166,163,145,label("",0,0,163,30,"Crossings",15,"title",GOLD),
                *(label("",0,40+31*i,163,25,name,13) for i,(_,name,_) in enumerate(FORTS)),hidden=True)
    return group("world_map",157,92,710,577,panel("frame",0,0,710,577,37),
                 label("txt_page",48,9,550,34,"",21,"title",GOLD),control("btn_close",654,9,43,30,"×"),
                 world,field,*pages,area("area_notes",20,56,size,size),guide,totals(517,332,160),
                 control("btn_page_list",506,56,92,32,"Charts"),control("btn_finder",603,56,92,32,"Find"),
                 label("txt_finder",508,89,185,26,"",10,align="centre"),control("flags",519,530,158,33,"Show standards",toggle=True),
                 listing,finder,notes_tip(),editor,kind,message)
