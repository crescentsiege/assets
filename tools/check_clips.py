#!/usr/bin/env python3
"""Check action coverage, loop closure and foot/trail timing on the exported timeline."""
from pathlib import Path
import argparse
import csv
import json
import struct
import tomllib

import numpy as np

from check_provenance import require
from entity_clips import clip_choices

BODY = Path(__file__).resolve().parents[1]/"package/chr/human_f"
ACTIONS = ("idle walk run walk_back hit guard die sit_down sitting stand_up attack attack_moving "
           "cast_start cast_release shoot stance_idle emote talk skill").split()
STANCES = "one_handed two_handed dagger bow staff mace shield".split()


def check(timeline, clip_file, legacy=False):
    data = timeline.read_bytes()
    size, = struct.unpack_from("<I", data, 12)
    doc = json.loads(data[20:20+size])
    animation, = doc["animations"]
    require(animation["extensions"]["CS_timeline"]["frame_rate"] == 30, "timeline rate")
    def samples(index):
        accessor = doc["accessors"][index]
        view = doc["bufferViews"][accessor["bufferView"]]
        width = {"SCALAR":1,"VEC4":4,"VEC3":3}[accessor["type"]]
        return np.frombuffer(data, "<f4", count=accessor["count"]*width,
                             offset=28+size+view["byteOffset"]+accessor.get("byteOffset",0)).reshape(-1,width)
    channels = {}
    for channel in animation["channels"]:
        sampler = animation["samplers"][channel["sampler"]]
        target = channel["target"]
        channels[doc["nodes"][target["node"]]["name"],target["path"]] = samples(sampler["output"])
        times = samples(sampler["input"])[:,0]
        require(np.max(np.abs(times-np.arange(len(times))/30)) < 1e-5, "sample times")
    rest = {node["name"]:node["translation"] for node in doc["nodes"]}

    def ankle_at_rest(side):
        return sum(rest[j][1] for j in ("hips","thigh_"+side,"knee_"+side,"ankle_"+side))

    def ankle_position(frame, side):
        height = channels["root","translation"][frame,1] + rest["hips"][1]
        forward = rest["hips"][2] + channels["root","translation"][frame,2]
        pitch = 0
        for node in ("thigh_", "knee_", "ankle_"):
            name = node + side
            _, y, z = rest[name]
            height += y*np.cos(pitch)-z*np.sin(pitch)
            forward += y*np.sin(pitch)+z*np.cos(pitch)
            x, qy, qz, w = channels[name,"rotation"][frame]
            require(abs(qy)+abs(qz)<1e-6, "expected sagittal gait")
            pitch += 2*np.arctan2(x,w)
        return height, forward

    clips = tomllib.loads(clip_file.read_text())["clip"]
    names = {clip["name"] for clip in clips}
    needed = {*ACTIONS, *(a+"_one_handed" for a in ACTIONS), *("stance_idle_"+s for s in STANCES)}
    if not legacy:
        contexts = {"idle","stance_idle","walk","walk_back","run","guard","attack","attack_moving","skill"}
        needed.update(f"{action}_{stance}" for action in contexts for stance in STANCES)
        needed.update({"shoot_bow","cast_start_staff","cast_release_staff","cast_start_mace","cast_release_mace"})
    require(needed <= names and len(names)==len(clips), "missing or duplicate clips")
    by_name = {clip["name"]: clip for clip in clips}
    contacts = trails = 0
    drift = dict.fromkeys(("walk", "run", "walk_back", "attack_moving"), 0.0)
    for clip in clips:
        if clip["name"].startswith(("sit_down", "sitting", "stand_up")):
            # Ignore the breathing loop above the waist. The legs and root
            # must meet exactly at both ends of the seated hold.
            suffix = "_one_handed" if clip["name"].endswith("_one_handed") else ""
            hold = by_name["sitting"+suffix]
            contact = clip["end"] if clip["name"].startswith("sit_down") else clip["start"]
            for (node, _), samples in channels.items():
                if node in {"root", "hips"} or node.startswith(("thigh_", "knee_", "ankle_")):
                    require(np.allclose(samples[contact], samples[hold["start"]], atol=1e-6),
                            f"{clip['name']} jumps at seated contact on {node}")
            for frame in range(clip["start"], clip["end"] + 1):
                for side in ("l", "r"):
                    y, z = ankle_position(frame, side)
                    rest_z = sum(rest[j][2] for j in ("hips","thigh_"+side,"knee_"+side,"ankle_"+side))
                    require(abs(z-rest_z) < 1e-5 and abs(channels["root","translation"][frame,0]) < 1e-5,
                            f"{clip['name']} frame {frame} slid the {side} boot")
                    require(abs(y-ankle_at_rest(side)) < 1e-5,
                            f"{clip['name']} frame {frame} changed {side} boot height")
                    pitch = sum(2*np.arctan2(q[0], q[3]) for q in (
                        channels[j+side, "rotation"][frame] for j in ("thigh_", "knee_", "ankle_")))
                    require(abs(pitch) < 1e-5, f"{clip['name']} frame {frame} rolled {side} boot")
        name, first, last = clip["name"], clip["start"], clip["end"]
        stance = next((s for s in STANCES if name.endswith("_"+s)), None)
        action = name.removesuffix("_"+stance) if stance else name
        require(clip["rate"]==30 and 0 <= first <= last < len(times), name)
        if name=="idle" and not legacy:
            require(clip["loop"]=="wrap" and all(np.allclose(v[first],v[last],atol=1e-6)
                                                  for v in channels.values()),"idle loop closure")
            for node in ("shoulder_l","elbow_l","hand_l","shoulder_r","elbow_r","hand_r"):
                rotations=channels[node,"rotation"][first:last+1]
                require(np.ptp(rotations,axis=0).max()>.005,f"{node} is rigid during idle")
        if stance and action in {"idle", "stance_idle", "walk", "walk_back", "run"}:
            plain = by_name[action]
            for joint in ("root", "hips", "spine", "chest", "neck", "head"):
                rotations = channels.get((joint, "rotation"))
                if rotations is not None:
                    # These joints inherit the base action while the arms hold the weapon.
                    reference = rotations[plain["start"]:plain["end"]+1]
                    posed = rotations[first:last+1]
                    require(posed.shape == reference.shape and np.allclose(posed, reference, atol=1e-6),
                            f"{timeline.parent.name} {name}: {joint} differs from {action}")
        events = {e["kind"]:e["frame"] for e in clip["events"]}
        require(all(first<=f<=last for f in events.values()), name+" event range")
        if action in {"walk","run","walk_back","attack_moving"}:
            if action!="attack_moving":
                require(clip["loop"]=="wrap" and all(np.allclose(v[first],v[last],atol=1e-6)
                                                      for v in channels.values()),name+" loop closure")
            for side, kind in (("l","sound0"),("r","sound1")):
                frame = events[kind]
                before, contact, after = (ankle_position(frame+i,side)[0] for i in (-1,0,1))
                require(before>contact+.0003 and abs(contact-ankle_at_rest(side))<1e-5 and abs(after-contact)<1e-5,
                        f"{name} {kind}: ankle heights {before}, {contact}, {after}")
                contacts += 1
                if not legacy:
                    # Follow the actual planted samples, including a support phase
                    # that crosses the last frame of the loop.
                    speed = {"walk":1.5, "run":4.5, "walk_back":-1.5, "attack_moving":1.5}[action]
                    heel = ankle_position(frame, side)[1]
                    for step in range(1, last-first):
                        sample = first + (frame-first+step) % (last-first)
                        height, forward = ankle_position(sample, side)
                        if abs(height-ankle_at_rest(side)) > 0.0001:
                            break
                        error = abs(forward-heel + speed*step/clip["rate"])
                        drift[action] = max(drift[action], error)
        if stance and stance!="bow" and action in {"attack","attack_moving","skill"}:
            require(events["trail_start"] < events["hit0"] < events["trail_end"],name+" trail ordering")
            trails += 1
        if stance=="bow":
            require(not {"trail_start","trail_end"} & events.keys(),name+" bow trail")
    print(f"Animation checks passed: {len(clips)} clips, {contacts} foot contacts, {trails} swing windows.")


    return names, rest, drift


