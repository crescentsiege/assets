"""Rasterise the authored layout rectangles, role images and supplied font faces at native scale."""
import argparse,json,os,sys,tempfile,tomllib
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageChops,ImageColor,ImageDraw,ImageFont
import review_a1 as viewer
from review_a3_sets import DEST
sys.path.insert(0,str(viewer.ROOT/"src/ui"))
CANVAS=(1024,768)
P=viewer.PACKAGE

def index(folder,title,lines):
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"REVIEW.md").write_text("# "+title+"\n\n"+"\n".join(lines)+"\n")
    for p in folder.iterdir():
        p.chmod(0o755 if p.is_dir() else 0o644)

def icons():
    files=sorted((P/"ui/icons").glob("*.png"))
    folder=DEST/"ui-icons";folder.mkdir(parents=True,exist_ok=True)
    im=Image.new("RGB",(920,61+((len(files)+5)//6)*100),"#192d31");d=ImageDraw.Draw(im)
    d.text((15,14),"Bellwater · inventory and skill icons",font=viewer.font(24),fill="#e6d5ad")
    for i,p in enumerate(files):
        with Image.open(p) as ico:
            assert ico.size==(32,32)
            x=12+i%6*150;y=57+i//6*100
            im.paste(ico,(x,y));im.paste(ico.resize((64,64),Image.Resampling.NEAREST),(x+41,y))
            d.text((x,y+67),p.stem,font=viewer.font(12),fill="#ecdfc8")
    im.save(folder/"icons.png")
    index(folder,"Starter icons",[f"{len(files)} distinct RGBA textures, 32×32 px each. Zero mesh triangles. Left examples show native pixels, right examples show the same art at 2×.", "", "[Complete icon contact sheet](icons.png)"])

def widgets(target,atlas):
    from night_brass import regions
    items=regions()
    w=1010;row=0;y=64;x=17;last=None
    panels=[]
    for name,box in items.items():
        tw=max(108,box[2]-box[0]+8);th=box[3]-box[1]
        if x+tw>w-10:x=17;y+=row+35;row=0
        panels.append((name,box,x,y));x+=tw+13;row=max(row,th)
    im=Image.new("RGB",(w,y+row+43),"#18292f");d=ImageDraw.Draw(im)
    d.text((15,13),"Bellwater · interface states at 1×",font=viewer.font(26),fill="#e4c28b")
    for name,box,x,y in panels:
        cut=atlas.crop(box);im.paste(cut,(x,y),cut)
        d.text((x,y+cut.height+3),name,font=viewer.font(11),fill="#e2dfcf")
    im.save(target)
    return len(items)
def view_character(folder,asset,scale):
    name="figure"
    viewer.capture((name,folder,asset,"idle",7,22,(0.,.98,.005),4.52,2,(365,560)))
    with Image.open(folder/(name+".png")) as raw:im=raw.convert("RGB")
    delta=ImageChops.difference(im,Image.new("RGB",im.size,im.getpixel((0,0))))
    # The viewer clears to an even background. Only the mounted figure belongs in the scene viewport.
    mask=delta.convert("L").point(lambda v:min(255,v*60))
    rgba=im.convert("RGBA");rgba.putalpha(mask);rgba=rgba.crop(mask.getbbox())
    return rgba.resize((int(rgba.width*scale/rgba.height),scale),Image.Resampling.LANCZOS)
def render(root,faces,samples=None,scene=None,scale=1):
    im=Image.new("RGBA",(CANVAS[0]*scale,CANVAS[1]*scale),"#15292e")
    @lru_cache(maxsize=None)
    def font(role,size):
        face=faces/("notoserif" if role=="title" else "notosans")/"regular.ttf"
        f=ImageFont.truetype(str(face),max(1,round(size*scale*96/72)))
        return f
    @lru_cache(maxsize=None)
    def tex(name):
        with Image.open((P/name).with_suffix(".png")) as opened:return opened.convert("RGBA")
    samples=samples or {}
    if "@world" in samples:
        im.paste(samples["@world"].resize(im.size,Image.Resampling.LANCZOS))
    def composite_scene():
        cut,pos=scene
        cut=cut.resize((cut.width*scale,cut.height*scale),Image.Resampling.LANCZOS)
        im.alpha_composite(cut,tuple(v*scale for v in pos))
    def paint(n,origin):
        if n.get("hidden"):return
        l,t,r,b=[v*scale for v in n["rect"]];x,y=origin[0]+l,origin[1]+t;w,h=r-l,b-t
        kind=n["kind"];id=n["id"]
        if kind=="image" and w and h:
            source=tex(n["texture"]);uv=n.get("uv",[0,0,*source.size])
            patch=source.crop(uv).resize((w,h),Image.Resampling.NEAREST if scale==1 else Image.Resampling.BILINEAR)
            im.alpha_composite(patch,(x,y))
            if id=="bellwater" and scene and root["id"]!="inventory":composite_scene()
        if kind=="text":
            word=samples.get(id,n.get("text",{}).get("literal",""))
            f=font(n.get("font",{}).get("role","ui"),n.get("font",{}).get("size",11))
            color=n.get("colour",0xffeeeeed);c=tuple((color>>i)&255 for i in (16,8,0,24))
            tile=Image.new("RGBA",(max(1,w),max(1,h)))
            d=ImageDraw.Draw(tile);wid=d.textlength(word,font=f)
            align=n.get("align","left");sx=0 if align=="left" or wid>w else (w-wid)/(2 if align=="centre" else 1)
            d.text((round(sx),h//2),word,font=f,fill=c,anchor="lm")
            im.alpha_composite(tile,(x,y))
        children=n.get("children",[])
        if kind=="button":
            state=1 if id in samples.get("@checked",()) else 0
            children=[c for c in children if c["kind"]!="image" or c.get("role",0)==state]
        for child in children:paint(child,(x,y))
        if kind=="area" and id in samples.get("@items",{}):
            icon=tex("ui/icons/"+samples["@items"][id]+".ktx2")
            side=min(w-4*scale,h-4*scale,32*scale)
            im.alpha_composite(icon.resize((side,side),Image.Resampling.LANCZOS),(x+(w-side)//2,y+(h-side)//2))
            if id in samples.get("@cooldown",{}):
                from night_brass import regions
                box=regions()["cooldown."+str(samples["@cooldown"][id])]
                sweep=tex("ui/skin/night-brass.ktx2").crop(box).resize((side,side),Image.Resampling.BILINEAR)
                im.alpha_composite(sweep,(x+(w-side)//2,y+(h-side)//2))
        if id=="portrait" and "@face" in samples:
            im.alpha_composite(samples["@face"].resize((w-8*scale,h-8*scale),Image.Resampling.LANCZOS),(x+4*scale,y+4*scale))
        if id=="area_char" and scene:composite_scene()
    paint(root,(0,0));return im.convert("RGB")
def screen_review():
    from layouts import build,CREATION_BASE,CREATION_POINTS
    from review_a2 import capture,ground
    import fonts
    folder=DEST/"ui";folder.mkdir(parents=True,exist_ok=True)
    scaled=folder/"2x";scaled.mkdir(exist_ok=True)
    with Image.open(P/"ui/skin/night-brass.png") as atlas:count=widgets(folder/"widget-states.png",atlas)
    with Image.open(folder/"widget-states.png") as native:
        native.resize((native.width*2,native.height*2),Image.Resampling.BILINEAR).save(scaled/"widget-states.png")
    with tempfile.TemporaryDirectory(dir=viewer.STORE) as t:
        src=Path(t);build(src)
        faces = P / "fonts"
        docs={p.stem:tomllib.loads(p.read_text()) for p in (src/"ui/layouts").glob("*.cslayout")}
        def validate(n,depth):
            assert depth<=16 and len(n["rect"])==4
            l,t,r,b=n["rect"];assert l<=r and t<=b and max(map(abs,n["rect"]))<=16384
            ids=[c["id"].lower() for c in n.get("children",[]) if c["id"]]
            assert len(ids)==len(set(ids)),(n["id"],ids)
            if n["kind"]=="button":assert {c.get("role",0) for c in n["children"] if c["kind"]=="image"}=={0,1,2,3}
            if n["kind"]=="image":assert (P/n["texture"]).with_suffix(".png").is_file()
            return 1+sum(validate(c,depth+1) for c in n.get("children",[]))
        assert all(d["design_size"]==list(CANVAS) and validate(d["root"],1)<=4096 for d in docs.values())
        figure=view_character(src/"create","chr/lunar_elf_f/base.cschr",476)
        worn=view_character(src/"worn","chr/lunar_human_m/tideguard/worn.cschr",299)
        solar=view_character(src/"solar","chr/solar_beast_f/base.cschr",482)
        world_file=capture(src,viewer.CHANNEL,"hud-world",[45,ground(45,36)+1.7,36],[29,ground(29,40)+2.4,40],size=CANVAS)
        with Image.open(world_file) as raw: world=raw.convert("RGBA")
        portrait = worn.crop((worn.width//2-24,0,worn.width//2+24,55))
        def allocation(spent):
            assert all(0<=v<=CREATION_POINTS for v in spent.values())
            remaining=CREATION_POINTS-sum(spent.values())
            assert remaining>=0
            return {"points":str(remaining),**{"stat_"+k:str(base+spent.get(k,0)) for k,base in CREATION_BASE.items()}}
        for name,doc in docs.items():
            samples={};scene=None
            if name=="character_create":
                scene=(figure,(514-figure.width//2,155));samples={"@checked":{"race_3","class_1"}}
            if name=="character_create_solar":
                scene=(solar,(514-solar.width//2,153));samples={"@checked":{"race_7","class_1"}}
            if name.startswith("character_create"):
                samples.update(allocation({}))
                if name=="character_create":
                    frames=[]
                    for amounts in ({},{"strength":2,"agility":1},{"strength":2,"agility":1,"spirit":3},{"strength":1,"agility":1,"spirit":3}):
                        state=render(doc["root"],faces,{**samples,**allocation(amounts)},scene)
                        frames.append(state.crop((694,215,984,477)))
                    strip=Image.new("RGB",(290*len(frames),262))
                    for j,frame in enumerate(frames):strip.paste(frame,(j*290,0))
                    strip.save(folder/"allocation.png")
            if name=="hud":
                bar = tomllib.loads((P/"ui/layouts/hotkeys.cslayout").read_text())["root"]
                doc["root"]["children"].append(bar)
                samples={"@world":world,"@face":portrait,"name":"Mara Vale","member_0":"Pella Reed","member_1":"Anet Moss",
                         "target_name":"Reed skipper","@cooldown":{"hotkey_0":2},
                         "@items":{"buff_0":"quiet-ward","buff_1":"hearth-mend","buff_2":"gate-step","hotkey_0":"gate-step","hotkey_1":"rim-strike","hotkey_2":"field-dressing","hotkey_3":"quiet-ward"}}
            if name=="inventory":
                samples={"text_gold":"18 copper","text_weight":"4.6 / 24.0 kg","@items":{f"a_slot_{i}":v for i,v in enumerate(("field-dressing","copper","reed-spur","bramble-pelt","waxwing-scale","gate-step","slate-tusk","pool-pearl","bellcap-shell"))}}
                samples["@items"].update(worn_0="tideguard-upper",worn_1="tideguard-lower",worn_4="crescent-sabre",worn_5="reed-shield")
                scene=(worn,(297-worn.width//2,244))
            render(doc["root"],faces,samples,scene).save(folder/(name+".png"))
            render(doc["root"],faces,samples,scene,2).save(scaled/(name+".png"))
        proof=Image.new("RGB",(960,234),"#192c31");d=ImageDraw.Draw(proof)
        for i,(family,sample) in enumerate((("notoserif","Crescent Siege   •   Bellwater Reach"),("notosans","Inventory    Кириллица    Ελληνικά"),("sourcehansanskr","벨워터   月光   草原   旅人   みず"))):
            f=ImageFont.truetype(str(faces/family/fonts.FAMILIES[family].filename),30)
            d.text((19,14+70*i),family,font=viewer.font(13),fill="#dab481")
            d.text((18,31+70*i),sample,font=f,fill="#e4e4d7")
        proof.save(folder/"fonts.png")
    index(folder,"Bellwater interface",[f"{count} widget sprites on one 1024×1024 RGBA atlas, one original 1024×1024 landscape atlas and three upstream font faces. Zero mesh triangles in the skin. The scene portraits use the packaged characters.",
          "", "[Every widget state](widget-states.png) · [Widget states at 2×](2x/widget-states.png) · [Font coverage](fonts.png) · [Item and skill icons](../ui-icons/icons.png)",
          "", "Native 1024×768 layout previews at UI scale 1 use the authored rectangles, texture UVs, button roles and font files. Character previews were captured in cs-viewer. The inventory uses example items. The 2× previews reflow the same authored coordinates at double UI scale. The game UI capture remains pending the client.", "",
          *[f"- [{k.replace('_',' ').title()}]({k}.png)" for k in docs], "", "[Open 2× previews](2x/)"])
    alias=DEST/"ui-skin";alias.mkdir(exist_ok=True)
    for path in folder.glob("*.png"):
        import shutil
        shutil.copy2(path,alias/path.name)
    (alias/"REVIEW.md").write_text((folder/"REVIEW.md").read_text().replace("(2x/","(../ui/2x/"))
if __name__=="__main__":
    if sys.argv[1]=="ui-icons":icons()
    else:
        viewer.CHANNEL=os.environ.get("CS_UI_REVIEW_CHANNEL","review-ui-skin")
        screen_review()
