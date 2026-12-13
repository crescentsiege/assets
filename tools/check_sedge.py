"""Check final-shape M10 rows, travel geometry and party hand-ins before integration."""
from spawn_geometry import centre
from collections import deque
from math import dist, floor
from pathlib import Path
import tomllib

import numpy as np
from PIL import Image
from quest_givers import giver_templates

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def read(path):
    return tomllib.loads(path.read_text())


def rows(name):
    return read(SRC / "tables" / (name + ".toml"))["row"]


def keyed(name):
    return {r["id"]: r for r in rows(name)}


def reachable(mask, start):
    queue = deque([start])
    seen = {start}
    height, width = mask.shape
    while queue:
        x, z = queue.popleft()
        for nx, nz in ((x-1,z), (x+1,z), (x,z-1), (x,z+1)):
            if 0 <= nx < width and 0 <= nz < height and mask[nz,nx] and (nx,nz) not in seen:
                queue.append((nx,nz))
                seen.add((nx,nz))
    return seen


def horizontal(row):
    x, _, z = row
    return x, z


def check_channel():
    channel, = read(ROOT / "package/terrain/sedge.terrain.toml")["water"]
    assert channel["texture"] == "environment/water/sedge.ktx2"
    assert channel["rows"] >= 25 and channel["columns"] >= 129
    points = np.array([v["position"] for v in channel["vertices"]])
    x,y,z = points.reshape(channel["rows"],channel["columns"],3).transpose(2,0,1)
    assert np.all(np.diff(x,axis=1)>0) and np.all(np.diff(z,axis=0)<0)
    assert np.all(y==2.55) and np.all(np.linalg.norm(points-channel["centre"],axis=1)<channel["radius"])
    alpha = [v["colour"]>>24 for v in channel["vertices"]]
    assert min(alpha)<175 and max(alpha)==255
    objects = read(ROOT / "package/zones/sedge.zone.toml")["objects"]
    shoals = [o for o in objects if "/shallows/" in o["shape"]]
    assert len(shoals)>=30
    for o in shoals:
        a,b,c = o["position"]
        assert .1<2.55-b<.5 and 0<a<108
        assert b+.53*o["scale"][1]>2.65
    reeds = {"velvet-rush","fan-sedge","water-flags","sickle-reed","round-rush","ochre-panicle"}
    submerged = [o for o in objects if Path(o["shape"]).stem in reeds and 2.2<o["position"][1]<2.45]
    assert len(submerged)>=70


