"""Check town and muster routes, the current fort's sightlines and staged objective bindings."""
from collections import deque
from itertools import product
from pathlib import Path
import tomllib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src/homelands"))
from check_budgets import glb, triangle_count, png_size
from check_charter import rows
from check_staged_settings import descendants
from towns import SERVICE
from land import terrain_sampler


def read(path):
    return tomllib.loads(Path(path).read_text())


def zone(town):
    return read(f"src/zones/{town}.cszsrv")


def accessible(town, points):
    image = Image.open(f"src/zones/{town}-walk.png")
    walk = np.asarray(image) > 0
    pending = {(int(x), int(z)) for x, z in points}
    start = next(iter(pending))
    frontier = deque([start])
    seen = {start}
    while frontier and pending:
        x, z = frontier.popleft()
        if not walk[z, x]:
            continue
        pending.discard((x, z))
        for nx, nz in ((x-1, z), (x+1, z), (x, z-1), (x, z+1)):
            if 0 <= nx < image.width and 0 <= nz < image.height and (nx, nz) not in seen:
                seen.add((nx, nz))
                frontier.append((nx, nz))
    assert not pending, (town, start, pending)


def xz(position):
    return position[0], position[2]


def area_corners(area):
    return product((area[0], area[2]), (area[1], area[3]))


def cover(pad, heights):
    # Bound every ray between a one-metre source square and the full arrival
    # footprint. Evaluate a point on each ray at the shoulder, using the
    # minimum of all vertices of the 2 m terrain cells its bundle can touch.
    def bounds(x,z,reducer):
        i,j=np.floor((x-1)/2).astype(int),np.floor((z-1)/2).astype(int)
        return reducer([heights[j+dz,i+dx] for dx,dz in product(range(3),repeat=2)])
    px,pz=pad
    x,z=np.meshgrid(np.arange(99,414),np.arange(78,435))
    near=np.minimum(x,512-x)
    # Includes the entire fort belt, plus the first exposed bends after muster.
    use=(near>=138)|((z>=165)&(z<=207))|((z>=305)&(z<=347))
    x,z=x[use],z[use]
    high=bounds(x,z,np.maximum.reduce)+22
    eye=bounds(px,pz,np.maximum.reduce)+2
    clearance=np.full(x.shape,-np.inf)
    for shoulder in np.arange(71,96,.5):
        f=((shoulder if px<256 else 512-shoulder)-px)/(x-px)
        terrain=bounds(px+(x-px)*f,pz+(z-pz)*f,np.minimum.reduce)
        clearance=np.maximum(clearance,terrain-(eye+f*(high-eye)))
    minimum=float(np.min(clearance))
    assert minimum>0,(pad,minimum)
    return x.size,minimum


def part_triangles(path):
    model = glb(path)
    meshes = {node["name"]: model["meshes"][node["mesh"]]
              for node in model["nodes"] if "mesh" in node}
    return [sum(triangle_count(model, p) for p in meshes[f"lod{i}"]["primitives"]) for i in range(4)]


def resident_triangles(character):
    slots = character["parts"]
    assert set(slots) == {"upper", "lower", "head", "hair", "hands", "feet"}
    counts = [part_triangles(p) for p in slots.values()]
    assert all(min(group) > 0 for group in counts)
    visible = list(map(sum, zip(*counts, strict=True)))
    assert part_triangles(character["collision"]) == visible
    return visible


def check_field_workers():
    for name in ("cut-reader", "kiln-hand", "lamp-nurse", "reedwright",
                 "ore-measurer", "pump-fitter", "wire-reader", "outlet-smith"):
        folder = "npc/" + name
        character = read("package/" + folder + "/resident.cschr")
        assert character["collision"] == folder+"/body.part.glb"
        counts = resident_triangles(character)
        assert 1100 <= counts[0] <= 1630 and all(a > b for a,b in zip(counts, counts[1:]))
        for texture in ("portrait", "work-clothes"):
            assert png_size(f"{folder}/{texture}.png") == (512,512)
        print(f"{name}, LODs {counts}, two 512² atlases")


