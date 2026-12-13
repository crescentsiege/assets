"""Paint small inventory cameos from the actual equipment and draw the eight skill signs."""
import json,struct,sys
from pathlib import Path
from math import pi,sin,cos
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src/item/starter"))
from arsenal import SETS,folder
P=ROOT/"package"
DEST=P/"ui/icons"
SKILLS={"gate-step":("crescent",0),"rim-strike":("burst",0),"slipthorn":("slash",1),"reedshot":("arrow",1),
        "glasswake":("shard",2),"cinder-ring":("ring",2),"hearth-mend":("sprout",3),"quiet-ward":("shield",3)}
SKILLS.update({
    "pier-brace": ("shell", 0),
    "harbour-call": ("ring", 0),
    "relay-step": ("wing", 1),
    "haul-line": ("crescent", 1),
    "chalk-lance": ("arrow", 2),
    "glaze-bed": ("shield", 2),
    "return-song": ("burst", 3),
    "clear-peal": ("pearl", 3),
})
DROPS={"reed-spur":"reed","waxwing-scale":"wing","bramble-pelt":"pelt","slate-tusk":"tusk","bellcap-shell":"shell",
       "scree-horn":"horn","warden-shard":"shard","pool-pearl":"pearl","field-dressing":"roll","copper":"coin"}
COLORS=[("#c99c62","#ffe4a3"),("#729d83","#dbdf91"),("#7698bc","#cbf0fa"),("#b79070","#e9ce9b")]
def ground(color):
    size=128;y,x=np.mgrid[:size,:size];glow=np.clip(1-np.hypot((x-48)/95,(y-34)/105),0,1)
    c=np.array(list(bytes.fromhex(color[1:])))
    im=Image.fromarray(np.uint8(np.clip((np.array([18,30,34])+c*.13)+glow[:,:,None]*c*.26,0,255))).convert("RGBA")
    d=ImageDraw.Draw(im);d.rectangle((1,1,126,126),outline="#53615b",width=3);d.line((7,4,119,4),fill="#857f65",width=2)
    return im

def mesh_icon(path,color,tilt):
    raw=path.read_bytes();size,=struct.unpack_from("<I",raw,12);doc=json.loads(raw[20:20+size])
    def array(idx):
        a=doc["accessors"][idx];v=doc["bufferViews"][a["bufferView"]];k={"SCALAR":1,"VEC2":2,"VEC3":3}[a["type"]]
        return np.frombuffer(raw,{5126:"<f4",5123:"<u2",5125:"<u4"}[a["componentType"]],a["count"]*k,28+size+v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,k)
    prim=doc["meshes"][0]["primitives"][0];attr=prim["attributes"];pos=array(attr["POSITION"]);uv=array(attr["TEXCOORD_0"]);norm=array(attr["NORMAL"])
    idx=array(prim["indices"]).reshape(-1,3)
    tex=doc["materials"][0]["extensions"]["CS_material"]["texture"]
    with Image.open((P/tex).with_suffix(".png")) as atlas:img=np.array(atlas.convert("RGB"))
    a=.35;h=np.stack((cos(a)*pos[:,0]+sin(a)*pos[:,2],-pos[:,1]+.12*pos[:,2]),axis=1)
    a=tilt*pi/180;h=h@np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])
    xy=64+(h-(h.max(0)+h.min(0))/2)*108/max(np.ptp(h,axis=0))
    dpos=pos[:,2]-.39*pos[:,0]+.12*pos[:,1];light=norm@[-.35,.49,.81]
    im=ground(color);d=ImageDraw.Draw(im)
    for face in idx[np.argsort(dpos[idx].mean(1))]:
        u,v=(uv[face].mean(0)%1)
        rgb=img[int(v*(img.shape[0]-1)),int(u*(img.shape[1]-1))]
        tint=tuple(np.clip(rgb*(.86+.42*light[face].mean())+6,0,255).astype(int))
        d.polygon([tuple(p) for p in xy[face]],fill=tint)
    return im.resize((32,32),Image.Resampling.LANCZOS)
