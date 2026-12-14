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

def garment_level(garment,lod,budget,*,interchangeable=False):
    if lod<2:
        return resolutions(garment,lod,budget)
    # The first three patches are the full torso and sleeves, or both
    # trouser legs and the wrap. Cuffs and trim share their materials
    # but need fewer rows than the full length of a limb.
    middle=lod==2
    coat=((5,8),(4,5),(4,5)) if middle else ((3,6),(3,4),(3,4))
    trousers=((4,5),(4,5),(3,8)) if middle else ((3,4),(3,4),(2,5))
    if interchangeable and not middle:
        # Cost each slot independently so a short jacket can also be
        # worn with the fullest skirt. Keep the two main limb bends.
        coat=((3,5),(3,4),(3,4))
        trousers=((3,4),(3,4),(2,4))
    floors={}
    for slot,panels in garment.items():
        main=coat if slot=="upper" else trousers
        for patch,shape in zip(panels,main):
            floors[id(patch)]=shape
        bands=sum(getattr(p,"finish","")=="stole" and p.material=="bodice" for p in panels[3:])
        for patch in panels[3:]:
            # Match the ring count of a fitted breastplate to the chest.
            # A single flat chord through the collar cuts through the shirt.
            finish=getattr(patch,"finish","")
            if interchangeable and patch.material=="bodice" and patch.closed and finish in ("scale","cuirass"):
                floors[id(patch)]=(2,8) if middle else (2,5)
            elif interchangeable and patch.material=="bodice" and not patch.closed and finish=="lining":
                floors[id(patch)]=(1,7) if middle else (1,4)
            elif interchangeable and not middle:
                if getattr(patch,"finish","")=="stole" and patch.material=="bodice":
                    floors[id(patch)]=(3,1)
                elif patch.closed and patch.material=="bodice" and patch.width>1:
                    floors[id(patch)]=(1,4)
                elif patch.material=="skirtside" and patch.height>.35:
                    floors[id(patch)]=(1,2)
            elif interchangeable and slot=="lower" and patch.material=="skirtside" and patch.height<.44:
                floors[id(patch)]=(1,2)
            elif getattr(patch,"finish","")=="stole" and patch.material=="bodice":
                # Follow the diagonal band around the chest and over the shoulder.
                floors[id(patch)]=(6,3) if middle else (3 if bands>2 else 4,2)
            elif patch.material=="bodice" and patch.closed and getattr(patch,"finish","")=="lining" and patch.height<.36:
                # Keep the broad collar outside the underlying tunic.
                floors[id(patch)]=(2,9) if middle else (2,6)
            elif patch.closed:
                floors[id(patch)]=(2 if patch.height>.30 else 1,5) if middle else (1,4)
            elif patch.material=="skirtside":
                floors[id(patch)]=(2,3) if middle else (1,2)
    if interchangeable and not middle:
        # The little binding under each shoulder cap is almost entirely
        # covered. Spend those triangles on the chest instead.
        garment={slot:[p for p in panels if not (p.material=="sleeve" and
                  getattr(p,"finish","")=="belt")] for slot,panels in garment.items()}
    return resolutions(garment,lod,budget,patch_minimums=floors)


def fit(key,body,kit=None,cut=build_cut,painter=paint,compatible=(),slot_caps=None):
    if kit is None:
        kit=KITS[key]
    base=PACKAGE/"chr"/body.path
    descriptor=(base/"base.cschr").read_text()
    parts=tomllib.loads(descriptor)["parts"]
    garment=cut(body,kit)
    bare=[triangles(PACKAGE/path) for slot,path in parts.items() if slot not in garment]
    totals=(2992,1794,1040,534)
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
                level.update(garment_level({slot:patches},lod,round(limits[slot]*fraction),
                                           interchangeable=True))
            levels.append(level)
    else:
        # A starter jacket may be worn with the default trousers and
        # vice versa. Reserve the cost of the partner even at level zero.
        levels=[{}]
        for slot,patches in garment.items():
            cap=triangles(PACKAGE/parts[slot])[0]
            levels[0].update(resolutions({slot:patches},0,cap))
        for lod,budget in enumerate(totals[1:],start=1):
            levels.append(garment_level(garment,lod,budget-sum(p[lod] for p in bare)))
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
