"""Paint small brass-framed cameos from the Vale's character meshes in their bind pose."""
from math import cos, radians, sin
import json
from pathlib import Path
import tomllib

import numpy as np
from PIL import Image, ImageDraw

PACKAGE = Path(__file__).resolve().parents[2] / "package"
DEST = PACKAGE / "ui/twinlight/portraits"
# Azimuth, elevation and width in world metres. Lio and Nara share the
# elven body but sit for their portraits from opposite sides.
SITTERS = {
    201: (22, 2, .57), 202: (-26, 3, .69), 203: (20, 3, .96),
    204: (-22, 2, .58), 205: (19, 0, .56), 206: (17, 3, .75),
    207: (-24, 3, .68), 217: (-38, 3, .55),
    301: (34, 16, .70), 302: (-27, 13, .97), 304: (-24, 11, 1.1),
    305: (29, 17, 1.08), 306: (-34, 8, 1.12), 307: (-10, 6, 1.75),
    308: (-4, 4, 1.02),
}
SIZE = 384


def geometry(asset):
    """Read packed local LOD0 streams in their authored bind pose."""
    data = (PACKAGE / asset).read_bytes()
    size = int.from_bytes(data[12:16], "little")
    doc = json.loads(data[20:20 + size])

    def array(index, width):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        assert view.get("byteStride", width*np.dtype(dtype).itemsize) == width*np.dtype(dtype).itemsize
        offset = 28 + size + view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(data, dtype, a["count"]*width, offset).reshape(-1, width)

    index, = [n["mesh"] for n in doc["nodes"] if n.get("name") == "lod0"]
    for part in doc["meshes"][index]["primitives"]:
        streams = part["attributes"]
        material = doc["materials"][part["material"]]["extensions"]["CS_material"]
        with Image.open((PACKAGE / material["texture"]).with_suffix(".png")) as im:
            paint = np.array(im.convert("RGB"))
        yield (array(streams["POSITION"], 3), array(streams["NORMAL"], 3),
               array(streams["TEXCOORD_0"], 2), array(part["indices"], 1).reshape(-1, 3), paint)


def draw_part(mesh, basis, focus, width, depth, canvas):
    xyz, normals, uv, triangles, paint = mesh
    screen = (xyz-focus) @ basis * (SIZE / width)
    screen[:, :2] += SIZE / 2
    normals = normals @ basis
    h, w = paint.shape[:2]
    # Project first, then skip every triangle wholly outside the bust.
    points = screen[triangles, :2]
    lo = np.maximum(np.ceil(points.min(axis=1)).astype(int), 0)
    hi = np.minimum(np.floor(points.max(axis=1)).astype(int), SIZE-1)
    for t in np.flatnonzero(np.all(lo <= hi, axis=1)):
        ids = triangles[t]
        a, b, c = points[t]
        ab, ac = b-a, c-a
        det = ab[0]*ac[1]-ac[0]*ab[1]
        if abs(det) < 1e-7:
            continue
        x0, y0 = lo[t]
        x1, y1 = hi[t]
        y, x = np.ogrid[y0:y1+1, x0:x1+1]
        u = ((x-a[0])*ac[1]-(y-a[1])*ac[0])/det
        v = ((y-a[1])*ab[0]-(x-a[0])*ab[1])/det
        iy, ix = np.nonzero((u >= 0) & (v >= 0) & (u+v <= 1))
        if not len(ix):
            continue
        weights = np.stack([1-u[iy,ix]-v[iy,ix],u[iy,ix],v[iy,ix]],axis=1)
        iy, ix = iy+y0, ix+x0
        z = weights @ screen[ids, 2]
        visible = z > depth[iy,ix]
        if not np.any(visible):
            continue
        iy, ix, weights = iy[visible], ix[visible], weights[visible]
        depth[iy,ix] = z[visible]
        texel = weights @ uv[ids]
        colour = paint[(texel[:,1]*h).astype(int)%h,(texel[:,0]*w).astype(int)%w]
        n = weights @ normals[ids]
        n /= np.maximum(1e-8, np.linalg.norm(n,axis=1,keepdims=True))
        n[n[:,2] < 0] *= -1
        key = np.maximum(0, n @ [-.48,-.52,.707])
        rim = np.maximum(0, n @ [.78,-.6,-.17])**2
        light = [.58,.61,.72] + key[:,None]*[.81,.73,.51]
        canvas[iy,ix] = colour*light + rim[:,None]*[128,164,175]


def render(actor, descriptor):
    yaw, pitch, width = SITTERS[actor]
    a, e = radians(yaw), radians(pitch)
    basis = np.array([[cos(a), sin(a)*sin(e), sin(a)*cos(e)],
                      [0, -cos(e), sin(e)],
                      [-sin(a), cos(a)*sin(e), cos(a)*cos(e)]])
    parts = tomllib.loads((PACKAGE/descriptor).read_text())["parts"]
    meshes = {k:list(geometry(path)) for k,path in parts.items() if actor >= 300 or k in ("head","hair","upper")}
    head = np.concatenate([m[0] for m in meshes["head"]])
    focus = (head.min(axis=0)+head.max(axis=0))*.5
    focus[1] -= width*{202: -.01, 203: .14, 205: .064, 206: .12, 207: .016, 304: .04, 307: .09}.get(actor, .076 if actor<300 else .025)
    y,x = np.mgrid[:SIZE,:SIZE]/(SIZE/2)-1
    radius = np.hypot(x,y)
    glow = np.maximum(0,1-np.hypot(x-.1,y+.18))
    tint = [50,110,115] if actor < 300 else [133,85,53]
    canvas = np.array([11,28,46]) + glow[...,None]*tint
    depth = np.full((SIZE,SIZE),-np.inf)
    for parts in meshes.values():
        for mesh in parts:
            draw_part(mesh,basis,focus,width,depth,canvas)
    canvas *= np.clip(1.16-.42*radius**2,.45,1)[...,None]
    # Gilded edge, dark inner keyline and a small jewel at the foot.
    for r, colour in [(1,[12,21,35]),(.979,[229,158,64]),(.959,[66,40,24]),
                      (.933,[245,202,114]),(.918,[27,20,17])]:
        edge = (radius <= r) & (radius >= .89)
        canvas[edge] = np.asarray(colour)*(1-.32*y[edge,None])
    im = Image.fromarray(np.uint8(np.clip(canvas,0,255)))
    im.putalpha(Image.fromarray(np.uint8(radius<=1)*255))
    d = ImageDraw.Draw(im)
    for r, colour in ((16,'#241a1c'),(13,'#f7c774'),(8,'#2bbcb9')):
        d.polygon([(192,366-r),(192+r,366),(192,366+r),(192-r,366)],colour)
    return im.resize((128,128),Image.Resampling.LANCZOS)


def build():
    def rows(name):
        table = tomllib.loads((PACKAGE/"tables"/(name+".toml")).read_text())
        return {r["id"]:r for r in table["row"]}

    looks, actors = rows("looks"), rows("npc_templates")
    DEST.mkdir(parents=True,exist_ok=True)
    for actor in SITTERS:
        asset = looks[actors[actor]["look"]]["character"]
        image = render(actor,asset)
        image.save(DEST/f"{actor}.png")
        if actor in (301,302,304,305,306,307):
            icons = DEST.parent/'targets'
            icons.mkdir(exist_ok=True)
            image.resize((32,32), Image.Resampling.LANCZOS).save(icons/f'{actor}.png')


if __name__ == "__main__":
    build()