def check_services():
    roster = read("src/homelands/people.toml")["resident"]
    templates, combat, menus = (rows(key) for key in ("npc_templates", "npc_combat", "npc_menus"))
    looks = {r["id"]: r for r in read("package/tables/looks.toml")["row"]}
    names = read("package/strings/en/npc.toml")
    labels = read("package/strings/en/service.toml") | read("package/strings/en/exit.toml")
    war = read("src/profile/m12/war.toml")
    [castle] = [c for c in war["castle"] if c["war"] == 2]
    guard = ("castle_guard", castle["id"])
    assert guard in [(c["action"], c["arg"]) for c in menus[212]["choices"]]
    actions = {"banker": [("storage", 0)], "smith": [("repair", 0)], "herald": [("board", 0), guard, ("treasury", 0)]}
    gestures = {"banker": "seal_deposit", "smith": "strike_anvil", "herald": "salute"}
    for nation, town in enumerate(("stillmere", "embercut"), 1):
        town_id = nation + 8
        info = rows("zones")[town_id]
        assert info["home_nation"] == nation and rows("hostility")[info["hostility"]]["players"] == "never"
        assert all(town_id not in w["zones"] for w in war["war"])
        server = zone(town)
        ground = terrain_sampler(town)
        staff = [r for r in roster if r["zone"] == town]
        assert sorted(r["trade"] for r in staff) == sorted(actions)
        route = [xz(server["start"]["position"])]
        for resident in staff:
            key, trade = resident["id"], resident["trade"]
            [spawn] = [s for s in server["spawn"] if s["template"] == key]
            x, y, z = spawn["position"]
            assert spawn["move"] == "stand" and spawn["count"] == 1
            assert (x,z) in SERVICE[town] and abs(y-ground(x,z)) < .015
            route.append((x,z))
            template, behaviour = templates[key], combat[key]
            assert template["nation"] == nation and not template["attackable"]
            assert behaviour["aggression"] == "peaceful" and "invulnerable" in behaviour["flags"]
            assert behaviour["talk"] == "auto"
            menu = menus[behaviour["menu"]]
            assert menu["window"] == "npc_menu" and names[menu["title"]] == names[template["name"]] == resident["name"]
            assert [(c["action"], c["arg"]) for c in menu["choices"]] == actions[trade] + ([("quests", 0)] if trade in ("smith", "herald") else [])
            assert all(c["label"] in labels for c in menu["choices"])
            folder = "npc/" + resident["slug"]
            path = looks[template["look"]]["character"]
            assert path == folder+"/resident.cschr"
            character = read("package/" + path)
            assert character["collision"] == folder+"/body.part.glb"
            assert character["skeleton"] == read("package/chr/"+resident["body"]+"/base.cschr")["skeleton"]
            role = "guard" if trade == "herald" else trade
            assert character["timeline"] == f"npc/{role}/base.timeline.glb"
            clips = {c["name"] for c in read("package/"+character["clips"])["clip"]}
            assert {"idle", "talk", "turn", "walk", "hit", "die", gestures[trade]} <= clips
            counts = resident_triangles(character)
            assert 1100 <= counts[0] <= 1750 and all(a > b for a,b in zip(counts,counts[1:]))
            assert png_size(folder+"/portrait.png") == (512,512)
            assert png_size(folder+"/livery.png") == (512,512)
            print(f"{resident['name']}: {trade}, LODs {counts}, 512²")
        accessible(town, route)
    rankings = rows("rankings")
    sections = {s["source"]:s for s in war["board"]["sections"]}
    for i,stat in [(2,"national_points"), (3,"national_points_month")]:
        rank = rankings[i]
        assert rank["score"] == "stat."+stat and rank["subject"] == "character"
        assert (rank["partition"],rank["every"],rank["size"],rank["min_score"]) == ("nation",900,32,1)
        assert rank["exclude_gm"] and sections[f"ranking:{i}"]["rows"] == 8
    registry = read("package/profile/ui/windows.toml")
    controls = {"castle_guard": {"btn_request", "btn_schedule", "btn_close", "btn_sudden"},
                "siege_applicants": {"btn_application", "btn_application_cancel", "btn_castlekeep", "text_money", "text_date"},
                "siege_defenders": {"btn_refresh", "btn_application"}, "siege_schedule": {"list_warfare","list_day","list_time"},
                "confirm_box": {"text_msg", "btn_ok", "btn_cancel"}}
    for window, required in controls.items():
        root = read("package/"+registry[window]["layout"])["root"]
        assert required | {"nation_image_1", "nation_image_2"} <= {n["id"] for n in descendants(root)}
    # The timer uses a narrow frame. It cannot share the counter window offsets.
    marked = set(controls) | {"war_timer", "vote_board", "arena_count", "arena_create", "arena_list",
        "arena_lobby", "arena_message", "arena_password", "castle_admin", "castle_collect", "castle_rate",
        "castle_rate_message", "castle_tariff", "cloak_list", "cloak_shop", "election", "election_board",
        "election_list", "election_nominate", "election_plan", "introduction", "report_check", "ruler_box",
        "ruler_choice", "tax_rate", "treasury"}
    for window in sorted(marked):
        root = read("package/"+registry[window]["layout"])["root"]
        left, top, right, bottom = root["rect"]
        children = {child["id"]: child for child in root["children"]}
        lunar, solar = (children["nation_image_"+n] for n in ("1", "2"))
        assert lunar["hidden"] and solar["hidden"] and lunar["uv"] != solar["uv"], window
        assert lunar["rect"] == solar["rect"], window
        x, y, r, b = lunar["rect"]
        assert 0 <= x < r <= right-left and 0 <= y < b <= bottom-top, window
        for name in ("str_note", "str_time") if window=="war_timer" else ("heading",):
            a, c, d, e = children[name]["rect"]
            assert r <= a or d <= x or b <= c or e <= y, (window, name)
    choices = {n["id"] for n in descendants(read("package/"+registry["npc_menu"]["layout"])["root"])}
    assert {"Text_Title","btn_close","choice_1","choice_2"} <= choices
    buttons = {n["id"]: n for n in read("package/"+registry["npc_menu"]["layout"])["root"]["children"]}
    for menu in rows("npc_menus").values():
        for choice in menu["choices"]:
            button = buttons[choice["control"]]
            caption = buttons[choice["label_control"]]
            assert button["kind"] == "button" and caption["kind"] == "text"
            assert button["hidden"] and caption["hidden"] and caption["rect"][1] == button["rect"][1]
            assert all(child["kind"] != "text" for child in button["children"])
    storage = list(descendants(read("package/"+registry["storage"]["layout"])["root"]))
    assert {"string_wareitem_name", "string_item_name", "text_weight", "btn_gold", "btn_gold_warehouse"} <= {n["id"] for n in storage}
    assert sum(n.get("area_kind") == "bag" for n in storage) == rows("inventory_areas")[1]["size"]
    schedule = read("src/server/war.example.toml")["war"]["siege"][str(castle["id"])]
    assert {"register_from", "register_until", "start"} <= schedule.keys()
    siege = read("src/profile/m12/wkc.toml")["wkc"]["siege"]
    strings = read("src/profile/m12/strings/en/weir.toml")
    assert "{fee}" in strings[siege["cancel_confirm"]] and strings[siege["dates_none"]]
    values = {}
    for key in ("from", "until"):
        endpoint = schedule["register_"+key]
        values[key+"_day"] = strings[siege["day"][str(endpoint["day"]+1)]]
        values[key+"_time"] = endpoint["time"]
    dates = strings[siege["dates"]].format(**values)
    assert all(v in dates for v in values.values()), dates


