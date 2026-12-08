"""View the exported starter meshes with diagnostic UV and clay materials."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import struct
import tomllib

import numpy as np
from PIL import Image, ImageFilter
import review_a1 as viewer
from check_starter_uv import BODIES, mesh_arrays


def change_texture(source,dest,texture):
    data=source.read_bytes()
    size,=struct.unpack_from("<I",data,12)
    doc=json.loads(data[20:20+size])
    for material in doc["materials"]:
        material["extensions"]["CS_material"]["texture"]=texture
    meta=json.dumps(doc,separators=(",",":")).encode()
    meta+=b" "*(-len(meta)%4)
    chunks=struct.pack("<I4s",len(meta),b"JSON")+meta+data[20+size:]
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(struct.pack("<4sII",b"glTF",2,len(chunks)+12)+chunks)


def clay_map(source,dest):
    # Paint-free studio light from exported normals. Bake only for the viewer's
    # texture-only pass; the diagnostic package never ships.
    _,norm,uv,tri=next(mesh_arrays(source))
    size=256
    canvas=np.zeros((size,size),dtype=np.uint8)
    light=np.array((.40,.58,.71))
    for ids in tri:
        q=uv[ids]*size-.5
        left,top=np.maximum(0,np.floor(q.min(0))).astype(int)
        right,bottom=np.minimum(size-1,np.ceil(q.max(0))).astype(int)
        yy,xx=np.mgrid[top:bottom+1,left:right+1]
        e,f=q[1]-q[0],q[2]-q[0]
        det=e[0]*f[1]-e[1]*f[0]
        if abs(det)<1.e-9: continue
        u=((xx-q[0,0])*f[1]-(yy-q[0,1])*f[0])/det
        v=(e[0]*(yy-q[0,1])-e[1]*(xx-q[0,0]))/det
        inside=(u>=-.0001)&(v>=-.0001)&(u+v<=1.0001)
        n=norm[ids[0]]+u[...,None]*(norm[ids[1]]-norm[ids[0]])+v[...,None]*(norm[ids[2]]-norm[ids[0]])
        lit=(n@light)/np.maximum(1.e-9,np.linalg.norm(n,axis=-1))
        pixels=canvas[top:bottom+1,left:right+1]
        pixels[inside]=np.clip(112+105*lit[inside],40,221)
    for _ in range(3):
        padding=np.asarray(Image.fromarray(canvas).filter(ImageFilter.MaxFilter(3)))
        canvas=np.where(canvas>0,canvas,padding)
    Image.fromarray(np.where(canvas>0,canvas,126).astype(np.uint8)).convert("RGB").save(dest)


def review(destination):
    channel=viewer.CHANNEL
    os.environ.setdefault("RAYON_NUM_THREADS","1")
    with TemporaryDirectory(prefix="fitting-",dir=viewer.STORE) as temp:
        work=Path(temp)
        package=work/"package"
        fit=package/"fitting"
        fit.mkdir(parents=True)
        (package/"package.toml").write_text('name = "crescent.fitting"\nversion = "0.1.0"\n[depends]\n"crescent.base" = "=0.1.0"\n')
        y,x=np.mgrid[:512,:512]
        grid=((x//12+y//12)%2)*80+95
        grid[(x%48==0)|(y%48==0)]=45
        Image.fromarray(grid.astype(np.uint8)).convert("RGB").save(fit/"grid.png")
        Image.new("RGB",(32,32),(130,130,130)).save(fit/"matte.png")
        jobs=[]
        checked=[]
        profiles=[]
        for key,b in BODIES.items():
            asset=viewer.PACKAGE/"chr"/b.path/"base.cschr"
            data=tomllib.loads(asset.read_text())
            for mode in ("uv","clay"):
                desc=asset.read_text()
                for slot,part in data["parts"].items():
                    alias=f"fitting/{key}/{mode}/{slot}.part.glb"
                    texture="fitting/grid.ktx2" if mode=="uv" else "fitting/matte.ktx2"
                    if mode=="clay" and slot in {"head","hair","upper"}:
                        texture=f"fitting/{key}/{slot}.ktx2"
                        dest=(package/texture).with_suffix(".png")
                        dest.parent.mkdir(exist_ok=True,parents=True)
                        clay_map(viewer.PACKAGE/part,dest)
                    change_texture(viewer.PACKAGE/part,package/alias,texture)
                    desc=desc.replace(part,alias)
                descriptor=f"fitting/{key}/{mode}.cschr"
                (package/descriptor).write_text(desc)
                folder=work/key
                label=b.title.replace(" Accord","").replace(" Dominion","")
                if mode=="uv":
                    jobs.append((mode,folder,descriptor,"idle",0,32,(0.,1.,.02),4.60,2,(400,560)))
                    checked.append((label,folder/(mode+".png")))
                else:
                    height=1.81 if b.beast else 1.75 if b.elf else 1.61
                    jobs.append((mode,folder,descriptor,"idle",0,78,(0.,height,.14 if b.beast else .015),
                                 1.41 if b.beast else 1.04,2,(360,390)))
                    profiles.append((label,folder/(mode+".png")))
        viewer.command("cs-pack","build",package,"--out",viewer.STORE)
        now=datetime.now(timezone.utc)
        try:
            viewer.CHANNEL="review-a3-fitting"
            viewer.command("cs-pack","release","--out",viewer.STORE,"--realm","crescent-dev","--channel",viewer.CHANNEL,
                           "--number",str(int(now.timestamp())),"--created",now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                           "--package","crescent.base@0.1.0","--package","crescent.fitting@0.1.0")
            for job in jobs: viewer.capture(job)
        finally:
            viewer.CHANNEL=channel
        viewer.sheet(destination/"uv-check.png","Crescent · UV checker on all six parts",checked,4,(266,365))
        viewer.sheet(destination/"clay.png","Crescent · sculpted heads in neutral light",profiles,4,(278,300))


if __name__=="__main__":
    review(Path("/tmp/cs-review/a3/bodies"))
