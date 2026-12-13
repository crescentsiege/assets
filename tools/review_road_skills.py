"""Capture each launch skill's painted beat from the stock release at the eight-metre camera."""
import argparse
import csv
import hashlib
import json
import math
import subprocess
import sys
import tomllib
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from review_a1 import ROOT, PACKAGE, font
from check_bellwater_stock import packed_icon
from review_skill_context import ACTORS, CAMERA, TARGET, TURN, model, obj

sys.path.insert(0, str(ROOT/"src/fx"))
from road_style import marks, SIGNATURES


def read(path):
    return tomllib.loads(path.read_text())


def rows(name):
    return {row["id"]: row for row in read(PACKAGE/"tables"/(name+".toml"))["row"]}


def class_records(role):
    skills, effects, statuses = rows("skills"), rows("effects"), rows("statuses")
    class_id = list(ACTORS).index(role)+1
    records = []
    for skill in skills.values():
        if class_id not in skill["classes"]:
            continue
        name = Path(skill["icon"]).stem
        mark = marks(role)[name]
        texture = f"fx/road/{role}/{name}.ktx2"
        bindings = {k[:-7]: v for k,v in skill.items() if k.endswith("_effect")}
        if "effect" in statuses.get(skill["id"], {}):
            bindings["held"] = statuses[skill["id"]]["effect"]
        found = []
        for beat, number in bindings.items():
            asset = effects[number]["effect"]
            fx = read((PACKAGE/asset).with_suffix(".effect.toml"))
            if any(texture in part["frames"] for part in fx["part"]):
                found.append((beat, number, asset, fx))
        (beat, number, asset, fx), = found
        assert 1 <= len(fx["part"]) <= 4
        assert sum(p.get("particle", {}).get("max_particles",0) for p in fx["part"]) <= 40
        assert any(p.get("billboard",{}).get("width")==mark.width for p in fx["part"])
        if name in SIGNATURES:
            assert (number, beat) == SIGNATURES[name][:2]
            if beat == "held":
                assert statuses[skill["id"]]["visible"] and fx["life"] == SIGNATURES[name][2]
        records.append((skill, name, beat, asset, fx))
    assert {r[1] for r in records} == set(marks(role))
    assert len({s[0]["icon"] for s in records}) == len(records)
    assert len({hashlib.sha256((PACKAGE/f"fx/road/{role}/{name}.png").read_bytes()).digest()
                for _,name,*_ in records}) == len(records)
    return records


@cache
def pose(asset, clip, joint, right):
    (asset, action, frame), local = model(asset,clip,.55,max(joint,0))
    return asset, f'clip="{action}"\nframe={frame}', (TURN if right else TURN.T)@local


def scene(role, skill, beat, asset):
    body, kit, stance = ACTORS[role]
    if role == "rogue" and 5 in skill.get("weapon",[]):
        stance = "bow"
    char = f"chr/{body}/{kit}/equipped/{stance}.cschr"
    clip = ("shoot_bow" if stance=="bow" else "skill_"+stance)
    source = np.array([-4.,0.,0.])
    other = np.array([4.,0.,0.])
    joint = skill.get("release_joint",-1) if beat=="release" else -1
    char, extra, local = pose(char, clip, joint, True)
    actors = obj(char,source,math.pi/2,extra)
    point = source+local if joint>=0 else source
    victim, anim = TARGET, "idle"
    if skill["affects"] in ("friends","friends_other","party"):
        victim, anim = "chr/lunar_human_m/ropewatch/equipped/shield.cschr", "stance_idle_shield"
    joint = skill.get("target_joint",-1)
    victim, extra, local = pose(victim,anim,joint,False)
    actors += obj(victim,other,-math.pi/2,extra)
    if beat=="target":
        point = other if skill.get("target_ground") or joint<0 else other+local
        if skill["aim"]=="around_self":
            close = source + [2.2,0,.5]
            actors += obj(victim,close,-math.pi/2,extra)
            point = close if joint<0 else close+local
    return actors+obj(asset,point,math.pi/2,"trigger=0.10")


def skill_book(store, channel, role, records, dest):
    manifest = json.loads(subprocess.check_output(["cs-pack","inspect",store,"--release",channel,"--json"]))
    assets = {row["id"]:row for row in manifest}
    trees = rows("skill_trees")
    strings = {k:v for p in (PACKAGE/"strings/en").glob("*.toml") for k,v in read(p).items()}
    groups = {}
    for skill, *_ in records:
        groups.setdefault(skill["tree"], []).append(skill)
    image = Image.new("RGB",(810,318),"#1d2b31")
    pen = ImageDraw.Draw(image)
    pen.text((14,9),role.title()+" · level 50",font=font(21),fill="#ecdab4")
    for col,(tree,skills) in enumerate(sorted(groups.items())):
        x=14+col*265
        pen.text((x,51),strings[trees[tree]["label"]],font=font(17),fill="#d4c7ac")
        for line,skill in enumerate(sorted(skills,key=lambda s:s["order"])):
            y=86+line*44
            icon=packed_icon(store,assets[skill["icon"]])
            image.paste(icon,(x,y),icon)
            pen.text((x+40,y+7),strings[skill["name"]],font=font(15),fill="#eff0e4")
            if skill.get("page"):
                pen.text((x+245,y+7),str(skill["required"]),font=font(15),fill="#b1cbd0",anchor="ra")
    image.save(dest/"skill-book.png")