def check_lakes():
    from layout import BRIDGE
    from math import radians, sin, cos
    scene = read("package/zones/stillmere.zone.toml")
    surface = terrain_sampler("stillmere")
    ponds = read("package/terrain/stillmere.terrain.toml")["water"]
    mask = np.asarray(Image.open("src/zones/stillmere-walk.png")) != 0
    assert len(ponds) == 3
    triangles = 0
    for k,pond in enumerate(ponds):
        rows,cols = pond["rows"],pond["columns"]
        points = np.array([v["position"] for v in pond["vertices"]]).reshape(rows,cols,3)
        a,b,c,d = points[1:,:-1],points[:-1,:-1],points[:-1,1:],points[1:,1:]
        assert (np.cross(b-a,c-a)[...,1]>0).all() and (np.cross(c-a,d-a)[...,1]>0).all()
        triangles += 2*(rows-1)*(cols-1)
        _,level,_ = pond["centre"]
        assert (points[...,1]==level).all() and level<=pond["ceiling"]
        assert np.linalg.norm(points-pond["centre"],axis=-1).max()<=pond["radius"]
        for edge in (points[0],points[-1],points[:,0],points[:,-1]):
            for x,_,z in np.linspace(edge[:-1],edge[1:],11).reshape(-1,3):
                assert surface(x,z)>pond["ceiling"],("exposed water edge",k,x,z)
        l,_,t = np.min(points,axis=(0,1)).astype(int)
        r,_,b = np.max(points,axis=(0,1)).astype(int)
        deck = 0
        for j,i in zip(*np.where(mask[t:b,l:r])):
            x,z = l+i+.5,t+j+.5
            if surface(x,z)>pond["ceiling"]:
                continue
            angle = radians(BRIDGE.yaw)
            u = (x-BRIDGE.x)*cos(angle)-(z-BRIDGE.z)*sin(angle)
            v = (x-BRIDGE.x)*sin(angle)+(z-BRIDGE.z)*cos(angle)
            assert k==0 and abs(u)<=8 and abs(v)<=2.02 and BRIDGE.level>pond["ceiling"],(x,z)
            deck += 1
        assert deck==(24 if k==0 else 0)
        counts = [0,0]
        for obj in scene["objects"]:
            x,y,z = obj["position"]
            if not (l<x<r and t<z<b and y<level):
                continue
            name = obj["shape"]
            if "/shallows/" in name or ("/decor/banks/" in name and abs(surface(x,z)-y)<.0001):
                assert abs(surface(x,z)-y)<.0001 and 0<level-y<.50,(name,x,y,z)
                counts[int("/shallows/" in name)] += 1
        assert min(counts)>0
        print(f"Stillmere pond {k+1}: {counts[0]} rushes, {counts[1]} shoals and {deck} walkable cells above water.")
    print(f"Stillmere: {triangles:,} upward water triangles and three buried margins.")


