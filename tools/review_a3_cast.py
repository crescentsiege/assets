"""Character turnarounds and six-frame strips from the release under review."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import tomllib
import review_a1 as viewer
from review_a3_sets import DEST,report

def review(key):
    group,short=key.split("-",1)
    if group=="npc":
        sys.path.insert(0,str(viewer.ROOT/"src/npc"))
        from residents import RESIDENTS
        title=RESIDENTS[short].name+" · "+short
        center=(0.,.97,.02)
        distance=4.45
        asset=f"npc/{short}/resident.cschr"
    else:
        sys.path.insert(0,str(viewer.ROOT/"src/npc"))
        from fauna import ANIMALS
        animal=ANIMALS[short]
        title=short.replace("-"," ").title()
        center=(0.,animal.height*.50,0.)
        distance=max(animal.height,animal.span)*2.55
        asset=f"npc/{short}/creature.cschr"
    dest=DEST/key
    desc=tomllib.loads((viewer.PACKAGE/asset).read_text())
    clips=tomllib.loads((viewer.PACKAGE/desc["clips"]).read_text())["clip"]
    with TemporaryDirectory(dir=viewer.STORE) as temp:
        work=Path(temp)
        sheets=[dest/"turnaround.png"]
        views=[("Front",0),("Three-quarter",32),("Profile",90),("Back",180)]
        viewer.capture_groups([(label,work,asset,"idle",0,az,center,distance,4,(335,380)) for label,az in views])
        viewer.sheet(sheets[0],title,[(label,work/(label+".png")) for label,_ in views],4,(320,365))
        for clip in clips:
            name=clip["name"]
            frames=[round(clip["start"]+i*(clip["end"]-clip["start"])/5) for i in range(6)]
            folder=work/name
            target=center if group!="npc" or name!="die" else (0.,.83,-.47)
            viewer.capture_groups([(str(i),folder,asset,name,f,33,target,distance*1.2,7,(196,224)) for i,f in enumerate(frames)])
            strip=dest/(name+".png")
            viewer.sheet(strip,title+"  /  "+name,[(str(f-clip["start"])+" f",folder/f"{i}.png") for i,f in enumerate(frames)],6,(186,212))
            sheets.append(strip)
    report(dest,title,"Turnaround and six sampled frames of every authored clip, captured from the packaged character.",sheets,[asset])
