"""Render a Bellwater area from its built release and assemble its contact sheet."""
from pathlib import Path
import json
import math
import struct
import subprocess
import sys
import tempfile

from PIL import Image, ImageOps, ImageDraw
from review_a1 import sheet, font

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src/reach"))
from landscape import ground

# Eye and target positions are horizontal metres, with heights above local ground.
VIEWS = {
    "terrain": ((59,37,1.7,47,31,1),(107,62,1.7,87,23,1)),
    "village": ((28.1,35.3,1.7,20,31,2.65),(45,36,1.7,29,40,2.4)),
    "forest": ((46,54,1.7,36,74,3.4),(48,74,1.7,27,72,2.6)),
    "tower": ((74,75,1.7,79,86,3.5),(87,97,1.7,79,86,4.2)),
    "cave": ((99,80,1.7,106,91,3),(95,88,1.7,106,94,2.45)),
    "sky": ((31,26,1.7,59,52,8),(72,69,1.7,79,85,5)),
    "audio": ((30,23,1.7,31,40,3),(99,80,1.7,106,91,3))
}


def check_eye_positions():
    """Bound every placed visible mesh, including walls and overhanging roofs."""
    import tomllib
    from functools import lru_cache
    import numpy as np

    @lru_cache(None)
    def bounds(name):
        raw=(ROOT/"package"/name).read_bytes()
        length=struct.unpack_from("<I",raw,12)[0]
        doc=json.loads(raw[20:20+length])
        positions=[doc["accessors"][p["attributes"]["POSITION"]] for mesh in doc["meshes"]
                   for p in mesh["primitives"] if "CS_collision" not in p.get("extensions",{})]
        return np.min([p["min"] for p in positions],axis=0),np.max([p["max"] for p in positions],axis=0)

    scene=tomllib.loads((ROOT/"package/zones/reach.zone.toml").read_text())
    eyes=[(x,z,h) for group in VIEWS.values() for x,z,h,*_ in group]+[(66,29,1.7)]
    nearest=float("inf")
    for x,z,h in eyes:
        for obj in scene["objects"]:
            dx,dy,dz=np.array([x,ground(x,z)+h,z])-obj["position"]
            _,q,_,w=obj["rotation"]
            c,s=1-2*q*q,2*q*w
            local=np.array([c*dx-s*dz,dy,s*dx+c*dz])
            lo,hi=(p*obj.get("scale", [1,1,1]) for p in bounds(obj["shape"]))
            gap=float(np.linalg.norm(local-np.clip(local,lo,hi)))
            if gap<1:
                raise ValueError(f"Review eye {(x,z)} is {gap:.2f} m from {obj['shape']}")
            nearest=min(nearest,gap)
    print(f"Exterior cameras: minimum clearance from placed mesh bounds {nearest:.2f} m.")


def capture(folder,channel,filename,eye,target,zone=True,asset="",clock=36000,preset=1,size=(900,640)):
    config = (f'zone = "zones/reach.cszone"\nzone_row = 1\ntime_of_day = {clock}\n'
              f'weather = {{ preset = {preset}, percent = {0 if preset==1 else 85} }}\n'
              if zone else f'asset = "{asset}"\n')
    config += (f'[viewport]\nwidth = {size[0]}\nheight = {size[1]}\n[camera]\nposition = {eye}\n'
               f'look_at = {target}\nup = [0.0, 1.0, 0.0]\nvertical_fov_deg = 56.0\nnear = 0.05\nfar = 420.0\n')
    spec=folder/(filename+".toml")
    spec.write_text(config)
    out=folder/(filename+".png")
    subprocess.run(["cs-viewer","out/","--unsigned","--channel",channel,"--capture",spec,"--out",out],check=True)
    return out