def check_upper_stations():
    scene = read("package/zones/stillmere.zone.toml")
    surface = terrain_sampler("stillmere")
    shelters = []
    docks = []
    for obj in scene["objects"]:
        x, y, z = obj["position"]
        if max(x, z) < 200:
            continue
        if obj["shape"].endswith(("/awning.glb", "/supply-chest.glb")):
            # The water plane of both upper lakes is at 4.15 m.
            low = min(surface(x+dx,z+dz) for dx,dz in product((-3,3), repeat=2))
            assert min(low, y) > 4.4, (obj["shape"], x, z, low)
            shelters.append(obj)
        elif obj["shape"].endswith("/pile-landing.glb"):
            # The upper deck is a metre above the piles' origin and spans the shore.
            assert y < 4.15 < y+1 and abs(surface(x,z) - 4.15) < 1
            docks.append(obj)
    assert len(shelters) == 6 and len(docks) == 2
    print("Stillmere: all three survey shelters and stores are dry, and both pile landings meet the water.")


def check_cistern():
    scene=read("package/zones/embercut.zone.toml")
    [well]=[o for o in scene["objects"] if o["shape"]=="obj/blocking/embercut/landing.glb"]
    assert well["rotation"]==[0,0,0,1]
    [pool]=read("package/terrain/embercut.terrain.toml")["water"]
    assert pool["kind"]=="pond" and pool["texture"]=="environment/water/cistern.ktx2"
    points=np.array([v["position"] for v in pool["vertices"]]).reshape(pool["rows"],pool["columns"],3)
    a,b,c,d=points[1:,:-1],points[:-1,:-1],points[:-1,1:],points[1:,1:]
    assert (np.cross(b-a,c-a)[...,1]>0).all() and (np.cross(c-a,d-a)[...,1]>0).all()
    assert np.linalg.norm(points-pool["centre"],axis=-1).max()<=pool["radius"]
    local=(points-well["position"])/well["scale"]
    assert local[...,1].min()>1.37 and points[...,1].max()<pool["ceiling"]
    assert pool["ceiling"]<well["position"][1]+1.47*well["scale"][1]
    assert np.ptp(points[...,1])>.001
    # The pool perimeter must lie within the sandstone ring, including
    # the chords between adjacent points where the water turns sharply.
    angles=(np.arange(12)+.5)*np.pi/6
    normals=np.array([np.cos(angles),np.sin(angles)])/np.cos(np.pi/12)
    for side in (local[0],local[-1],local[:,0],local[:,-1]):
        p=side[:,[0,2]]
        assert ((p/[1.84,1.43])@normals<1).all()
        inner=(p/[1.38,1.01])@normals
        assert np.all(np.any(np.minimum(inner[:-1],inner[1:])>1,axis=1))
    walk=np.asarray(Image.open("src/zones/embercut-walk.png"))!=0
    x,z=points[...,0],points[...,2]
    assert not walk[int(z.min()):int(z.max())+1,int(x.min()):int(x.max())+1].any()
    print(f"Embercut cistern: {2*len(a)*a.shape[1]} upward triangles, edges inside coping, dry walk grid.")


