#!/usr/bin/env python3
"""Audit the exported starter charts, including their physical stretch at full detail."""
import json
from pathlib import Path
import struct
import sys
import tomllib

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT/"src/chr/starter"))
from proportions import BODIES


def mesh_arrays(path):
    buf=path.read_bytes()
    size,=struct.unpack_from("<I",buf,12)
    doc=json.loads(buf[20:20+size])
    def array(index):
        a=doc["accessors"][index]
        view=doc["bufferViews"][a["bufferView"]]
        kind={5126:"<f4",5123:"<u2",5121:"u1"}[a["componentType"]]
        width={"VEC2":2,"VEC3":3,"VEC4":4,"SCALAR":1}[a["type"]]
        return np.frombuffer(buf,dtype=kind,count=a["count"]*width,offset=28+size+view["byteOffset"]).reshape(-1,width)
    for mesh in doc["meshes"]:
        pr,=mesh["primitives"]
        pos=array(pr["attributes"]["POSITION"]).astype(float)
        weights=array(pr["attributes"]["WEIGHTS_0"])
        joints=array(pr["attributes"]["JOINTS_0"])
        skin=doc["skins"][0]
        names=[doc["nodes"][node]["name"] for node in skin["joints"]]
        # Centreline skirt and sash vertices may follow either thigh.
        for suffix,opposite in (("_l",pos[:,0]<-.06),("_r",pos[:,0]>.06)):
            indices=[i for i,name in enumerate(names) if name.endswith(suffix)]
            if np.any(opposite[:,None] & np.isin(joints,indices) & (weights>.001)):
                raise ValueError(f"{path}: limb weighted to the opposite side ({suffix})")
        uv=array(pr["attributes"]["TEXCOORD_0"]).astype(float)
        tri=array(pr["indices"]).reshape(-1,3)
        yield pos,array(pr["attributes"]["NORMAL"]).astype(float),uv,tri


def metrics(path):
    all_lods=[]
    for pos,_,uv,tri in mesh_arrays(path):
        if not np.isfinite(uv).all() or np.min(uv)<0 or np.max(uv)>1:
            raise ValueError(f"{path}: atlas bounds")
        edges=pos[tri[:,1:]]-pos[tri[:,:1]]
        tex=uv[tri[:,1:]]-uv[tri[:,:1]]
        area=np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1)
        det=np.linalg.det(tex)
        if np.any((area>1.e-9)&(abs(det)<1.e-12)):
            raise ValueError(f"{path}: zero-area UV triangles")
        use=(area>1.e-9)&(abs(det)>1.e-12)
        deriv=np.linalg.solve(tex[use],edges[use])
        sv=np.linalg.svd(deriv,compute_uv=False)
        ratio=sv[:,0]/sv[:,1]
        order=np.argsort(ratio)
        weights=np.cumsum(area[use][order])
        all_lods.append((len(tri),np.interp(.95*weights[-1],weights,ratio[order])))
    return all_lods


def check():
    for b in BODIES.values():
        path=ROOT/"package/chr"/b.path/"base.cschr"
        record=tomllib.loads((path.parent/"provenance.toml").read_text())
        if not any(e.get("script")=="src/chr/starter/tailor.py" for e in record["file"]):
            continue
        desc=tomllib.loads(path.read_text())
        results={slot:metrics(ROOT/"package"/asset) for slot,asset in desc["parts"].items()}
        print(b.key, "triangles", *(sum(v[lod][0] for v in results.values()) for lod in range(4)),
              "LOD0 area-weighted 95th percentile UV aspect",
              " ".join(f"{k}={v[0][1]:.2f}" for k,v in results.items()))
        for outfit in sorted(path.parent.glob("*/worn.cschr")):
            worn=tomllib.loads(outfit.read_text())
            for field in ("skeleton","clips","timeline","layers"):
                if worn[field]!=desc[field]:
                    raise ValueError(f"{outfit}: equipped {field} differs from the body")
            for slot,asset in worn["parts"].items():
                if asset!=desc["parts"][slot]:
                    metrics(ROOT/"package"/asset)


if __name__=="__main__":
    check()
