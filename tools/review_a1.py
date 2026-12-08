"""Capture the A1 review sheets from an unsigned release and a temporary inspection package."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import struct
import subprocess
import sys
import tomllib

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT/"package"
BODY = "chr/human_f"
STORE = ROOT/"out"
CHANNEL = "review-a1-inspection"
BASE = f"{BODY}/base.cschr"
WEAPONS = ("crescent-blade","moon-censer")


def command(*args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode:
        raise RuntimeError(f"{args[0]} {args[1:]}\n{result.stdout}")
    return result.stdout


def use_lod(source, destination, level):
    """Promote the specified authored mesh for the viewer's full-detail capture mode."""
    data = source.read_bytes()
    size, = struct.unpack_from("<I",data,12)
    doc = json.loads(data[20:20+size])
    for node in doc["nodes"]:
        name = node.get("name")
        if name == "lod0":
            node["name"] = f"lod{level}"
        elif name == f"lod{level}":
            node["name"] = "lod0"
    metadata = json.dumps(doc,separators=(",",":")).encode()
    metadata += b" "*(-len(metadata)%4)
    body = struct.pack("<I4s",len(metadata),b"JSON")+metadata+data[20+size:]
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(struct.pack("<4sII",b"glTF",2,len(body)+12)+body)


def inspection(folder):
    command(sys.executable, ROOT/"src/terrain/build_tiles.py","--preview",folder)
    # Swatches resolve the production textures by ID from the base dependency.
    for texture in (folder/"terrain/tiles").glob("*.png"):
        texture.unlink()
    (folder/"package.toml").write_text(
        'name = "crescent.review"\nversion = "0.1.0"\n[depends]\n"crescent.base" = "=0.1.0"\n')
    review = folder/"inspection"
    review.mkdir()
    for weapon, style in zip(WEAPONS,("sentinel","vigil")):
        original = (PACKAGE/BODY/style/"armour.cschr").read_text()
        (review/f"{weapon}.cschr").write_text(original+f'\n[plugs]\nright = "item/melee/{weapon}.csplug"\n')
    descriptor = (PACKAGE/BASE).read_text()
    for level in (1,2,3):
        configured = descriptor
        for slot, asset in tomllib.loads(descriptor)["parts"].items():
            alias = f"inspection/lod{level}/{slot}.part.glb"
            use_lod(PACKAGE/asset,folder/alias,level)
            configured = configured.replace(asset,alias)
        (review/f"lod{level}.cschr").write_text(configured)
    command("cs-pack","build",folder,"--out",STORE)
    now = datetime.now(timezone.utc)
    command("cs-pack","release","--out",STORE,"--realm","crescent-dev","--channel",CHANNEL,
            "--number",str(int(now.timestamp())),"--created",now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "--package","crescent.base@0.1.0","--package","crescent.review@0.1.0")


def capture(job):
    name, folder, asset, clip, frame, angle, target, distance, pitch, size = job
    folder.mkdir(exist_ok=True,parents=True)
    spec = folder/f"{name}.toml"
    width,height = size
    az,el = math.radians(angle), math.radians(pitch)
    x,y,z = target
    eye = [x+distance*math.sin(az)*math.cos(el), y+distance*math.sin(el),
           z+distance*math.cos(az)*math.cos(el)]
    motion = f'clip = "{clip}"\nframe = {frame}\n' if clip else ""
    spec.write_text(f'asset = "{asset}"\n{motion}[viewport]\nwidth = {width}\nheight = {height}\n'
                    f'[camera]\nposition = {eye}\nlook_at = {[x,y,z]}\nup = [0.0,1.0,0.0]\n'
                    f'vertical_fov_deg = 29.0\nnear = 0.01\nfar = {max(50.,distance*2)}\n')
    path = folder/f"{name}.png"
    command("cs-viewer",STORE,"--unsigned","--channel",CHANNEL,"--capture",spec,"--out",path)
    if folder.name == "tiles":
        return False
    with Image.open(path) as raw:
        image = raw.convert("RGB")
    background = Image.new("RGB",image.size,image.getpixel((0,0)))
    mask = ImageChops.difference(image,background).convert("L").point(lambda x:255 if x>7 else 0)
    bounds = mask.getbbox()
    if not bounds:
        raise ValueError(f"empty character capture: {path}")
    return min(bounds[0],bounds[1],width-bounds[2],height-bounds[3]) < 3