def check():
    check_channel()
    server = {s["id"]: read(SRC / s["server"]) for s in rows("zones")}
    zone = server[2]
    paths = [zone["start"]["position"]]
    for home, away in ((1,2), (2,1)):
        warp, = [w for w in server[home]["warp"] if w["to_zone"] == away]
        reverse, = [w for w in server[away]["warp"] if w["to_zone"] == home]
        cx,cz,r = reverse["trigger"]["circle"]
        arrival = horizontal(warp["to_position"])
        assert dist((cx,cz), arrival) > r + warp["spread"]
        if away == 2:
            paths.extend([warp["to_position"], [cx,0,cz]])
    recipe = read((SRC / zone["walk_grid"]).with_suffix(".walk.toml"))
    assert recipe["cell"] == 1 and recipe["origin"] == [0,0]
    assert read(SRC / "zones/reach.walk.toml")["cell"] == 1
    mask = np.asarray(Image.open(SRC / recipe["image"]))
    assert mask.shape == (1024,1024) and set(np.unique(mask)) == {0,255}
    start = tuple(map(floor,horizontal(paths[0])))
    assert mask[start[1],start[0]]
    seen = reachable(mask,start)
    assert (37,13) in seen, "the reed beds must be reachable over the upstream ford"
    assert not (mask[0].any() or mask[-1].any() or mask[:,0].any() or mask[:,-1].any())
    for bind in zone["bind"]:
        respawn = keyed("respawn_points")[bind["id"]]
        assert respawn["nation"] == bind["nation"] and respawn["zone"] == 2
        x0,z0,x1,z1 = respawn["area"]
        assert all((x,z) in seen for x in range(floor(x0),floor(x1)+1)
                   for z in range(floor(z0),floor(z1)+1))
        paths.append(bind["position"])
    for spawn in zone["spawn"]:
        paths.append(centre(spawn))
        if "confine" in spawn:
            x0,z0,x1,z1 = spawn["confine"]
            assert all((x,z) in seen for x in range(x0,x1+1) for z in range(z0,z1+1))
    for location in rows("quest_locations"):
        if location["show_point"] and location["zone"] == 2:
            for point in location["points"]:
                paths.append([point["x"],0,point["z"]])
    assert all(tuple(map(floor,horizontal(p))) in seen for p in paths)

    texts = read(SRC / "profile/m10/strings/en/ferry.toml")
    locations = keyed("quest_locations")
    templates, combat = keyed("npc_templates"), keyed("npc_combat")
    quests = keyed("quests")
    for quest in quests.values():
        givers = quest.get("giver", [])
        assert isinstance(givers, list) and len(givers) <= 8
        assert all(template in templates for template in giver_templates(quest))
    steps = {r["quest"]:r for r in rows("quest_steps") if r["quest"] > 1}
    drops = rows("drop_entries")
    for q in (2,3,4):
        quest,step = quests[q],steps[q]
        assert quest["requires"] == [q-1] and quest["level_min"] == 4
        assert locations[quest["location"]]["template"] in giver_templates(quest)
        assert locations[step["location"]]["template"] == step["npc"] == 207
        assert all(quest[k] in texts for k in ("title","summary","description"))
        assert all(step["text_"+state] in texts for state in ("offer","active","ready","done"))
        for need in step.get("needs",[]):
            assert need["consume"] and need["kind"] == "item"
            creature = locations[need["source"]]["template"]
            assert any(s["template"] == creature for s in zone["spawn"])
            assert any(d["table"] == combat[creature]["drop_table"] and d["value"] == need["item"]
                       and d["chance"] > 0 and d["kind"] == "item" for d in drops)
    kill, = steps[3]["kills"]
    assert kill["templates"] == [locations[kill["label"]]["template"]] == [304]
    assert sum(s["count"] for s in zone["spawn"] if s["template"] == 304) >= kill["count"] == 3
    event_set = read(SRC / zone["events"])
    events = {r["id"]: r.get("do", []) for r in event_set["event"]}
    assert event_set["format"] == 1 and len(events) == len(event_set["event"])
    greeting, = events[combat[207]["talk_arg"]]
    assert greeting["op"] == "say" and greeting["text"] in texts
    if "title" in greeting:
        assert greeting["title"] in read(ROOT / "package/strings/en/npc.toml")
    args = greeting.get("args", [])
    assert isinstance(args, list) and len(args) <= 8
    assert all(isinstance(arg, str) and len(arg.encode("utf-8")) <= 64 for arg in args)
    ending, = events[next(r["complete_event"] for r in rows("quest_scripts") if r["quest"] == 4)]
    assert ending["op"] == "story_scene" and ending.get("to", "self") == "self"
    scene = keyed("story_scenes")[ending["scene"]]
    assert all(c["text"] in texts and c["start"] < c["end"] for c in scene["captions"])
    assert scene["music"] in keyed("sound")
    assert keyed("quest_maps")[2]["zones"] == [2]
    settings = read(SRC / "profile/m10/world/quests_party.toml")
    assert settings["quests"]["kill_credit"] == "party" and settings["party"]["share_range"] == 24
    print(f"Sedge Ferry: {len(seen)} connected cells across both banks, reciprocal arrivals, two binds, "
          f"{len(zone['spawn'])} spawn records and three linked ferry hand-ins.")


if __name__ == "__main__":
    check()
