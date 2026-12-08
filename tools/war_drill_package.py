"""Materialize the T-WAR-14 standalone test package."""
import argparse
import os
import shutil
import tempfile
from pathlib import Path
import sys
import tomllib

from check_chalkbank import floor
from check_exit_scenarios import document, fixture, numbers, check_walk, PACKAGE, ROOT

sys.path.insert(0, str(ROOT / "src/profile"))
from build import props
sys.path.insert(0, str(ROOT / "src/ui"))
from layouts import serialize


def sections(doc):
    blocks = []
    for key, value in doc.items():
        if isinstance(value, list) and value and isinstance(value[0], dict):
            blocks.extend(f"[[{key}]]\n" + props(row) for row in value)
        elif isinstance(value, dict):
            blocks.append(f"[{key}]\n" + props(value))
        else:
            blocks.insert(0, props({key: value}))
    return "\n\n".join(blocks) + "\n"


def materialize(dest):
    f = fixture("T-WAR-14", 12)
    # PKG-044 allows one complete profile per release. Share unchanged inputs by inode.
    dest = dest.resolve()
    if dest.is_relative_to(PACKAGE) or dest.exists():
        raise ValueError("choose a new directory outside the production package")
    def link_or_copy(source, target):
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)
    shutil.copytree(PACKAGE, dest, copy_function=link_or_copy)

    def put(path, content):
        target = dest / path
        # Atomic replacement preserves the production inode even with hardlinked inputs.
        with tempfile.NamedTemporaryFile("w", dir=target.parent, delete=False) as stream:
            stream.write(content)
        os.replace(stream.name, target)

    descriptor = (PACKAGE / "package.toml").read_text()
    assert 'name = "crescent.base"' in descriptor
    put("package.toml", descriptor.replace('name = "crescent.base"', 'name = "crescent.war-drill"', 1))
    wid, zone = int(f["WAR"]), int(f["ZONE"])
    profile = document("profile/war.toml")
    war, = [w for w in profile["war"] if w["id"] == wid]
    war.update(cap=int(f["CAP_PER_NATION"]), victory=f["VICTORY"].split(","),
               reward_min_seconds=0, reward_online=True, close_on_victory=True)
    war["notices"].update(objective_own="weir.ours",objective_other="weir.theirs")
    put("profile/war.toml", sections(profile))
    table = document("tables/war_objectives.toml")
    west = int(f["FLAG"])
    table["row"] = [r for r in table["row"] if r["war"] != wid or r["kind"] == "monument"
                    or r["link"] in (west, int(f["GATE"]))]
    row, = [r for r in table["row"] if r["war"] == wid and r["link"] == west]
    row["kind"] = "flag"
    server = document("zones/weir.cszsrv")
    switch, = [s for s in server["switch"] if s["object"] == west]
    assert switch["gate"] == int(f["GATE"])
    switch.update(kind="flag",open=True)
    marks = numbers(f["MONUMENT_INDICES"])
    extra_x, extra_z = numbers(f["FOURTH_MARK_XZ"])
    def add_objective(index, nation, x, z, kind, template, name):
        link = 4000+index
        assert not any(r["id"] == link or (r["war"] == wid and r["index"] == index) for r in table["row"])
        check_walk(zone, f"{x},{z}")
        area = [x-8,z-8,x+8,z+8]
        table["row"].append(dict(id=link,war=wid,index=index,nation=nation,zone=zone,link=link,
                                 kind=kind,points=1,name=name,area=area,
                                 on_destroy="capture" if kind=="monument" else "count"))
        server["spawn"].append(dict(template=template,war=wid,objective=link,position=[x,floor("weir",x,z),z],
                                    move="stand",count=1,respawn=30))
    add_objective(marks[-1],0,extra_x,extra_z,"monument",int(f["MONUMENT_TEMPLATE"]),"weir.practice_mark")
    # The Crown template normally drives object 310. The fourth gauge needs its own placed copy.
    scene_path = "zones/weir.zone.toml"
    scene = document(scene_path)
    crown_template = int(f["MONUMENT_TEMPLATE"])
    templates = {r["id"]:r for r in document("tables/npc_templates.toml")["row"]}
    crown, = [o for o in scene["objects"] if o.get("event_id") == templates[crown_template]["zone_object"]]
    new_object = int(f["FOURTH_MARK_OBJECT"])
    assert not any(o.get("event_id") == new_object for o in scene["objects"])
    placed = dict(crown, event_id=new_object, position=[extra_x,floor("weir",extra_x,extra_z-4),extra_z-4])
    put(scene_path, (PACKAGE / scene_path).read_text() + "\n[[objects]]\n" + props(placed) + "\n")
    server["spawn"][-1]["zone_object"] = new_object
    for index,nation,point in zip(numbers(f["KEEPER_INDICES"]),numbers(f["KEEPER_NATIONS"]),
                                  f["KEEPER_XZ"].split(":"),strict=True):
        add_objective(index,nation,*numbers(point),"keeper",int(f["KEEPER_TEMPLATE"]),"weir.practice_keeper")
    assert sorted(r["index"] for r in table["row"] if r["war"]==wid and r["kind"]=="monument") == sorted(marks)
    put("tables/war_objectives.toml",sections(table))
    put("zones/weir.cszsrv",sections(server))
    strings = (PACKAGE/"strings/en/weir.toml").read_text()
    put("strings/en/weir.toml", strings+'"weir.practice_mark" = "Wheel-road gauge"\n'
        +'"weir.practice_keeper" = "Keeper of the crossing"\n')
    for window in ("minimap","world_map"):
        path = f"ui/layouts/{window}.cslayout"
        layout = document(path)["root"]
        def place(node):
            if node["id"] == "war_marks":
                size = node["rect"][2]-node["rect"][0]
                radius = max(1,round(8*size/512))
                x,z = round(extra_x*size/512),round(extra_z*size/512)
                node["children"].append(dict(kind="area",id=f"a{marks[-1]:02}",area_kind=0,
                                               rect=[x-radius,z-radius,x+radius,z+radius]))
                return 1
            return sum(place(c) for c in node.get("children",[]))
        assert place(layout)==1
        put(path,serialize(layout))
    put("profile/rules/war_rewards.luau",f"""
return {{
    kill_points = function(context)
        if not context.war or context.war.id ~= {wid} then return {{}} end
        return {{
            {{ player = context.killer.id, amount = {int(f["KILLER_NP"])} }},
            {{ player = context.victim.id, amount = {int(f["VICTIM_NP"])} }}
        }}
    end,
    war_reward = function(war, character, outcome, decided_by, tally)
        local money = if war.id == {wid} and outcome == "won" then {int(f["WIN_COPPER"])} else 0
        return {{ points = 0, money = money, items = {{}} }}
    end
}}
""".lstrip())
    for path in dest.rglob("*.toml"):
        with path.open("rb") as stream:
            tomllib.load(stream)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    materialize(parser.parse_args().new_directory)
