"""Capture the four worn racial and gender fits of a single class kit."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import sys
import tomllib
import review_a1 as viewer
from review_a3_bodies import BODIES, capture_group

sys.path.insert(0,str(viewer.ROOT/"src/chr/equipment"))
from kits import KITS
from build import triangles

DEST=Path("/tmp/cs-review/a3/armour")

def review(key):
    kit=KITS[key]
    viewer.CHANNEL="review-a3-armour-"+key
    os.environ.setdefault("LP_NUM_THREADS","1")
    os.environ.setdefault("RAYON_NUM_THREADS","1")
    dest=DEST/key
    panels=[]
    with TemporaryDirectory(dir=viewer.STORE) as tmp:
        for body in BODIES.values():
            if (body.cloth>=2)!=kit.solar: continue
            asset=f"chr/{body.path}/{key}/worn.cschr"
            folder=Path(tmp)/body.key
            jobs=[(name,folder,asset,"idle",0,angle,(0,1,.02),4.6,2,(400,560))
                  for name,angle in (("Front",0),("Three-quarter",38),("Back",180))]
            capture_group(jobs)
            for job in jobs:
                panels.append((body.title.split(" · ")[-1]+" · "+job[0],folder/(job[0]+".png")))
        viewer.sheet(dest/"fits.png",kit.title,panels,3,(295,390))

def index():
    rows=["# Starter armour","",
          "Each sheet shows the four fits worn from the front, three-quarter and back. Triangle totals include every visible body part.","",
          "| Set | Nation | Class | Human woman | Human man | Elf or beastfolk woman | Elf or beastfolk man |",
          "|---|---|---|---:|---:|---:|---:|"]
    for key,kit in KITS.items():
        if not (DEST/key/"fits.png").is_file(): continue
        counts=[]
        for body in BODIES.values():
            if (body.cloth>=2)!=kit.solar: continue
            path=viewer.PACKAGE/"chr"/body.path/key/"worn.cschr"
            parts=tomllib.loads(path.read_text())["parts"]
            counts.append(str(sum(triangles(viewer.PACKAGE/p)[0] for p in parts.values())))
        rows.append("| "+" | ".join([f"[{kit.title}]({key}/fits.png)",
                                      "Solar" if kit.solar else "Lunar",kit.role.title(),*counts])+" |")
    (DEST/"REVIEW.md").write_text("\n".join(rows)+"\n")

if __name__=="__main__":
    if sys.argv[1]=="--index": index()
    else: review(sys.argv[1])
