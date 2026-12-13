"""Gauge boards, light frames and timber spans of the Lower Spillway."""
from math import cos, sin, pi
import tomllib

import numpy as np

from kit import (BuildingSurface, PACKAGE, STONE, WOOD, ROOF, PLASTER,
                 WINDOW, CLOTH, MODULES, bridge, board, gate, gauge, export, spar)
from banks import REEDS
from weir import seasoning
from verges import FAMILIES, palette, distribute, place


def roof(m,x,y,z,w,d,rise):
    for sign in (-1,1):
        for i in range(5):
            t=(i+.5)/5
            m.box(x,y+rise*(1-t),z+sign*t*d/2,w,.17,d*.129,ROOF)
    m.box(x,y+rise+.04,z,w+.14,.16,.26,WOOD)


def light(m,x,y,z,r):
    m.box(x,y,z,2*r,2.7*r,2*r,WINDOW)
    for v in (-.11,2.7):
        m.box(x,y+v*r,z,2.34*r,.29*r,2.34*r,ROOF)
    for dx in (-r,r):
        for dz in (-r,r):
            m.box(x+dx,y,z+dz,.23*r,2.71*r,.23*r,WOOD)


def span(m,west):
    yield from bridge(m)
    for x in (-1.39,1.39):
        for z in (-3.77,3.77):
            m.box(x,-2.1,z,.32,5.61,.34,WOOD)
            m.box(x,2.84,z,.47,.21,.47,ROOF)
            spar(m,(x,1.06,z*.55),(x,2.55,z),.098,WOOD)
            if west:
                light(m,x,3.44,z,.23)
        for z in (-2.38,0,2.38):
            spar(m,(x,.02,z-1.08),(x,1.06,z+1.08),.078,WOOD)
            spar(m,(x,.02,z+1.08),(x,1.06,z-1.08),.078,WOOD)
    if west:
        for z in (-3.78,3.78):
            m.box(0,3.11,z,3.51,.32,.25,WOOD)
            m.box(0,2.89,z,1.72,.38,.33,CLOTH)
    else:
        for x in (-1.39,1.39):
            m.box(x,3.3,0,.22,.25,8.43,WOOD)
            for z in (-1.21,1.21):
                m.box(x,1.07,z,.21,2.34,.22,WOOD)
        roof(m,0,3.52,0,3.58,8.94,1.38)
    yield


def register(m):
    yield from board(m)
    roof(m,0,2.74,0,3.53,1.44,.89)
    for x in (-1.36,1.36):
        m.box(x,-.29,0,.28,2.09,.42,STONE)
        light(m,x,1.8,0,.16)
    m.box(0,.7,.32,2.57,.15,.41,WOOD)
    for x in (-.61,-.16,.42,.73):
        spar(m,(x,.8,.41),(x+.16,1.06,.24),.09,PLASTER)
    yield


def wheel(m):
    yield from gate(m)
    for x in (-2.35,2.35):
        m.box(x,3.3,0,.43,2.13,.53,WOOD)
        spar(m,(x,3.74,0),(.29*x,5.17,0),.12,WOOD)
        light(m,x,5.32,0,.29)
    m.box(0,5.16,0,5.41,.32,.45,WOOD)
    spar(m,(0,3.64,-.44),(0,3.64,.44),.21,ROOF)
    for j in range(14):
        a,b=j*pi/7,(j+1)*pi/7
        for z in (-.37,.37):
            def pt(t,r):
                return r*cos(t),3.64+r*sin(t),z
            spar(m,pt(a,1.25),pt(b,1.25),.125,WOOD,6)
            if j%2==0:
                spar(m,pt(a,.16),pt(a,1.25),.078,PLASTER,6)
    yield


def measure(m):
    yield from gauge(m)
    for side in (-1,1):
        m.box(side*.59,.35,0,.16,2.27,.39,WOOD)
        spar(m,(side*.59,2.44,0),(0,3.72,0),.083,WOOD)
    light(m,0,3.51,0,.41)
    roof(m,0,4.57,0,2.09,1.73,.79)
    yield


TRESTLES={
    "lamp-pair": ((-.34,1.38),(.34,1.38)),
    "peg-and-light": ((-.4,.57),(.31,2.24)),
    "low-triple": ((-.46,.86),(0,1.27),(.46,.86)),
    "signal-stave": ((0,2.88),),
}


def trestle(m,posts):
    m.box(0,-.39,0,1.14,.56,.61,STONE)
    for x,h in posts:
        m.box(x,0,0,.21,h,.24,WOOD)
        m.box(x,h-.24,0,.31,.15,.34,ROOF)
        light(m,x,h,0,.17)
    yield
    m.box(0,.39,0,1.21,.18,.29,WOOD)
    for x,h in posts:
        if h>1.98:
            m.box(x,h-.56,0,1.84,.11,.15,WOOD)
            for sign in (-1,1):
                m.box(x+sign*.66,h-1.27,0,.39,.72,.08,CLOTH)
    yield


