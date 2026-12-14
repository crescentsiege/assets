"""Build a starter armour set on the four skeletons and bodies of its nation."""
from functools import partial
from pathlib import Path
import json
import struct
import sys
import tomllib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"starter"))
from tailor import BODIES, PACKAGE, RIG, assemble, bake, layout, resolutions, write_part
from cuts import build_cut
from finish import paint
from kits import KITS

def triangles(path):
    raw=path.read_bytes()
    size,=struct.unpack_from("<I",raw,12)
    glb=json.loads(raw[20:20+size])
    return [sum(glb["accessors"][p["indices"]]["count"]//3 for p in mesh["primitives"])
            for mesh in glb["meshes"]]

def fit(key,body,kit=None,cut=build_cut,painter=paint,compatible=(),slot_caps=None):
    if kit is None:
        kit=KITS[key]
    base=PACKAGE/"chr"/body.path
    descriptor=(base/"base.cschr").read_text()
    parts=tomllib.loads(descriptor)["parts"]
    garment=cut(body,kit)
    bare=[triangles(PACKAGE/path) for slot,path in parts.items() if slot not in garment]
    totals=(2992,1794,900,385)
    if compatible:
        # A ferry piece can occupy either slot while the other slot retains any
        # eligible starter garment. Reserve that partner's full-detail cost.
        presets=[parts, *(tomllib.loads((base/name/"worn.cschr").read_text())["parts"]
                          for name in compatible)]
        fixed=sum(counts[0] for counts in bare)
        limits={slot:totals[0]-fixed-max(triangles(PACKAGE/preset[opposite])[0] for preset in presets)
                for slot,opposite in (("upper","lower"),("lower","upper"))}
        if slot_caps:
            for slot, cap in slot_caps.items():
                limits[slot] = min(limits[slot], cap)
            spare = totals[0] - fixed
            if sum(limits.values()) > spare:
                limits["lower"] = min(limits["lower"], max(280, round(spare * .38)))
                limits["upper"] = min(limits["upper"], spare-limits["lower"])
        levels=[]
        for lod,fraction in enumerate((1.,.60,.30,.12)):
            level={}
            for slot,patches in garment.items():
                level.update(resolutions({slot:patches},lod,round(limits[slot]*fraction)))
            levels.append(level)
    else:
        levels=[resolutions(garment,lod,budget-sum(p[lod] for p in bare)) for lod,budget in enumerate(totals)]
    rig=tuple((name,parent,tuple(body.bind(position,arm=i>=12))) for i,(name,parent,position) in enumerate(RIG))
    dest=base/key
    dest.mkdir(parents=True,exist_ok=True)
    for slot,patches in garment.items():
        prefix=(dest/slot).relative_to(PACKAGE).as_posix()
        rects=layout(patches)
        # Lifting an arm or stepping past a long hem exposes the reverse
        # of the single-layer cuffs, plates and skirt panels on fitted gear.
        write_part(dest/(slot+".part.glb"),prefix+".ktx2",rig,
                   lambda lod:assemble(patches,rects,levels[lod]),two_sided=True)
        bake(dest/(slot+".png"),body,patches,rects,painter=partial(painter,kit))
        descriptor=descriptor.replace(parts[slot],prefix+".part.glb")
    (dest/"worn.cschr").write_text(descriptor)

def build(key):
    for body in BODIES.values():
        if (body.cloth>=2)==KITS[key].solar:
            fit(key,body)

if __name__=="__main__":
    build(sys.argv[1])