def run(group,channel,root=Path("/tmp/cs-review/a2")):
    dest=root/group
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        paths=[]
        def keep(label,img,name):
            target=dest/(name+".png")
            target.write_bytes(img.read_bytes())
            paths.append((label,target))
        keep("128 m · overhead",capture(folder,channel,"map",[64.,134.,63.9],[64.,4.,64.]),"overhead")
        for i,(x,z,h,a,b,k) in enumerate(VIEWS[group],1):
            keep(f"Eye level {i}",capture(folder,channel,f"eye-{i}",[x,ground(x,z)+h,z],
                                           [a,ground(a,b)+k,b]),f"eye-{i}")
        if group=="terrain":
            from review_layer2 import review
            review(dest)
            details=[]
            for label,x,z in (("Meadow and dirt",57,47),("Paving and its verge",63,43),
                              ("Grass and sand",75,33),("Sand and mud",99,11),
                              ("Forest litter and grass",47,99),("Slate and snow",93,105)):
                eye=[x+1.5,ground(x,z)+5,z-2.5]
                detail=capture(folder,channel,f"detail-{x}-{z}",eye,[x,ground(x,z),z])
                details.append((label,detail))
            sheet(dest/"boundaries.png","Bellwater Reach  /  ground-cover transitions",details,3,(460,320))
            samples=[]
            terrain=ROOT/"package/terrain"
            with Image.open(terrain/"reach-ground/meadow-grass.png") as raw:
                meadow=raw.convert("RGBA")
            for variant in (1,2):
                for motif,label in (("edge","Straight"),("outer","Outer corner"),("inner","Inner corner")):
                    name=f"meadow-grass--packed-dirt-{motif}-{variant}.png"
                    with Image.open(terrain/"reach-transitions"/name) as overlay:
                        sample=Image.alpha_composite(meadow,overlay)
                    path=folder/name
                    sample.save(path)
                    samples.append((f"{label} · {variant}",path))
            sheet(dest/"grass-dirt-tiles.png","Meadow and dirt  /  painted source tiles",samples,3,(260,260))
            for label,name in (("Elevation","height"),("Far colour","far-colour")):
                p=ROOT/f"package/terrain/data/reach/{name}.png"
                img=Image.open(p)
                if name=="height":
                    img=ImageOps.autocontrast(img.point(lambda v:v/128).convert("L"))
                path=folder/(name+".png")
                img.convert("RGB").resize((512,512)).save(path)
                paths.append((label,path))
        for p in sorted((ROOT/"package/obj/blocking"/group).glob("*.glb")):
            data=p.read_bytes(); size=struct.unpack_from("<I",data,12)[0]
            d=json.loads(data[20:20+size])
            bounds=[d["accessors"][pr["attributes"]["POSITION"]] for pr in d["meshes"][0]["primitives"]]
            lo=[min(b["min"][i] for b in bounds) for i in range(3)]
            hi=[max(b["max"][i] for b in bounds) for i in range(3)]
            if p.stem=="broken-ring":
                # Keep the isolated crown comparison on its original camera.
                lo,hi=[-3.741215661445377, -0.45, -3.741215661445377],[3.7412156614453767, 9.02, 3.2169757197225954]
            centre=[(a+b)/2 for a,b in zip(lo,hi)]
            r=max(b-a for a,b in zip(lo,hi))*1.55
            eye=[v+r*n for v,n in zip(centre,(.45,.30,.87))]
            paths.append((p.stem.replace("-"," ").title(),capture(folder,channel,p.stem,eye,centre,False,
                          p.relative_to(ROOT/"package").as_posix())))
        if group=="sky":
            for label,clock,preset in (("Dawn",21600,1),("Rain",39000,2),("Snow",39000,3),("Moonrise",70800,1)):
                eye=[66.,ground(66,29)+1.7,29.]
                target=[102.,eye[1]+14.,31.] if label=="Moonrise" else [39.,eye[1]+14.,77.]
                paths.append((label,capture(folder,channel,label,eye,target,clock=clock,preset=preset)))
            for path in sorted((ROOT/"package/environment/sky").glob("*.png")):
                with Image.open(path) as raw:
                    texture=raw.convert("RGBA")
                backing=Image.new("RGBA",texture.size,(44,56,74,255))
                backing.alpha_composite(texture)
                sample=folder/(path.stem+"-alpha.png")
                backing.convert("RGB").save(sample)
                paths.append((path.stem.replace("-"," ").title(),sample))
        if group=="audio":
            from review_audio import waveforms
            paths.extend(waveforms(folder,ROOT/"package"))
        sheet(dest/"contact-sheet.png",f"Bellwater Reach  /  {group.title()}",paths,3,(390,260))
    for parent in (dest.parent,dest):
        parent.chmod(0o755)
    for p in dest.glob("*.png"): p.chmod(0o644)