def main():
    check_cistern()
    check_lakes()
    check_upper_stations()
    check_services()
    check_field_workers()
    homes = read("src/tables/nation_homes.toml")["row"]
    respawns = read("src/tables/respawn_points.toml")["row"]
    open_wars = read("src/profile/m12/war.toml")["war"]
    assert {r["id"]: r.get("arrival_protect") for r in open_wars if 3 in r["zones"]} == {1: 8, 2: 8}
    assert read("src/profile/a5/world.toml")["respawn"]["protect_time"] == 8
    heights = np.asarray(Image.open("package/terrain/data/weir/height.png"), dtype=float) * 48 / 65535
    for nation, town, pad in [
        (1, "stillmere", (64, 256)),
        (2, "embercut", (448, 256)),
    ]:
        town_id = 8 + nation
        server = zone(town)
        ground = terrain_sampler(town)
        def check_elevation(position):
            x,y,z = position
            assert abs(ground(x,z)-y) < .015, (town,position,ground(x,z))
        check_elevation(server["start"]["position"])
        for row in server["bind"] + server["object"]:
            check_elevation(row["position"])
        points = [xz(server["start"]["position"]), *SERVICE[town]]
        points.extend(xz(r["position"]) for r in server["bind"] if r["nation"] == nation)
        for rows in (homes, respawns):
            [row] = [r for r in rows if r["zone"] == town_id and r["nation"] == nation]
            points.extend(area_corners(row["area"]))
        for peer, peer_id in [("sedge", 2), ("weir", 3)]:
            [outbound] = [r for r in server["warp"] if r["to_zone"] == peer_id and r["nations"] == [nation]]
            [inbound] = [r for r in zone(peer)["warp"] if r["to_zone"] == town_id and r["nations"] == [nation]]
            check_elevation(inbound["to_position"])
            points.extend([outbound["trigger"]["circle"][:2], xz(inbound["to_position"])])
            accessible(peer, [inbound["trigger"]["circle"][:2], xz(outbound["to_position"])])
        if town == "embercut":
            levels = [ground(x,z) for x,z in ((38,51),(91,69),(96,92),(144,121))]
            assert all(b-a > 4 for a,b in zip(levels,levels[1:])), levels
        else:
            # Both approaches and the deck over the mill inlet join the quay.
            points.extend([(100,101),(104,103),(106,105),(110,107),(113,109)])
        accessible(town, points)
        [bind] = [r for r in zone("weir")["bind"] if r["nation"] == nation and xz(r["position"]) == pad]
        [respawn] = [r for r in respawns if r["zone"] == 3 and r["nation"] == nation]
        accessible("weir", [pad, *area_corners(respawn["area"])])
        assert bind["radius"] <= .45
        for origin in (town, "sedge", "spillway", "terrace"):
            [warp] = [r for r in zone(origin)["warp"] if r["to_zone"] == 3 and r["nations"] == [nation]]
            assert xz(warp["to_position"]) == pad and warp["spread"] == 0
        rays, clearance = cover(pad, heights)
        print(f"{town}: connected town and muster; {rays:,} covered source squares, minimum terrain clearance {clearance:.2f} m")
    wkc = read("src/profile/m12/wkc.toml")["wkc"]
    assert {(r["war"], r["index"], r["slot"]) for r in wkc["objective_flags"]} == {
        (1, 0, 41), (1, 5, 42), (1, 6, 43), (2, 0, 41)}
    assert wkc["siege"]["flag_slot"] == 44
    assert all([t["owner"] for t in row["textures"]] == [0, 1, 2] for row in wkc["objective_flags"])
    assert [(r["war"], r["owner"], r["sound"]) for r in wkc["objective_sound"]] == [
        (1, 1, 1301), (1, 2, 1302), (2, 1, 1303), (2, 2, 1303)]


if __name__ == "__main__":
    main()