def check_resident_takes(package, bindings, looks, templates):
    """Match all resident choices and compare each joint at the wrap seams."""
    from measure_quality import GLB

    seen = set()
    libraries = set()
    for template in templates:
        look = template["look"]
        asset = looks[look]["character"]
        if not asset.endswith("/resident.cschr") or look in seen:
            continue
        seen.add(look)
        desc = tomllib.loads((package/asset).read_text())
        clips = {c["name"]: c for c in tomllib.loads((package/desc["clips"]).read_text())["clip"]}
        choices = []
        for action, count in (("idle", 3), ("talk", 4)):
            options = clip_choices(bindings, "npc", look, action)
            require(len(set(options)) >= count and set(options) <= clips.keys(),
                    f"{asset} missing {action} variants")
            choices.extend(options)
        if desc["timeline"] in libraries:
            continue
        libraries.add(desc["timeline"])
        source = GLB(package/desc["timeline"])
        animation, = source.doc["animations"]
        tracks = [np.asarray(source.array(sampler["output"])) for sampler in animation["samplers"]]
        frames = np.concatenate(tracks, axis=1)
        reference = frames[clips["idle"]["start"]]
        samples = []
        for name in choices:
            clip = clips[name]
            a, b = clip["start"], clip["end"]
            require(clip["loop"] == "wrap" and b > a, f"{asset} {name} loop")
            require(np.allclose(frames[[a,b]], reference, atol=1e-5), f"{asset} {name} seam")
            poses = frames[np.linspace(a, b, 9).round().astype(int)]
            require(np.ptp(poses, axis=0).max() > .01, f"{asset} {name} is static")
            require(all(np.max(abs(poses-other)) > .01 for other in samples),
                    f"{asset} duplicate take {name}")
            samples.append(poses)
    require(seen, "no public residents")
    print(f"Conversation and idle choices checked on {len(seen)} resident looks and {len(libraries)} timelines.")


