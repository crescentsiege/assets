"""Woven baskets, hauled timber and broken fieldstone on the two towpaths."""
import tomllib

import numpy as np
from kit import ROOT
from copse import STORES, BRAMBLES, LOGS, ROCKS
from woodlot import FIR, BEECH
from roadwork import LOADS
from canopy import SNAGS
from banks import STONES, MEADOW
from verges import place
from zones.groves import reserve


def dress(rows,walk,ground,road,course):
    from check_sedge import reachable
    z,x=np.mgrid[.5:128,.5:128]
    blocked=(~walk)|(road(x,z,True)<2.45)|(abs(z-course(x,True))<5.65)
    for row in tomllib.loads((ROOT/"src/tables/war_waves.toml").read_text())["row"]:
        if row["zone"]==4:
            blocked |= (abs(x-row["x"])<4.6)&(abs(z-row["z"])<4.6)
    for u,v in [(24,44),(26,43),(16,50),(36,56),(14,40)]:
        blocked |= (x-u)**2+(z-v)**2<3**2
    groups={
        "blocking/roadwork":LOADS,
        "blocking/copse":(*STORES,*LOGS,*ROCKS),
        "blocking/woodlot":(*BEECH,*FIR,*SNAGS),
        "decor/thickets":BRAMBLES,
        "decor/ashbed":STONES,
        "decor/banks":MEADOW,
    }

    def add(name,u,v,yaw,scale):
        group=next(group for group,assets in groups.items() if name in assets)
        if ground(u,v)<3.87 or max(abs(ground(u+a,v+b)-ground(u,v))
                                   for a,b in [(1,0),(-1,0),(0,1),(0,-1)])>.39:
            return
        if group.startswith("blocking"):
            if not reserve(walk,blocked,f"obj/{group}/{name}.glb",u,v,yaw,scale):
                return
        place(rows,ground,group,name,u,v,yaw,scale)

    for props in [
        ("market-load",32.8,50.7,16,1.09),("twine-tubs",34.8,51.2,8,1.1),
        ("provision-stack",30,40,123,1.14),("linen-bales",35,41,170,1.26),
        ("fuel-stack",24,55,93,1.29),("stake-bundle",23.4,58.4,71,1.2),
        ("dyers-stack",32.1,59.2,76,1.22),("twine-tubs",33.7,59.2,37,1.31),
        ("market-load",51.2,51.6,167,1.14),("fuel-stack",57.5,52.4,-12,1.32),
        ("provision-stack",76,52.4,0,1.21),("stake-bundle",78,51.9,28,1.11),
        ("dyers-stack",82,43,21,1.4),("lamp-crate",81,44,92,1.17),
        ("forkfall",72,43,151,1.2),("granite-knee",75,42.1,69,1.48),
        ("provision-stack",100.7,52.2,14,1.34),("gorge-fir",102,49,36,1.24),
        ("lichen-table",92,68,77,1.23),("forkfall",101,66,89,1.04),
        ("fuel-stack",90,81,41,1.27),("lamp-crate",91,82.4,52,1.25),
        ("windthrow",103,75,19,1.15),("split-brow",102.8,78.3,5,1.34),
        ("market-load",71.4,84,19,1.12),("provision-stack",78.4,79.5,7,1.21),
        ("tile-hod",80.6,79.3,127,1.44),("granite-knee",74,74.4,130,1.25),
        ("provision-stack",31.6,85.8,26,1.24),("twine-tubs",30.1,84.1,16,1.3),
        ("fuel-stack",24,82,36,1.23),("slatted-case",24.2,80.4,130,1.09),
        ("split-brow",33.2,75,43,1.41),("storm-bole",40,76.3,23,1.04),
    ]:
        add(*props)

    # Outcrops in the hollows above the paths, leaving alternating breaks
    # in the screening foliage where players can see across the channel.
    rng=np.random.default_rng(5034)
    for u,v in [(18,21),(31,18),(47,18),(64,21),(84,18),(101,20),(110,36),
                (18,107),(34,110),(54,110),(73,104),(91,107),(111,106),
                (43,38),(61,39),(80,41),(107,50),(47,73),(62,87),(87,73),(109,85)]:
        for j,family in enumerate((ROCKS,LOGS,SNAGS,BRAMBLES,STONES,BRAMBLES,MEADOW)):
            a,b=rng.normal((u,v),(3.27,2.12))
            if min(a,b,128-a,128-b)<=12:
                continue
            add(str(rng.choice(tuple(family))),round(float(a),2),round(float(b),2),
                int(rng.integers(360)),round(float(rng.uniform(.91,1.46)),3))
    for u,v in [(32,50),(25,56),(32,60),(52,52),(58,52),(76,53),(82,44),
                (91,53),(100,51),(89,78),(92,81),(77,79),(72,84),(31,85),(24,82)]:
        for j in range(6):
            a,b=rng.uniform(-2,2,2)
            family=(STONES,BRAMBLES,MEADOW)[j%3]
            add(str(rng.choice(tuple(family))),round(u+float(a),2),round(v+float(b),2),j*57,1.16)

    # Single cells isolated between the trunks or the rubble and the bank
    # cannot be entered from any of the marked arrivals.
    seen=reachable(walk,(24,44))
    for v,u in zip(*np.where(walk)):
        if (u,v) not in seen:
            walk[v,u]=False