def overview():
    root=Path("/tmp/cs-review/a2")
    # Capture camera faces north with +y up. Flip the overhead for cartographic east-right.
    with Image.open(root/"audio/overhead.png") as raw:
        image=ImageOps.mirror(raw.convert("RGB"))
    pen=ImageDraw.Draw(image)
    w,h=image.size
    focal=h/(2*math.tan(math.radians(28)))
    def project(x,z):
        k=focal/(134-ground(x,z))
        return w/2+k*(x-64),h/2-k*(z-64)
    for x,z,name,offset in ((29,37,"Bellwater Green",(-153,14)),(26,76,"Beechwood",(-119,-22)),
                            (79,86,"Watchtower",(-98,-34)),(106,94,"Slate Cleft",(15,-27)),
                            (89,24,"Bellwater Pool",(18,9))):
        u,v=project(x,z)
        left,top=u+offset[0],v+offset[1]
        bounds=pen.textbbox((left,top),name,font=font(18))
        pen.line((u,v,(bounds[0]+bounds[2])/2,(bounds[1]+bounds[3])/2),fill="#ECD8A6",width=2)
        pen.ellipse((u-3,v-3,u+3,v+3),fill="#FFF6D6")
        pen.rounded_rectangle((bounds[0]-6,bounds[1]-4,bounds[2]+6,bounds[3]+4),4,fill="#202D37")
        pen.text((left,top),name,font=font(18),fill="#F6E9D0")
    pen.rectangle((12,12,223,58),fill="#202D37")
    pen.text((22,17),"Bellwater Reach",font=font(26),fill="#F6E9D0")
    pen.text((w-55,15),"N",font=font(20),fill="#142129",stroke_width=2,stroke_fill="#EFEDDB")
    pen.polygon(((w-22,14),(w-28,29),(w-16,29)),fill="#142129",outline="#EFEDDB")
    target=root/"bellwater-map.png"
    image.save(target)
    target.chmod(0o644)
    views=[("Village green",root/"village/eye-1.png"),("Dyers’ market",root/"village/eye-2.png"),
           ("Forest track",root/"forest/eye-1.png"),("The broken ring",root/"tower/eye-1.png"),
           ("Slate cleft",root/"cave/eye-1.png"),("Outside the threshold",root/"cave/eye-2.png")]
    sheet(root/"route.png","Bellwater Reach  /  from the green to the ridge",views,3,(500,355))

POLISH_AREAS=("village","tower","cave","terrain")


def compare_polish(root):
    for area in POLISH_AREAS:
        before=root/"before"/area
        if not (before/"contact-sheet.png").is_file():
            continue
        panels=[]
        for view,label in (("eye-1","Eye level 1"),("eye-2","Eye level 2"),("overhead","Overhead")):
            panels.extend(((f"Before · {label}",before/(view+".png")),
                           (f"After · {label}",root/area/(view+".png"))))
        sheet(root/area/"before-after.png",f"Bellwater Reach  /  {area.title()}",panels,2,(525,370))


if __name__=="__main__":
    group,channel=sys.argv[1:]
    check_eye_positions()
    if group=="all":
        for area in VIEWS: run(area,channel)
        overview()
        compare_polish(Path("/tmp/cs-review/a2"))
    elif group=="before":
        for area in POLISH_AREAS: run(area,channel,Path("/tmp/cs-review/a2/before"))
    else: run(group,channel)