def build():
    (PACKAGE/'obj/blocking/landings').mkdir(parents=True,exist_ok=True)
    seasoning.build()
    sizes={k:(w,h,d) for k,_,w,h,d in MODULES}
    for name,base,draw in [
        ("lamplight-span","catwalk",lambda m: span(m,True)),
        ("timber-hall","catwalk",lambda m: span(m,False)),
        ("register","ruler-board",register),("hoist","sluice-gate",wheel),
        ("staff-light","central-gauge",measure),
    ]:
        w,h,d=sizes[base]
        export("landings",name,draw,lambda m:m.box(0,-.12,0,w,h,d,WOOD),
               seasoning.PAINT,BuildingSurface(),always_lods=True)
    for name,profile in TRESTLES.items():
        export("landings",name,lambda m:trestle(m,profile),
               lambda m:m.box(0,0,0,1.04,.88,.42,WOOD),seasoning.PAINT,BuildingSurface(),always_lods=True)


def dress(rows,ground):
    from check_reach import collision_mesh
    families=dict(FAMILIES)
    from weir.windward import LARCHES, ALDERS
    families["obj/blocking/forest/silver-fir.glb"]=palette("blocking/windward",LARCHES)
    families["obj/blocking/forest/forked-beech.glb"]=palette("blocking/strand",[
        "pool-willow","flood-comb","punt-shade","river-braid","night-roost","storm-willow"])+palette("blocking/windward",ALDERS)
    ruin="obj/blocking/tower/fallen-ashlar.glb"
    families[ruin]=families[ruin]+palette("blocking/strand",[
        "keel","torn-fin","whaleback","cormorant","saw-ridge","flat-iron","wedges",
        "high-edge","tide-pool","twin-shoulders"])
    families.update({
        "obj/decor/spillway/river-stones.glb":palette("decor/ashbed",[
            "broken-toe","buried-fin","ferry-shingle","low-crown","slate-step",
            "split-flake","stepping-fan","twin-caps","vein-chips"]),
        "obj/decor/sedge/reed-bed.glb":palette("decor/banks",REEDS)+palette("decor/marsh",[
            "wax-rush","bog-asphodel","bog-cotton","peat-cup","fen-flag","mire-fern",
            "wick-tail","silver-bulrush"]),
        "obj/decor/meadow/oxeye-drift.glb":palette("decor/seedheads",[
            "bare-panicle","blue-spray","copper-rattle","cut-sedge","frost-grain",
            "moth-weed","salt-ears","straw-tail","switch-oats","wind-tuft"]),
    })
    replace={
        "weir/gauge-tower":("shift-clock",),
        "weir/wheelhouse":("reed-mill",),
        "weir/catwalk":("lamplight-span","timber-hall"),
        "weir/ruler-board":("register",),
        "weir/central-gauge":("staff-light",),
        "weir/sluice-gate":("hoist",),
        "sedge/mooring-bitts":tuple(TRESTLES),
    }
    fixed={f"obj/blocking/{key}.glb":iter(palette("blocking/landings",names))
           for key,names in replace.items()}
    fixed["obj/blocking/lockyard/net-shed.glb"]=iter(palette("blocking/strand",["line-house","float-loft"]))
    original=rows.copy()
    distribute(rows,families)
    checked=set()
    for i,line in enumerate(original):
        if not line.startswith("shape"):
            continue
        key=tomllib.loads(line)["shape"]
        if key in fixed:
            rows[i]=line.replace(key,next(fixed[key]))
        target=tomllib.loads(rows[i])["shape"]
        if target!=key and (key,target) not in checked:
            assert np.array_equal(collision_mesh(PACKAGE/key),collision_mesh(PACKAGE/target)),target
            checked.add((key,target))
    for name,x,z,yaw,size in [
        ("bent-tiller",31,46.6,27,1.25),("spliced-line",34.5,48,27,1.35),
        ("coiled-hawser",52.9,52.8,43,1.21),("torn-weel",55.1,53.4,56,1.4),
        ("reed-sheaves",70.2,55.4,35,1.17),("net-weights",67.7,54.8,4,1.27),
        ("float-string",86.1,53.9,121,1.29),("skid-logs",90.1,52,96,1.31),
        ("lost-pallet",31,84.7,29,1.25),("skid-logs",29.6,83.4,56,1.47),
        ("reed-sheaves",91.6,81.1,116,1.56),("spliced-line",94,80.5,70,1.18),
        ("lost-pallet",70.9,81.9,34,1.16),("float-string",72.9,80.5,74,1.31),
        ("torn-weel",25.8,62.6,57,1.28),("net-weights",30.3,64.1,143,1.2),
    ]:
        place(rows,ground,"decor/strand",name,x,z,yaw,size)
    from roadwork import BORDERS
    for name,(x,z,yaw) in zip(BORDERS,[(34,49,27),(36,50,13),(58,53,15),(72,54,18),
                              (70,84,39),(91,81,34),(32,80,62),(25,60,90)],strict=True):
        place(rows,ground,"decor/hurdles",name,x,z,yaw,1.16)


if __name__=="__main__":
    build()