def audit(package, report):
    package = package.resolve()
    libraries = {}
    for descriptor in sorted((package/"chr").rglob("*.cschr")):
        desc = tomllib.loads(descriptor.read_text())
        pair = (desc["timeline"], desc["clips"])
        if pair in libraries:
            continue
        legacy = pair[1] == "chr/human_f/base.csclips"
        libraries[pair] = check(package / pair[0], package / pair[1], legacy)
        if not legacy:
            require(max(libraries[pair][2].values()) <= .005, f"{pair[0]}: equipped planted ankle moved more than 5 mm")
    bindings = tomllib.loads((package / "profile/entities/bindings.toml").read_text())["binding"]
    rows = []
    looks = {row["id"]: row for row in tomllib.loads((package/"tables/looks.toml").read_text())["row"]}
    for race in tomllib.loads((package/"tables/races.toml").read_text())["row"]:
        body = Path(race["select_character"])
        desc = tomllib.loads((package/body).read_text())
        require(looks[race["looks"]]["character"] == body.as_posix(), f"{body}: live and selection descriptors differ")
        require("collision" in desc and (package/desc["collision"]).is_file(), f"{body}: no skinned player pick mesh")
        names, rest, drift = libraries[desc["timeline"], desc["clips"]]
        # Verify the shared motion uses this body's actual lower-body bind pose.
        skeleton = (package/desc["skeleton"]).read_bytes()
        size, = struct.unpack_from("<I", skeleton, 12)
        nodes = json.loads(skeleton[20:20+size])["nodes"]
        for joint in nodes:
            name = joint["name"]
            if name in {"root","hips"} or name.startswith(("thigh_","knee_","ankle_")):
                require(np.allclose(joint["translation"], rest[name]), f"{body} {name} bind pose")
        fallback = 0
        for action in ACTIONS:
            for stance in ["none", *STANCES]:
                choices = clip_choices(bindings, "player", race["looks"], action, stance)
                require(choices and all(clip in names for clip in choices), f"{body} unresolved {action} {stance}")
                fallback += stance != "none" and choices == clip_choices(bindings, "player", race["looks"], action)
        rows.append({"body": str(body.parent), "clips":len(names), "base_actions":len(ACTIONS),
                     "stances":len(STANCES), "unarmed_fallbacks":fallback,
                     **{action+"_m":round(value,6) for action,value in drift.items()}})
    require(len(rows)==8, "expected eight playable bodies")
    templates = tomllib.loads((package / "tables/npc_templates.toml").read_text())["row"]
    for template in templates:
        look = template["look"]
        desc = tomllib.loads((package / looks[look]["character"]).read_text())
        names = {clip["name"] for clip in tomllib.loads((package / desc["clips"]).read_text())["clip"]}
        for action in ("idle", "walk", "run", "attack", "hit", "die"):
            choices = clip_choices(bindings, template["kind"], look, action)
            require(choices and all(clip in names for clip in choices), f"template {template['id']} unresolved {action}")
            require(action in choices, f"template {template['id']} maps {action} to {choices}")
    check_resident_takes(package, bindings, looks, templates)
    print(f"ENT-056: explicit idle, walk, run, attack, struck and death clips for {len(templates)} templates.")
    if report:
        with report.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    worst = max(max(row[k] for k in row if k.endswith("_m")) for row in rows)
    print(f"ANI-040: {len(rows)} bodies resolved all actions and stances across {len(libraries)} exported timelines. Maximum planted drift {worst:.6f} m.")
    require(worst <= .005, "planted ankle moved more than 5 mm at stock movement speed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=BODY.parents[1])
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    audit(args.package, args.report)
