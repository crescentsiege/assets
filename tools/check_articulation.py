"""Exercise creature animation and check player contact with the ground."""
from pathlib import Path
import tomllib

import numpy as np

from measure_quality import GLB
from eye_contacts import CENTRES, check_eyes, intersects, lobes

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/"package"


def read(path):
    return tomllib.loads(path.read_text())


def skin_transforms(skeleton,animation,tracks):
    """Map bind-space points to posed positions at the sampled frames."""
    nodes=skeleton.doc["nodes"]
    n,frames=len(nodes),len(tracks[0])
    world=np.tile(np.eye(4),(n,frames,1,1))
    for index,node in enumerate(nodes):
        world[index,:,:3,3]=node["translation"]
    for channel,data in zip(animation["channels"],tracks,strict=True):
        target=channel["target"]
        transform=world[target["node"]]
        if target["path"]=="translation":
            transform[:,:3,3]=data
        else:
            assert target["path"]=="rotation"
            x,y,z,w=data.T
            transform[:,:3,:3]=np.array([
                [1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]).transpose(2,0,1)
    for index,node in enumerate(nodes):
        for child in node.get("children",[]):
            world[child]=world[index]@world[child]
    # The local writer emits contiguous column-major inverse bind matrices.
    a=skeleton.doc["accessors"][skeleton.doc["skins"][0]["inverseBindMatrices"]]
    view=skeleton.doc["bufferViews"][a["bufferView"]]
    assert a["type"]=="MAT4" and a["componentType"]==5126 and view.get("byteStride",64)==64
    inverse=np.frombuffer(skeleton.region(view),dtype="<f4",count=n*16,offset=a.get("byteOffset",0))
    return world@inverse.reshape(n,4,4).transpose(0,2,1)[:,None]


def height_transforms(skeleton,animation,tracks):
    return skin_transforms(skeleton,animation,tracks)[:,:,1,:]


def mesh_heights(model,mesh,vertical):
    lowest=np.full(vertical.shape[1],np.inf)
    for prim in model.doc["meshes"][mesh]["primitives"]:
        attrs=prim["attributes"]
        points,joints,weights=[np.asarray(model.array(attrs[k])) for k in ("POSITION","JOINTS_0","WEIGHTS_0")]
        points=np.c_[points,np.ones(len(points))]
        heights=sum(np.einsum("ptd,pd->pt",vertical[idx],points*w[:,None])
                    for idx,w in zip(joints.T,weights.T,strict=True) if w.max()>0)
        lowest=np.minimum(lowest,heights.min(axis=0))
    return lowest


def check_contacts(skeleton,animation,tracks,clips,desc,contacts):
    levels=4
    vertical=height_transforms(skeleton,animation,tracks)
    heights=np.full((levels,vertical.shape[1]),np.inf)
    for part in desc["parts"].values():
        model=GLB(PACKAGE/part)
        for i in range(levels):
            [mesh]=[node["mesh"] for node in model.doc["nodes"] if node["name"]==f"lod{i}"]
            heights[i]=np.minimum(heights[i],mesh_heights(model,mesh,vertical))
    # Changing distance must preserve the frame that contacts the floor.
    for i,lowest in enumerate(heights):
        assert lowest.min()>=-.001, (desc["skeleton"],i,lowest.argmin(),lowest.min())
    for clip in clips:
        name=clip["name"]
        if name not in contacts and name!="die":
            continue
        start,end=clip["start"],clip["end"]
        frame=end if name=="die" else start+heights[0,start:end+1].argmin()
        assert np.all(heights[:,frame]<.01),(desc["skeleton"],name,frame,heights[:,frame])


def sitting_heights(desc):
    skeleton=GLB(PACKAGE/desc["skeleton"])
    timeline=GLB(PACKAGE/desc["timeline"])
    clips=read(PACKAGE/desc["clips"])["clip"]
    frames=[frame for clip in clips if clip["name"].startswith(("sit_down","sitting","stand_up"))
            for frame in range(clip["start"],clip["end"]+1)]
    anim,=timeline.doc["animations"]
    tracks=[]
    for channel in anim["channels"]:
        sampler=anim["samplers"][channel["sampler"]]
        tracks.append(np.array(timeline.array(sampler["output"]))[frames])
    return frames,height_transforms(skeleton,anim,tracks)


def check_player_sleeves():
    """Require moving, weighted sleeve joints on the modular player bodies."""
    names = [f"{part}_{side}" for side in ("l", "r")
             for part in ("clavicle", "upper_arm_roll", "elbow_fold")]
    timelines = {}
    rigs = {}
    count = 0
    for path in sorted((PACKAGE/"chr").rglob("*.cschr")):
        desc = read(path)
        key = desc["skeleton"]
        if key not in rigs:
            skel = GLB(PACKAGE/key)
            nodes = skel.doc["nodes"]
            assert skel.doc["skins"][0]["joints"] == list(range(len(nodes))), key
            rig = [node["name"] for node in nodes]
            assert len(rig) >= 24 and rig[18:24] == names, key
            assert rig[14] == "hand_l" and rig[17] == "hand_r", key
            rigs[key] = nodes
        nodes = rigs[key]
        track = desc["timeline"]
        if track not in timelines:
            tl = GLB(PACKAGE/track)
            anim, = tl.doc["animations"]
            animated = set()
            for channel in anim["channels"]:
                target = channel["target"]
                if target["path"] != "rotation" or target["node"] < 18:
                    continue
                sampler = anim["samplers"][channel["sampler"]]
                data = np.array(tl.array(sampler["output"]))
                assert np.allclose(np.linalg.norm(data, axis=1), 1, atol=1e-5), track
                if np.ptp(data, axis=0).max() > .001:
                    animated.add(target["node"])
            assert animated.issuperset(range(18, 24)), (track, animated)
            timelines[track] = [node["name"] for node in tl.doc["nodes"]]
        assert timelines[track] == [node["name"] for node in nodes], path
        layer = desc["layers"]["upper"]
        assert layer["first"] == 8 and layer["last"] == len(nodes)-1, path
        top = GLB(PACKAGE/desc["parts"]["upper"])
        assert top.doc["nodes"][:len(nodes)] == nodes, path
        slot, = (node for node in top.doc["nodes"] if node["name"] == "lod0")
        used = set()
        for prim in top.doc["meshes"][slot["mesh"]]["primitives"]:
            attrs = prim["attributes"]
            indices = np.array(top.array(attrs["JOINTS_0"]))
            weights = np.array(top.array(attrs["WEIGHTS_0"]))
            used.update(indices[weights > .05])
        assert used.issuperset(range(18, 24)), (path, set(range(18, 24))-used)
        count += 1
    assert count and timelines
    print(f"Animated sleeve weights on {count} player descriptors and {len(timelines)} timelines.")


def check_seated_fits():
    from review_outfits import outfits
    # Shared parts need only one test per rig and animation library.
    transforms={}
    checked=set()
    count=0
    for _,_,asset in outfits():
        desc=read(PACKAGE/asset)
        key=tuple(desc[k] for k in ("skeleton","clips","timeline"))
        if key not in transforms:
            transforms[key]=sitting_heights(desc)
        frames,vertical=transforms[key]
        for slot,part in desc["parts"].items():
            if (key,part) in checked:
                continue
            checked.add((key,part))
            model=GLB(PACKAGE/part)
            for node in model.doc["nodes"]:
                if "mesh" not in node:
                    continue
                low=mesh_heights(model,node["mesh"],vertical)
                assert low.min()>=-.001,(part,node["name"],frames[low.argmin()],low.min())
                if slot=="feet":
                    assert np.ptp(low)<.001,(part,node["name"],"sole moved vertically")
                count+=1
    print(f"Sit and rise checked on {len(checked)} distinct fitted parts across {count} meshes.")


def posed_patches(path, level, transforms):
    """Yield bind bounds and posed triangles for each separate patch."""
    model = GLB(PACKAGE / path)
    mesh, = [n["mesh"] for n in model.doc["nodes"] if n.get("name") == f"lod{level}"]
    primitive, = model.doc["meshes"][mesh]["primitives"]
    positions, joints, weights = (np.array(model.array(primitive["attributes"][key]))
                                  for key in ("POSITION", "JOINTS_0", "WEIGHTS_0"))
    triangles = np.array(model.array(primitive["indices"])).reshape(-1, 3)
    points = np.c_[positions, np.ones(len(positions))]
    xyz = sum(np.einsum("ptkd,pd->tpk", transforms[idx, :, :3], points * weight[:, None])
              for idx, weight in zip(joints.T, weights.T, strict=True) if weight.max() > 0)
    for patch in lobes(positions, triangles):
        yield positions[patch], xyz[:, patch]


def check_leg_roots(desc, transforms, shoulder):
    # A side view can hide an open gap between the leg root and the flank.
    # The trunk is the longest upper patch along the spine. In the limb
    # groups only legs reach shoulder height. Feet and claws sit below.
    for level in range(4):
        upper = posed_patches(desc["parts"]["upper"], level, transforms)
        _, trunk = max(upper, key=lambda item: np.ptp(item[0][..., 2]))
        for slot in ("hands", "feet"):
            limbs = posed_patches(desc["parts"][slot], level, transforms)
            legs = [posed for bind, posed in limbs if bind[..., 1].max() > shoulder]
            assert len(legs) == 2, (slot, level)
            for side, leg in enumerate(legs):
                for frame, (body, limb) in enumerate(zip(trunk, leg, strict=True)):
                    assert intersects(body, limb) or intersects(limb, body), (
                        desc["skeleton"], "leg outside trunk", slot, side, level, frame)


def check(asset):
    desc=read(PACKAGE/asset)
    skeleton=GLB(PACKAGE/desc["skeleton"])
    skin,=skeleton.doc["skins"]
    joints=skin["joints"]
    nodes=skeleton.doc["nodes"]
    assert len(joints)==len(nodes) and len({n["name"] for n in nodes})==len(nodes)
    def subtree(i):
        yield i
        for child in nodes[i].get("children",[]):
            yield from subtree(child)
    assert joints==list(subtree(joints[0])),asset
    used=set()
    for section in desc["parts"].values():
        part=GLB(PACKAGE/section)
        assert part.doc["nodes"][:len(nodes)]==nodes and part.doc["skins"][0]["joints"]==joints
        for node in part.doc["nodes"][len(nodes):]:
            for prim in part.doc["meshes"][node["mesh"]]["primitives"]:
                attrs=prim["attributes"]
                weights=np.array(part.array(attrs["WEIGHTS_0"]))
                indices=np.array(part.array(attrs["JOINTS_0"]))
                assert weights.min()>=0 and np.allclose(weights.sum(axis=1),1),section
                assert indices.min()>=0 and indices.max()<len(joints)
                if node["name"]=="lod0":
                    used.update(indices[weights>0])
    # Structural pivots count only if their descendants move visible skin.
    for joint in joints:
        assert used.intersection(subtree(joint)),(asset,nodes[joint]["name"],"unweighted subtree")

    clips=read(PACKAGE/desc["clips"])["clip"]
    timeline=GLB(PACKAGE/desc["timeline"])
    assert timeline.doc["nodes"]==nodes
    anim,=timeline.doc["animations"]
    tracks=[]
    moving=set()
    for channel in anim["channels"]:
        sampler=anim["samplers"][channel["sampler"]]
        data=np.array(timeline.array(sampler["output"]))
        assert np.isfinite(data).all()
        assert len(data)==clips[-1]["end"]+1
        target=channel["target"]
        if target["path"]=="rotation":
            assert np.allclose(np.linalg.norm(data,axis=1),1,atol=1e-5)
        if np.ptp(data,axis=0).max()>.001:
            moving.add(target["node"])
        tracks.append(data)
    assert moving==set(joints),(asset,"static channels",set(joints)-moving)
    poses=np.concatenate(tracks,axis=1)
    samples=[]
    for clip in clips:
        seq=poses[clip["start"]:clip["end"]+1]
        assert np.ptp(seq,axis=0).max()>.01,(asset,clip["name"],"static clip")
        if clip["loop"]=="wrap":
            assert np.allclose(seq[0],seq[-1],atol=1e-5),(asset,clip["name"],"wrap seam")
        key=seq[np.rint(np.linspace(0,len(seq)-1,17)).astype(int)]
        assert all(np.max(abs(old-key))>.001 for old in samples),(asset,clip["name"],"duplicate")
        samples.append(key)
    for clip in clips:
        assert not any(event["kind"].startswith("trail_") for event in clip["events"]),asset
    if asset.split("/")[1] in ("chalk-burrower","ledge-hart"):
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run",clips[7]["name"]))
    if asset.split("/")[1] in ("lamp-gnat","copperthroat-kite"):
        check_contacts(skeleton,anim,tracks,clips,desc,("land",))
    if asset.split("/")[1]=="fenback":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","splash_strike","land"))
    if asset.split("/")[1] in ("sluice-crab","scale-back","silt-heron","outlet-drake","chimeback","fanfoot-skater"):
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run",clips[7]["name"]))
    if asset.split("/")[1]=="brine-lantern":
        check_contacts(skeleton,anim,tracks,clips,desc,("settle",))
    if desc["skeleton"]=="npc/reedspoon/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","sift_reeds"))
    if desc["skeleton"]=="npc/reed-skipper/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","bank_leap","land"))
    if desc["skeleton"]=="npc/waxwing-moth/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("alight",))
    if desc["skeleton"]=="npc/bramble-vixen/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","feint"))
    if desc["skeleton"]=="npc/slateback-boar/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","shoulder_rush"))
    if desc["skeleton"]=="npc/scree-ram/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","ridge_charge"))
    if desc["skeleton"]=="npc/bellcap-crawler/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","shell_brace"))
    if desc["skeleton"]=="npc/hollow-warden/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","kneel"))
    if desc["skeleton"]=="npc/pool-drake/creature.skel.glb":
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run","ripple_breath"))
    if asset.split("/")[1] in ("wick-otter","tidecrest-otter","sillback"):
        check_contacts(skeleton,anim,tracks,clips,desc,("idle","walk","run"))
    name = asset.split("/")[1]
    shoulder = {"chalk-burrower": .21, "fanfoot-skater": .39}
    if name in shoulder:
        check_leg_roots(desc, skin_transforms(skeleton, anim, tracks), shoulder[name])
    if name in CENTRES:
        check_eyes(name, PACKAGE / desc["parts"]["head"])
    print(f"{asset} · {len(joints)} animated joints · {len(clips)} distinct motions · {len(poses)} frames")


if __name__=="__main__":
    check_player_sleeves()
    check_seated_fits()
    policy=read(ROOT/"tools/budgets.toml")["quality"]
    for path in sorted(PACKAGE.glob("npc/*/creature.cschr")):
        asset=path.relative_to(PACKAGE).as_posix()
        if asset not in policy["pending_rigs"]:
            check(asset)