def capture_groups(jobs):
    # When one sample reaches the frame edge, move the camera back for its entire strip.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in range(4):
            clipped = {job[1] for job, retry in zip(jobs,pool.map(capture,jobs)) if retry}
            if not clipped:
                return
            jobs = [(*job[:7],job[7]*1.18, *job[8:]) for job in jobs if job[1] in clipped]
    raise ValueError(f"clipped renders after camera fitting: {clipped}")


def font(size):
    for path in ("NotoSans-Regular.ttf","DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(path,size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def sheet(dest,title,panels,columns,cell,trim=False):
    w,h = cell
    pad = 12
    rows = math.ceil(len(panels)/columns)
    sheet = Image.new("RGB",(pad+columns*(w+pad),64+rows*(h+46)),(23,30,38))
    draw = ImageDraw.Draw(sheet)
    draw.text((pad,10), title, font=font(29),fill="#f3ecdf")
    for i,(label,path) in enumerate(panels):
        with Image.open(path) as opened:
            tile = opened.convert("RGB")
        bg = tile.getpixel((0,0))
        if trim:
            delta = ImageChops.difference(tile,Image.new("RGB",tile.size,bg)).convert("L")
            bounds = delta.point(lambda x:255 if x>7 else 0).getbbox()
            if not bounds:
                raise ValueError(f"empty object capture: {path}")
            tile = tile.crop(bounds)
        fitted = ImageOps.contain(tile,(w-12,h-12),Image.Resampling.LANCZOS)
        x,y = pad+(i%columns)*(w+pad),54+(i//columns)*(h+46)
        draw.rectangle((x,y,x+w,y+h),fill=bg)
        sheet.paste(fitted,(x+(w-fitted.width)//2,y+(h-fitted.height)//2))
        draw.text((x+4,y+h+3),label,font=font(17),fill="#e1dacb")
    dest.parent.mkdir(exist_ok=True,parents=True)
    sheet.save(dest)
    dest.chmod(0o644)


def timing(clips,work,asset=BASE,report_dir=None):
    marker = {"sound0":"sound_mark_0","sound1":"sound_mark_1","hit0":"strike_mark_0"}
    checked = {}
    for c in clips:
        name = c["name"]
        events = [e for e in c["events"] if e["kind"] in marker]
        if not events:
            continue
        folder = work/name
        cycles = 2 if c["loop"]=="wrap" else 1
        # Observe the closing trail even when the last strike is the last CSV marker.
        span = .34 if cycles==1 else .034
        folder.mkdir(parents=True)
        (folder/"capture.toml").write_text(
            f'id = "{name}"\nkind = "timing"\nasset = "{asset}"\nclip = "{name}"\n'
            f'[timing]\nstart = "first update"\ntolerance = {span}\nfile = "events.csv"\n'
            'columns = ["t", "event", "frame_before", "frame_after"]\n')
        rows = ["t,event,frame_before,frame_after"]
        for cycle in range(cycles):
            for event in events:
                relative = event["frame"]-c["start"]+cycle*(c["end"]-c["start"])
                rows.append(f'{relative/30:.9f},{marker[event["kind"]]},{event["frame"]-1},{event["frame"]}')
        (folder/"events.csv").write_text("\n".join(rows)+"\n")
        checked[name] = c
    result = report_dir or STORE/"review/a1-timing"
    command("cs-viewer",STORE,"--unsigned","--channel",CHANNEL,"--run-captures",work,"--report",result)
    report = json.loads((result/"report.json").read_text())
    if report["pass"]!=len(checked) or report["fail"] or report["skip"]:
        raise ValueError("incomplete playback timing checks")
    for entry in report["captures"]:
        authored = checked[entry["id"]]
        if entry["timing"]["max_time_error"] > .034:
            raise ValueError(entry["id"]+": runtime marker more than one frame late")
        if any(e["kind"]=="trail_start" for e in authored["events"]):
            observed = entry["timing"]["observed"]
            for event in authored["events"]:
                if event["kind"] in {"trail_start","trail_end"} and not any(
                        row["event"]==event["kind"] and row["frame_before"]<event["frame"]<=row["frame_after"]
                        for row in observed):
                    raise ValueError(entry["id"]+": missing runtime "+event["kind"])
    print(f'Viewer playback checked {report["pass"]} clips with markers.')


def review(destination):
    clips = tomllib.loads((PACKAGE/BODY/"base.csclips").read_text())["clip"]
    by_name = {c["name"]:c for c in clips}
    destination.mkdir(parents=True,exist_ok=True)
    destination.chmod(0o755)
    with TemporaryDirectory(prefix="crescent-a1-") as temporary:
        work = Path(temporary)
        inspection(work/"package")
        timing(clips,work/"timing")
        jobs, pages = [], []
        def view(group,name,asset,clip="idle",phase=0,angle=22,target=(0.,.91,0.),distance=3.98,
                 pitch=3,size=(420,530)):
            frame = 0
            if clip:
                c = by_name[clip]
                frame = round(c["start"]+(c["end"]-c["start"])*phase)
            jobs.append((name,work/group,asset,clip,frame,angle,target,distance,pitch,size))
            return work/group/(name+".png")
        looks = []
        for style in ("base","sentinel","pathfinder","vigil"):
            asset = BASE if style=="base" else f"{BODY}/{style}/armour.cschr"
            for tag,angle in (("front",18),("back",162)):
                looks.append((f"{style.title()} · {tag}",view("looks",style+tag,asset,angle=angle)))
        pages.append(("armour","Lunar Accord  /  base costume and worn armour",looks,4,(300,390),False))
        lods = [(f"LOD {i}",view("lod",str(i),BASE if i==0 else f"inspection/lod{i}.cschr")) for i in range(4)]
        pages.append(("character-lods","Human woman  /  authored levels of detail",lods,4,(300,420),False))
        weapons = []
        for name in WEAPONS:
            weapons.append((name.replace("-"," ").title(), STORE/"review/a1/item/melee"/(name+".glb.png")))
            weapons.append(("Equipped  /  right hand",view("mount",name,f"inspection/{name}.cschr",
                           "stance_idle_one_handed",.25,33,target=(0.,1.17,.10),distance=5.32)))
        pages.append(("weapons","Hand mounts  /  Crescent Blade and Moon Censer",weapons,4,(310,440),True))
        props = [(p.name.split(".")[0].replace("-"," ").title(),p)
                 for p in sorted((STORE/"review/a1/obj").rglob("*.glb.png"))]
        if len(props)!=5:
            raise ValueError("expected five prop renders from tools/review a1")
        pages.append(("roadside-props","Roadside furnishings",props,5,(240,300),True))
        tiles = []
        for path in sorted((PACKAGE/"terrain/tiles").glob("*.png")):
            with Image.open(path) as source:
                w,h = source.size
                left,right = source.crop((0,0,1,h)),source.crop((w-1,0,w,h))
                top,bottom = source.crop((0,0,w,1)),source.crop((0,h-1,w,h))
                if (w,h)!=(256,256) or left.tobytes()!=right.tobytes() or top.tobytes()!=bottom.tobytes():
                    raise ValueError(f"{path.name}: expected a 256 px painting with matching wrap edges")
            tile = view("tiles",path.stem,f"swatches/{path.stem}.glb",None,angle=0,target=(0.,0.,0.),
                        distance=3.90,pitch=0,size=(384,384))
            tiles.append((path.stem.replace("-"," ").title(),tile))
        pages.append(("terrain","Starter terrain  /  two repeats on each axis",tiles,4,(268,268),False))
        for c in clips:
            name = c["name"]
            armed = name.endswith("_one_handed")
            asset = "inspection/crescent-blade.cschr" if armed else BASE
            panels = []
            for i in range(8):
                phase = i/7
                local = round((c["end"]-c["start"])*phase)
                # Keep the falling figure and the full blade within the same frame across each strip.
                target = (0.,.86,-.38) if name.startswith("die") else (0.,.92,.06)
                if armed:
                    target = (0.,1.10,-.25) if name.startswith("die") else (0.,1.17,.10)
                path = view("film/"+name,str(i),asset,name,phase,33 if armed else -33,target,5.6 if armed else 4.4,
                            6,(320,350))
                panels.append((f"{local:02d} f",path))
            pages.append(("filmstrips/"+name,name.replace("_"," ").title()+"  /  30 fps",panels,8,(226,251),False))
        capture_groups(jobs)
        for filename,title,panels,cols,cell,trim in pages:
            sheet(destination/(filename+".png"),title,panels,cols,cell,trim)
        (destination/"filmstrips").chmod(0o755)
        print(f"A1 inspection: {len(jobs)} viewer captures, {len(clips)} eight-frame filmstrips, five overview sheets.")


if __name__=="__main__":
    review(Path(sys.argv[1]))
