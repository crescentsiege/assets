"""Capture equipped and animated sets and measure their packaged sources."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import struct
import sys
import tomllib
from PIL import Image
import review_a1 as viewer

DEST = Path("/tmp/cs-review/a3")

def measure(mesh):
    data=mesh.read_bytes()
    size,=struct.unpack_from("<I",data,12)
    doc=json.loads(data[20:20+size])
    counts={i:sum(doc["accessors"][p["indices"]]["count"]//3 for p in m["primitives"])
            for i,m in enumerate(doc["meshes"])}
    lods={node["name"]:counts[node["mesh"]] for node in doc["nodes"]
          if "mesh" in node and node.get("name") in {"lod0","lod1","lod2","lod3"}}
    textures={m["extensions"]["CS_material"]["texture"] for m in doc["materials"]}
    return [lods[f"lod{i}"] for i in range(4)] if lods else [sum(counts.values())],textures

def inventory(asset):
    path=viewer.PACKAGE/asset
    if path.suffix==".cschr":
        meshes=tomllib.loads(path.read_text())["parts"].values()
    elif path.suffix==".csplug":
        meshes=[tomllib.loads(path.read_text())["mesh"]]
    else:
        meshes=[asset]
    totals=[]
    textures=set()
    for mesh in meshes:
        counts,refs=measure(viewer.PACKAGE/mesh)
        totals.append(counts)
        textures.update(refs)
    sizes=[]
    for texture in sorted(textures):
        with Image.open((viewer.PACKAGE/texture).with_suffix(".png")) as im:
            sizes.append(im.size)
    return " / ".join(str(sum(n)) for n in zip(*totals)),", ".join(
        f"{sizes.count(s)} × {s[0]}×{s[1]}" for s in sorted(set(sizes)))

def report(dest,title,description,sheets,assets):
    lines=[f"# {title}","",description,"",*(f"- [{p.stem}]({p.name})" for p in sheets),"",
           "| Asset | Triangles, highest detail first | Diffuse textures |","|---|---:|---|"]
    for asset in dict.fromkeys(assets):
        tris,textures=inventory(asset)
        lines.append(f"| {asset} | {tris} | {textures} |")
    (dest/"REVIEW.md").write_text("\n".join(lines)+"\n")
    (dest/"REVIEW.md").chmod(0o644)

def polish(key):
    dest=DEST/key
    beast=key=="beastfolk-trousers"
    bodies=["solar_beast_f","solar_beast_m"] if beast else ["solar_human_f","solar_human_m","solar_beast_f","solar_beast_m"]
    kits=["base","gatekeeper","ember-runner","ochre","hearth"] if beast else ["gatekeeper"]
    panels=[]
    assets=[]
    with TemporaryDirectory(dir=viewer.STORE) as temp:
        for body in bodies:
            for kit in kits:
                asset=f"chr/{body}/"+("base.cschr" if kit=="base" else f"{kit}/worn.cschr")
                assets.append(asset)
                folder=Path(temp)/body/kit
                for label,angle in (("Front",0),("Three-quarter",35)):
                    viewer.capture((label,folder,asset,"idle",0,angle,(0,.90 if beast else 1.30,.025),
                                    2.8 if beast else 2.20,1,(300,410)))
                    panels.append((f"{body.split('_')[-1]} · {kit if beast else body.split('_')[1]} · {label}",folder/(label+".png")))
        sheet=dest/"fittings.png"
        viewer.sheet(sheet,"Beastfolk trouser fittings" if beast else "Gatekeeper · laced bronze",panels,4,(270,330))
    report(dest,key,"Front and three-quarter views of the fitted garments in the development viewer.",[sheet],assets)

def review(key):
    viewer.CHANNEL="review-"+key
    os.environ.setdefault("RAYON_NUM_THREADS","1")
    os.environ.setdefault("LP_NUM_THREADS","1")
    if key.startswith("ui-"):
        import review_a3_ui as ui
        return ui.icons() if key=="ui-icons" else ui.screen_review()
    if key.startswith(("npc-","monster-")):
        from review_a3_cast import review as cast
        return cast(key)
    if key.endswith("-arms"):
        from review_a3_weapons import review as weapons
        weapons(key)
    else:
        polish(key)

if __name__=="__main__":
    review(sys.argv[1])