def render(role, store, channel, records):
    dest = Path("/tmp/cs-review")/("a7-"+role)
    dest.mkdir(parents=True,exist_ok=True)
    work = ROOT/"out/a7/captures"/role
    reports = work/"report"
    jobs = work/"jobs"
    for s,name,beat,asset,fx in records:
        job=jobs/name
        job.mkdir(parents=True,exist_ok=True)
        times=[0,.10+.17*fx["life"],.10+.43*fx["life"],.10+.69*fx["life"],.10+.84*fx["life"],fx["life"]+1.2]
        text=f'id="{name}"\nkind="sequence"\n'+CAMERA+scene(role,s,beat,asset)
        for i,t in enumerate(times):
            text+=f'[[frames]]\nfile="f{i}.png"\nt={t:.5f}\n'
            Image.new("RGB",(1,1)).save(job/f"f{i}.png")
        (job/"capture.toml").write_text(text)
        control=jobs/(name+"-actors")
        control.mkdir(parents=True,exist_ok=True)
        (control/"capture.toml").write_text(text.replace(f'id="{name}"',f'id="{name}-actors"').replace("trigger=0.10","trigger=30.0"))
        for i in range(len(times)):
            Image.new("RGB",(1,1)).save(control/f"f{i}.png")
    result=subprocess.run(["cs-viewer",store,"--unsigned","--channel",channel,"--run-captures",jobs,
                           "--report",reports],capture_output=True,text=True)
    (work/"viewer.log").write_text(result.stdout+result.stderr)
    report=read_report(reports)
    sheet=Image.new("RGB",(3*498, math.ceil(len(records)/3)*290),"#1d2b31")
    draw=ImageDraw.Draw(sheet)
    measurements=[]
    for n,(s,name,beat,asset,fx) in enumerate(records):
        frames=[Image.open(reports/f["artifacts"]/"actual.png").convert("RGB") for f in report[name]["frames"]]
        assert len(frames)==6
        controls = [Image.open(reports/f["artifacts"]/"actual.png").convert("RGB")
                    for f in report[name+"-actors"]["frames"]]
        masks=[np.abs(np.asarray(im,dtype=int)-np.asarray(ref,dtype=int)).max(axis=2)>12
               for im,ref in zip(frames,controls,strict=True)]
        changes=[int(mask.sum()) for mask in masks]
        assert max(changes[1:5])>25 and changes[-1]<=3,(name,changes)
        peak=1+int(np.argmax(changes[1:5]))
        pixels=np.array(frames[peak])[masks[peak]]
        white=int((pixels.min(axis=1)>=242).sum())
        assert white <= max(8,.05*len(pixels)), (name, white, len(pixels))
        measurements.append((s["id"],name,beat,fx["life"],*changes[1:5],changes[-1],white))
        title=name.replace("-"," ").title()+" · "+beat
        strip=Image.new("RGB",(3*498,2*282),"#1d2b31")
        pen=ImageDraw.Draw(strip)
        for i,im in enumerate(frames):
            x,y=i%3*498,i//3*282
            pen.text((x+8,y+4),title+" · "+("before" if i==0 else "expired" if i==5 else f"{(0.17,.43,.69,.84)[i-1]*fx['life']:.2f} s"),
                     font=font(15),fill="#eadbb9")
            strip.paste(im,(x,y+28))
        strip.save(dest/(name+".png"))
        x,y=n%3*498,n//3*290
        draw.text((x+9,y+8),title+(" · signature" if name in SIGNATURES else ""),
                  font=font(18),fill="#eadbb9")
        sheet.paste(frames[peak],(x,y+34))
    sheet.save(dest/"skills.png")
    skill_book(store, channel, role, records, dest)
    with (dest/"visibility.csv").open("w") as f:
        w=csv.writer(f);w.writerow(["skill","name","beat","life_s","frame_1","frame_2","frame_3","frame_4","expired","near_white_at_peak"])
        w.writerows(measurements)
    (dest/"REVIEW.md").write_text(f"# {role.title()} road skills\n\nStock viewer, channel `{channel}`. "
        "The contact sheet shows each skill’s marked beat. Six-frame strips show its onset, movement and expiry. "
        "The caster and far figure stand eight metres apart. A nearby creature demonstrates an area contact. "
        "Visibility counts compare the same actors at each time with the effect trigger delayed. Each skill has its own 128² mark and 32² journal icon.\n")


def read_report(reports):
    return {r["id"]:r for r in json.loads((reports/"report.json").read_text())["captures"]}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--store",type=Path,default=ROOT/"out")
    cli.add_argument("--channel",default="a7-road")
    cli.add_argument("--check-only",action="store_true")
    args=cli.parse_args()
    for role in ACTORS:
        records=class_records(role)
        if not args.check_only:
            render(role,args.store,args.channel,records)
        print(f"{role.title()} · {len(records)} painted skill beats",flush=True)
