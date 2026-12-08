"""Inspect plug mounting at the animated joint and at character scale."""
from pathlib import Path
from tempfile import TemporaryDirectory
import struct,json,sys,tomllib
import numpy as np
import review_a1 as viewer
from review_a3_sets import DEST,report
sys.path.insert(0,str(viewer.ROOT/"src/item/starter"))
from arsenal import SETS,folder

def glb(path):
    raw=path.read_bytes()
    size,=struct.unpack_from("<I",raw,12)
    doc=json.loads(raw[20:20+size])
    def values(index):
        acc=doc["accessors"][index]
        view=doc["bufferViews"][acc["bufferView"]]
        width={"VEC3":3,"VEC4":4}[acc["type"]]
        return np.frombuffer(raw,"<f4",acc["count"]*width,28+size+view.get("byteOffset",0)+acc.get("byteOffset",0)).reshape(-1,width)
    return doc,values

def rotation(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])

def mounted_bounds(desc,frame,plug):
    skel,_=glb(viewer.PACKAGE/desc["skeleton"])
    timeline,vec=glb(viewer.PACKAGE/desc["timeline"])
    anim=timeline["animations"][0]
    nodes=skel["nodes"]
    matrices=[np.eye(4) for node in nodes]
    for mat,node in zip(matrices,nodes):
        mat[:3,3]=node.get("translation",(0,0,0))
    for channel in anim["channels"]:
        target=channel["target"]
        mat=matrices[target["node"]]
        value=vec(anim["samplers"][channel["sampler"]]["output"])[frame]
        if target["path"]=="rotation":mat[:3,:3]=rotation(value)
        elif target["path"]=="translation":mat[:3,3]=value
    for i,node in enumerate(nodes):
        for child in node.get("children",[]): matrices[child]=matrices[i]@matrices[child]
    joint=next(i for i,n in enumerate(nodes) if n["name"]==plug["joint"])
    mesh,data=glb(viewer.PACKAGE/plug["mesh"])
    points=data(mesh["meshes"][0]["primitives"][0]["attributes"]["POSITION"])
    local=points@rotation(plug["rotation"]).T+np.array(plug["offset"])
    return local@matrices[joint][:3,:3].T+matrices[joint][:3,3]

def review(key):
    short=key.removesuffix("-arms")
    body,arms=SETS[short]
    dest=DEST/key
    panels=[];assets=[]
    with TemporaryDirectory(dir=viewer.STORE) as tmp:
        for arm in arms:
            asset=f"chr/{body}/{short}/equipped/{arm.stance}.cschr"
            desc=tomllib.loads((viewer.PACKAGE/asset).read_text())
            clips=tomllib.loads((viewer.PACKAGE/desc["clips"]).read_text())["clip"]
            idle=next(c for c in clips if c["name"]=="stance_idle_"+arm.stance)
            frame=idle["start"]+6
            path=f"{folder(short,arm)}/{arm.name}.csplug"
            plug=tomllib.loads((viewer.PACKAGE/path).read_text())
            points=mounted_bounds(desc,frame,plug)
            center=(points.max(axis=0)+points.min(axis=0))/2
            angle=-33 if arm.side=="right" else 38
            poses=[("Grip and head",center,max(1.15,np.linalg.norm(np.ptp(points,axis=0))*2.55),angle,frame,idle["name"]),
                   ("Worn",(0.,1.03,.20),5.65,angle,frame,idle["name"])]
            if "trail" in plug:
                hit=next(c for c in clips if c["name"]=="attack_"+arm.stance)
                events={e["kind"]:e["frame"] for e in hit["events"]}
                assert events["trail_start"]<events["hit0"]<events["trail_end"]
                poses.append(("Trail at impact",(0.,1.04,.16),5.95,-60,events["hit0"],hit["name"]))
            elif arm.stance=="bow":
                shot=next(c for c in clips if c["name"]=="shoot_bow")
                poses.append(("Release",(0.,1.05,.22),5.7,54,shot["start"]+17,shot["name"]))
            else:
                guard=next(c for c in clips if c["name"]=="guard_shield")
                poses.append(("Guard",(0.,1.04,.16),5.25,37,guard["start"]+14,guard["name"]))
            group=Path(tmp)/arm.name
            for title,target,distance,az,f,clip in poses:
                job=(title,group,asset,clip,f,az,list(map(float,target)),float(distance),3,(490,550))
                if title=="Grip and head":
                    viewer.capture(job)
                else:
                    viewer.capture_groups([job])
                panels.append((arm.name+" · "+title,group/(title+".png")))
            assets+=[path,asset]
            if arm.stance=="dagger":assets.append(f"{folder(short,arm)}/{arm.name}-left.csplug")
        sheet=dest/"mounts.png"
        viewer.sheet(sheet,short.replace("-"," ").title()+" · hand mounts",panels,3,(410,445))
    report(dest,short+" arms","The close view follows the equipped plug. The full figure wears the class armour in its named stance.",[sheet],assets)