def glyph(shape,index):
    base,lit=COLORS[index];im=ground(base);d=ImageDraw.Draw(im)
    dark="#2b3532";bright="#f8e6bc"
    def line(points,c=lit,w=6):d.line(points,fill=c,width=w,joint="curve")
    def poly(points):d.polygon(points,fill=base,outline=lit,width=3)
    if shape in {"arrow","reed","slash"}:
        for offset in ([0,19] if shape=="slash" else [0]):
            line([(23+offset,102),(84+offset,39)],lit,7)
            poly([(70+offset,43),(99+offset,20),(87+offset,53),(83+offset,41)])
            if shape!="slash":
                for j in range(3):
                    l=27+j*8;line([(l,127-l),(l-3,111-l)],base,5)
    elif shape in {"crescent","tusk","horn"}:
        pts=[(94,16),(83,37),(62,57),(37,70),(31,83),(37,98),(60,103),(80,93),(92,74),(90,98),(73,112),(45,111),(25,97),(21,78),(33,59),(58,47),(80,33)]
        poly(pts)
        if shape=="horn":
            for x,y in [(39,65),(49,58),(61,51),(74,43)]:line([(x,y),(x+7,y+11)],dark,4)
        elif shape=="crescent":line([(63,79),(76,65),(90,61)],bright,5)
    elif shape=="burst":
        for i in range(8):
            a=i*pi/4;poly([(64+18*cos(a-.35),65+18*sin(a-.35)),(64+47*cos(a),65+47*sin(a)),(64+20*cos(a+.35),65+20*sin(a+.35))])
        d.ellipse((52,53,76,77),fill=bright)
    elif shape in {"shard","wing","pelt"}:
        pts={"shard":[(40,97),(33,58),(70,16),(84,38),(93,69),(55,106)],"wing":[(31,104),(19,68),(43,32),(99,20),(91,61),(74,84)],"pelt":[(31,20),(50,33),(79,31),(98,19),(92,53),(102,84),(80,81),(62,108),(45,88),(26,96),(34,61)]}[shape]
        poly(pts);line([pts[0],(59,66),pts[2]],lit,4)
        line([(59,66),pts[3]],dark,4)
    elif shape in {"ring","pearl","coin"}:
        d.ellipse((28,27,100,99),fill=base if shape!="ring" else None,outline=lit,width=7)
        d.arc((34,33,93,92),176,300,fill=bright,width=4)
        if shape=="coin":poly([(64,44),(81,65),(64,84),(47,65)])
        elif shape=="ring":
            for j in range(5):
                a=j*2*pi/5;d.ellipse((60+45*cos(a),60+45*sin(a),68+45*cos(a),68+45*sin(a)),fill=bright)
    elif shape=="sprout":
        line([(61,105),(64,59),(74,26)],lit,6)
        for pts in [[(61,87),(32,74),(23,51),(50,58)],[(65,67),(82,44),(104,44),(92,65)],[(72,41),(62,21),(71,12),(80,25)]]:poly(pts)
    elif shape=="shield":
        poly([(26,33),(64,18),(102,33),(95,72),(79,92),(64,106),(42,87),(31,67)])
        line([(64,29),(64,90)],lit,5);line([(43,60),(62,70),(86,46)],bright,5)
    elif shape=="shell":
        for i in range(4):
            x=28+13*i;y=51-4*i;d.ellipse((x,y,x+38,y+44),fill=base,outline=lit,width=4)
    elif shape=="roll":
        poly([(21,70),(65,30),(101,41),(103,64),(63,103),(32,97)])
        d.ellipse((26,67,67,103),fill=base,outline=lit,width=5)
        d.arc((36,76,57,95),20,330,fill=dark,width=4)
    return im.resize((32,32),Image.Resampling.LANCZOS)

def experience():
    """Open field journal with a gilt bookmark and the first star above the fold."""
    im=ground("#4399a1")
    d=ImageDraw.Draw(im)
    shadow="#16252b"
    d.ellipse((26,89,107,111),fill=shadow)
    for side in (-1,1):
        def mark(points,colour):
            d.polygon([(64+side*x,y) for x,y in points],fill=colour)
        mark([(0,66),(24,52),(52,48),(56,98),(31,97),(0,113)],shadow)
        mark([(0,71),(51,56),(52,95),(26,95),(0,109)],"#cea460")
        mark([(0,70),(47,52),(49,89),(23,91),(0,102)],"#437779")
        mark([(2,64),(20,55),(44,51),(45,85),(24,86),(3,97)],"#94c1bb")
        mark([(2,64),(21,55),(44,51),(44,77),(23,78),(4,91)],"#ecd9ae" if side<0 else "#fff0bd")
        mark([(2,63),(22,52),(43,50),(24,58),(2,70)],"#fff9d8")
        for y in (66,75):
            mark([(12,y),(33,y-7),(33,y-4),(12,y+4)],"#977957")
    d.polygon([(76,79),(85,75),(86,108),(81,103),(76,111)],fill="#ba493c")
    d.polygon([(64,9),(72,30),(93,36),(72,43),(64,66),(56,43),(35,36),(56,30)],fill="#86522c")
    d.polygon([(64,7),(71,28),(92,34),(71,40),(64,61),(57,40),(36,34),(57,28)],fill="#ffce62")
    d.polygon([(64,16),(69,34),(64,49),(59,34)],fill="#fffbe1")
    for x,y in ((32,25),(97,18),(87,44)):
        d.ellipse((x-3,y-3,x+3,y+3),fill="#fff4b7")
    return im.resize((32,32),Image.Resampling.LANCZOS)

def build():
    DEST.mkdir(parents=True,exist_ok=True)
    for i,(kit,(body,arms)) in enumerate(SETS.items()):
        base=COLORS[i//2][0]
        for arm in arms:
            mesh_icon(P/folder(kit,arm)/(arm.name+".glb"),base,-35 if arm.stance!="shield" else -6).save(DEST/(arm.name+".png"))
        for slot in ("upper","lower"):
            mesh_icon(P/"chr"/body/kit/(slot+".part.glb"),base,-5).save(DEST/(kit+"-"+slot+".png"))
    for name,(motif,i) in SKILLS.items():glyph(motif,i).save(DEST/(name+".png"))
    experience().save(DEST/"experience.png")
    for i,(name,motif) in enumerate(DROPS.items()):glyph(motif,i%4).save(DEST/(name+".png"))
    for i,(name,motif) in enumerate(zip(("warrior","rogue","mage","priest"),("shield","slash","shard","sprout"))):
        glyph(motif,i).save(DEST/(name+".png"))
    for kit in ("sentinel","pathfinder","vigil"):
        for part in sorted((P/"chr/human_f"/kit).glob("*.part.glb")):
            mesh_icon(part,COLORS[0][0],-5).save(DEST/(kit+"-"+part.name.split(".")[0]+".png"))
    for name in ("crescent-blade","moon-censer"):
        mesh_icon(P/"item/melee"/(name+".glb"),COLORS[0][0],-28).save(DEST/(name+".png"))
if __name__=="__main__":build()
