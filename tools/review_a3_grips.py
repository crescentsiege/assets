"""Check both palms against their sockets in every fitted frame, then capture the mounted stances."""
from pathlib import Path
import sys,tomllib
import numpy as np
import review_a1 as viewer
from review_a3_sets import DEST,report
from review_a3_weapons import glb,rotation,review
sys.path.insert(0,str(viewer.ROOT/"src/item/starter"))
from arsenal import SETS,folder

def measure(key,body,arm):
    root=viewer.PACKAGE
    desc=tomllib.loads((root/"chr"/body/key/"equipped"/(arm.stance+".cschr")).read_text())
    rig,_=glb(root/desc["skeleton"]);motion,data=glb(root/desc["timeline"])
    local=np.tile(np.eye(4),(len(rig["nodes"]),len(data(motion["animations"][0]["samplers"][0]["output"])),1,1))
    for m,node in zip(local,rig["nodes"]):m[:,:3,3]=node.get("translation",[0,0,0])
    anim=motion["animations"][0]
    for channel in anim["channels"]:
        target=channel["target"];j=local[target["node"]]
        values=data(anim["samplers"][channel["sampler"]]["output"])
        if target["path"]=="rotation":j[:,:3,:3]=[rotation(q) for q in values]
        elif target["path"]=="translation":j[:,:3,3]=values
    for i,node in enumerate(rig["nodes"]):
        for child in node.get("children",[]):local[child]=local[i]@local[child]
    plug=tomllib.loads((root/folder(key,arm)/(arm.name+".csplug")).read_text())
    lead,support=(14,17) if arm.side=="left" else (17,14)
    other_palm=local[support]@np.array([-.012 if support==17 else .012,-.081,.016,1])
    contact={"two_handed":(0,-.178,0),"staff":(0,.29,0),"bow":(.162 if arm.form=="willow" else .162*1.24,0,0)}[arm.stance]
    local_target=rotation(plug["rotation"])@contact+np.array(plug["offset"])
    target=local[lead]@np.r_[local_target,1]
    distance=np.linalg.norm((other_palm-target)[:,:3],axis=1)
    checks=[]
    for c in tomllib.loads((root/desc["clips"]).read_text())["clip"]:
        if not c["name"].endswith("_"+arm.stance):continue
        end=c["end"]
        if c["name"]=="shoot_bow":
            end=min(end,c["start"]+int(.59*(end-c["start"])))
        checks.extend(distance[c["start"]:end+1])
    worst=max(checks)*1000
    if worst>.5:raise ValueError(f"{key}: support hand misses contact by {worst:.2f} mm")
    return len(checks),worst
def run():
    viewer.CHANNEL="review-support-grips"
    dest=DEST/"support-grips";dest.mkdir(parents=True,exist_ok=True)
    rows=[];assets=[]
    for key,(body,arms) in SETS.items():
        review(key+"-arms")
        for arm in arms:
            if arm.stance not in {"bow","staff","two_handed"}:continue
            frames,error=measure(key,body,arm)
            rows.append(f"| [{key}](../{key}-arms/mounts.png) | {arm.stance} | {frames} | {error:.4f} |")
            assets.extend([f"{folder(key,arm)}/{arm.name}.csplug",f"chr/{body}/{key}/equipped/{arm.stance}.cschr"])
    report(dest,"Supporting-hand fittings","Both palms follow the sword or staff grip. The draw hand contacts the bowstring up to release. The six equipped timelines preserve the base clip table.",[],assets)
    with (dest/"REVIEW.md").open("a") as file:
        file.write("\n| Equipped sheet | Stance | Contact frames | Maximum error (mm) |\n|---|---|---:|---:|\n"+"\n".join(rows)+"\n")
if __name__=="__main__":run()
