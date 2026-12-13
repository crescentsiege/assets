"""Audit all travel circles against the shipped scenes, collision masks and arrival regions."""
from spawn_geometry import bounds, clearance
from functools import cache
from math import hypot
from pathlib import Path
import struct
import sys

import numpy as np

from check_sedge import reachable
from check_transitions import cell_image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src/zones"))
from waygates import P, gate_model, ground, read
sys.path.insert(0, str(ROOT/'src'))
from zones.hunting import FIELDS


@cache
def navigation(path):
    grid = (P/path).read_bytes()
    ox, oz, step, cols, rows, _ = struct.unpack_from("<3f3I",grid,40)
    assert (ox,oz,step) == (0,0,1)
    return np.frombuffer(grid,dtype=np.uint8,count=cols*rows,offset=64).reshape(rows,cols)


def check():
    zones = read(P/"tables/zones.toml")["row"]
    servers = {r["id"]: read(P/r["server"]) for r in zones}
    returns = read(P/"tables/respawn_points.toml")["row"]
    arrival_clearances = []
    count = 0
    for row in zones:
        server = servers[row["id"]]
        zone = Path(row["server"]).stem
        scene = read((P/row["zone"]).with_suffix(".zone.toml"))
        arches = [(i, obj) for i,obj in enumerate(scene["objects"]) if "/waygates/" in obj["shape"]]
        warps = server.get("warp",[])
        assert len(arches)==len(warps), zone
        if not warps:
            continue
        if zone in FIELDS:
            onward = {"reach": 2, "sedge": 5, "chalkbank": 6, "fen": 7, "copper": 8, "terrace": 2}[zone]
            end_x,end_z = FIELDS[zone]["road"][-1]
            gate, = [w for w in warps if w["to_zone"] == onward]
            gx,gz,_ = gate["trigger"]["circle"]
            assert hypot(gx-end_x,gz-end_z) <= 20, (zone, "outbound pass", gx, gz)
            landing, = [w for w in servers[onward]["warp"] if w["to_zone"] == row["id"]]
            ax,_,az = landing["to_position"]
            assert hypot(ax-gx,az-gz) <= 25, (zone, "return landing", ax, az)
        start = server["start"]["position"]
        seen = reachable(navigation(server["walk_grid"]), (int(start[0]),int(start[2])))
        terrain = read(P/f"terrain/{zone}.terrain.toml")
        cell = terrain["cell_size"]
        cells = cell_image(P/terrain["tile_image"])
        road = [3,4,5,6] if zone=="reach" else [3,4] if zone in ("sedge","spillway") else [1]
        road_centres = (np.argwhere(np.isin(cells[:,:,0],road))[:,::-1]+.5)*cell
        effects = {e["object"]: e for e in scene.get("object_effects",[])}
        for (index,arch),warp in zip(arches,warps):
            label = f"{zone} warp {warp['id']}"
            x,z,r = warp["trigger"]["circle"]
            assert arch["shape"]==f"obj/blocking/waygates/{gate_model(warp)}.glb",label
            assert arch["position"]==[x,ground(zone,x,z),z] and (P/arch["shape"]).is_file(),label
            assert effects[index]["effect"]=="fx/travel/threshold.cseffect",label
            quat = arch["rotation"]
            forward = (2*quat[1]*quat[3], 1-2*quat[1]**2)
            for offset in np.arange(0,4,.25):
                assert (int(x+offset*forward[0]),int(z+offset*forward[1])) in seen,label
            # Subtract the half diagonal for a conservative clearance to the tile edge.
            road_gap = np.hypot(road_centres[:,0]-x,road_centres[:,1]-z).min()-cell*2**-.5-r
            assert road_gap>0,(label,"through road",road_gap)
            for spawn in server.get("spawn",[]):
                assert clearance(x, z, bounds(spawn)) >= 10, label
                if "confine" in spawn:
                    assert clearance(x,z,spawn["confine"])>r,label
            for bind in [server['start'],*server.get("bind",[])]:
                p=bind['position']
                assert hypot(x-p[0],z-p[2])>r+bind.get("radius",0),label
            for respawn in returns:
                if respawn["zone"]==row["id"]:
                    assert clearance(x,z,respawn["area"])>r,label
            for source in servers.values():
                for arrival in source.get("warp",[]):
                    if arrival["to_zone"]!=row["id"]:
                        continue
                    a,_,b = arrival["to_position"]
                    spread = arrival.get("spread",0)
                    gap = clearance(x,z,(a-spread,b-spread,a+spread,b+spread))-r
                    assert gap>0,(label,arrival)
                    arrival_clearances.append(gap)
            count+=1
    print(f"{count} marked warps across {len(zones)} hosted zones. Minimum arrival-to-trigger edge clearance {min(arrival_clearances):.2f} m.")


if __name__ == "__main__":
    check()
