"""Render the eight starter looks and the bodies’ complete clip libraries."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import sys
import tomllib

import review_a1 as viewer
from review_fitting import review as review_fitting
from check_starter_uv import metrics, mesh_arrays

sys.path.append(str(viewer.ROOT / "src/chr/starter"))
from proportions import BODIES

DEST = Path("/tmp/cs-review/a3/bodies")


def capture_group(jobs):
    # Fit the whole strip together if a hand or a falling shoulder touches the border.
    with ThreadPoolExecutor(max_workers=8) as pool:
        for _ in range(4):
            clipped = {job[1] for job,edge in zip(jobs,pool.map(viewer.capture,jobs)) if edge}
            if not clipped:
                return
            jobs = [(*job[:7],job[7]*1.18,*job[8:]) for job in jobs if job[1] in clipped]
    raise ValueError(f"could not fit {clipped}")


def filmstrips(body,work):
    key=body.key
    asset=f"chr/{body.path}/base.cschr"
    descriptor=tomllib.loads((viewer.PACKAGE/asset).read_text())
    clips=tomllib.loads((viewer.PACKAGE/descriptor["clips"]).read_text())["clip"]
    if descriptor["clips"].startswith(f"chr/{key}/"):
        viewer.timing(clips,work/key/"timing",asset,viewer.STORE/"review/a3-timing"/key)
    for clip in clips:
        name=clip["name"]
        folder=work/key/name
        target=(0.,.89,-.32) if name.startswith("die") else (0.,.99,.04)
        local=[round((clip["end"]-clip["start"])*i/5) for i in range(6)]
        jobs=[(str(i),folder,asset,name,clip["start"]+frame,27,target,4.94,4,(196,246))
              for i,frame in enumerate(local)]
        capture_group(jobs)
        viewer.sheet(DEST/key/"filmstrips"/(name+".png"),f"{body.title}   /   {name}",
                     [(f"{f:02d} f",folder/f"{i}.png") for i,f in enumerate(local)],6,(190,244))
    print(f"{key}: {len(clips)} six-frame strips.",flush=True)



def write_index():
    """Link every exported filmstrip and reject a missing or stale clip set."""
    columns = {}
    for key,body in BODIES.items():
        source = viewer.PACKAGE/"chr"/body.path/"base.cschr"
        if not source.is_file():
            continue
        desc = tomllib.loads(source.read_text())
        clips = tomllib.loads((viewer.PACKAGE/desc["clips"]).read_text())["clip"]
        names = [c["name"] for c in clips]
        paths = {p.stem for p in (DEST/key/"filmstrips").glob("*.png")}
        if paths != set(names):
            raise ValueError(f"{key}: filmstrip inventory differs from the clip table")
        columns[key] = names
    lines = ["# A3 body review", "", "[Lineup](lineup.png) · [Faces](faces.png) · [Side profiles](profiles.png) · [Unpainted heads](clay.png) · [UV checker](uv-check.png) · [Footwear](footwear.png)", "",
             "## Turnarounds", ""]
    if (DEST.parent/"bodies-before-rework/lineup.png").exists():
        lines[4:4]=["[Previous lineup](../bodies-before-rework/lineup.png) · [Previous faces](../bodies-before-rework/faces.png)",""]
    lines.extend(f"- [{BODIES[k].title}]({k}/turnaround.png)" for k in columns)
    lines.extend(["", "## Exported proportions and UVs", "",
                  "Height runs from the sole to the highest hair or horn in the rest pose. UV aspect is the area-weighted 95th percentile across the upper-body triangles. A square mapped without distortion has aspect 1.", "",
                  "| Body | Height | LOD 0 | LOD 1 | LOD 2 | LOD 3 | Upper UV aspect |",
                  "|---|---:|---:|---:|---:|---:|---:|"])
    for key in columns:
        body=BODIES[key]
        source=viewer.PACKAGE/"chr"/body.path/"base.cschr"
        parts=tomllib.loads(source.read_text())["parts"]
        stats={slot:metrics(viewer.PACKAGE/path) for slot,path in parts.items()}
        positions=[next(mesh_arrays(viewer.PACKAGE/path))[0][:,1] for path in parts.values()]
        height=max(pos.max() for pos in positions)-min(pos.min() for pos in positions)
        totals=[sum(s[lod][0] for s in stats.values()) for lod in range(4)]
        lines.append("| "+body.title+f" | {height:.3f} m | "+" | ".join(map(str,totals))+f" | {stats['upper'][0][1]:.2f} |")
    lines.extend(["", "## Filmstrips", "",
                  "Each strip samples six frames. Frame labels count from the start of the clip.", "",
                  "| Clip | "+" | ".join(BODIES[k].title for k in columns)+" |",
                  "|---"*(len(columns)+1)+"|"])
    all_names = dict.fromkeys(name for names in columns.values() for name in names)
    for name in all_names:
        links = [f"[Open]({k}/filmstrips/{name}.png)" if name in names else "—" for k,names in columns.items()]
        lines.append("| "+name+" | "+" | ".join(links)+" |")
    path = DEST/"REVIEW.md"
    path.write_text("\n".join(lines)+"\n")
    path.chmod(0o644)


def review(poses_only=False, refinements=False):
    viewer.CHANNEL = "review-a3-body-refinements" if refinements else "review-a3-bodies"
    # Each capture is an independent, small scene.
    os.environ.setdefault("RAYON_NUM_THREADS","1")
    os.environ.setdefault("LP_NUM_THREADS","1")
    DEST.mkdir(parents=True,exist_ok=True)
    os.chmod(DEST,0o755)
    bodies = {key:body for key,body in BODIES.items() if (viewer.PACKAGE/"chr"/body.path/"base.cschr").is_file()}
    titles = {key:body.title for key,body in bodies.items()}
    with TemporaryDirectory(prefix="a3-captures-",dir=viewer.STORE) as workdir:
        work=Path(workdir)
        looks=[]
        portraits=[]
        profiles=[]
        face_profiles=[]
        feet=[]
        for key,title in titles.items():
            asset = f"chr/{bodies[key].path}/base.cschr"
            group=work/key
            target=(0.,1.0,.02)
            jobs=[(name,group,asset,"idle",0,angle,target,4.60,2,(400,560))
                  for name,angle in (("Front",0),("Three-quarter",38),("Back",180),("Profile",90))]
            if refinements:
                jobs=[j for j in jobs if j[0] in {"Front","Profile"}]
            capture_group(jobs)
            if not refinements:
                viewer.sheet(DEST/key/"turnaround.png",title,
                             [(j[0],group/(j[0]+".png")) for j in jobs],4,(345,500))
            label = title.replace(" Accord","").replace(" Dominion","")
            looks.append((label,group/"Front.png"))
            profiles.append((label,group/"Profile.png"))
            # A bust intentionally meets the bottom frame boundary.
            height=1.79 if "beast" in key else 1.64 if "elf" in key else 1.62
            if "elf" in key:
                height+=.030
            distance = 1.45 if "beast" in key else .99
            viewer.capture(("portrait",group,asset,"idle",0,8,(0.,height,.025),distance,2,(360,390)))
            portraits.append((label,group/"portrait.png"))
            profile_z=.14 if "beast" in key else .025
            viewer.capture(("jaw",group,asset,"idle",0,90,(0.,height,profile_z),distance,2,(360,390)))
            face_profiles.append((label,group/"jaw.png"))
            if refinements:
                continue
            viewer.capture(("feet",group,asset,"idle",0,30,(0.,.23,.05),1.24 if "beast" in key else 1.13,
                            8,(380,390)))
            feet.append((label,group/"feet.png"))
        viewer.sheet(DEST/"lineup.png","Crescent · starter bodies",looks,4,(266,365))
        viewer.sheet(DEST/"faces.png","Crescent · faces and head shapes",portraits,4,(278,300))
        viewer.sheet(DEST/"profiles.png","Crescent · side profiles",profiles+face_profiles,8,(231,310))
        if refinements:
            if (DEST/"REVIEW.md").exists():
                write_index()
            return
        viewer.sheet(DEST/"footwear.png","Crescent · trousers, bindings and footwear",feet,4,(276,283))
        print("Turnarounds, lineup and faces ready.",flush=True)
        if poses_only:
            return
        review_fitting(DEST)
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = [pool.submit(filmstrips,body,work) for body in bodies.values()]
            for future in futures:
                future.result()
        write_index()


if __name__=="__main__":
    review("--poses-only" in sys.argv, "--refinements" in sys.argv)
