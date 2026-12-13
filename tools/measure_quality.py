#!/usr/bin/env python3
"""Read a PKG-080 folder. Write quality.json and quality.md in the working directory.

Python 3.11+, standard library. No build, generators, editor data or network access.
"""
import argparse
from collections import Counter, defaultdict
import csv
from functools import cache
import json
import math
from pathlib import Path
import re
from statistics import median
import struct
import tomllib
import zlib


def na(reason):
    return "n/a — " + reason


def stats(values):
    """Linearly interpolate between adjacent ranks, including both endpoints."""
    values = list(values)
    data = sorted(x for x in values if type(x) in (int, float))
    if not data:
        return na(next((x[6:] for x in values if str(x).startswith("n/a — ")), "no observations"))

    def quantile(q):
        pos = (len(data) - 1) * q
        i = int(pos)
        return round(data[i] + (data[math.ceil(pos)] - data[i]) * (pos - i), 6)

    return dict(n=len(data), unavailable=len(values)-len(data), total=round(sum(data), 6),
                p10=quantile(.1), p50=quantile(.5), p90=quantile(.9))


def grouped(rows, keys):
    return {k: stats(r[k] for r in rows) for k in keys.split()}


def csv_value(value):
    if re.fullmatch(r"-?[0-9]+", value):
        return int(value)
    if re.fullmatch(r"-?[0-9]+[.][0-9]+", value):
        return float(value)
    return value


class Package:
    def __init__(self, path):
        self.root = path.resolve()
        self.files = {f.relative_to(self.root).as_posix(): f for f in sorted(self.root.rglob("*"))
                      if f.is_file() and f.resolve().is_relative_to(self.root)}
        if "package.toml" not in self.files:
            raise ValueError("Expected a folder containing package.toml")
        self.manifest = self.read("package.toml")
        self.missing = set()
        self.tables = defaultdict(list)
        for asset in self.files:
            if (asset.startswith("tables/") and asset.endswith((".csv", ".toml", ".cstbl"))
                    and not asset.endswith(("/provenance.toml", ".schema.toml"))):
                self.tables[Path(asset).stem].append(asset)

    @cache
    def read(self, asset):
        if asset in self.files:
            with self.files[asset].open("rb") as stream:
                return tomllib.load(stream)
        return {}

    @cache
    def table(self, name):
        rows = []
        for path in self.tables.get(name, []):
            try:
                if path.endswith(".cstbl"):
                    rows.extend(compiled_table(self.files[path], COLUMNS.get(name, "icon").split()))
                elif path.endswith(".csv"):
                    with self.files[path].open(newline="", encoding="utf8") as stream:
                        for row in csv.DictReader(stream):
                            rows.append({k: [csv_value(x) for x in v.split(";")]
                                         if k in ("slots", "music_battle", "classes", "area")
                                         else csv_value(v) for k, v in row.items() if v})
                else:
                    rows.extend(self.read(path).get("row", []))
            except READ_ERRORS as error:
                self.missing.add(f"{path}: {error}")
        return rows

    @cache
    def landscape(self, ref, suffix):
        if not ref:
            return {}
        if ref not in self.files:
            return self.read(ref.removesuffix(".cs"+suffix)+"."+suffix+".toml")
        try:
            return (binary_zone if suffix == "zone" else binary_terrain)(self.files[ref])
        except READ_ERRORS as error:
            self.missing.add(f"{ref}: {error}")
            return {}

    @cache
    def size(self, ref):
        stem = ref.removesuffix(".ktx2")
        for key in (ref, stem + ".png", stem + ".tga"):
            if key not in self.files:
                continue
            if key.endswith(".cstexseq"):
                frames = self.read(key).get("frames", [])
                if frames and frames[0].endswith(".ktx2"):
                    return self.size(frames[0])
                break
            with self.files[key].open("rb") as f:
                head = f.read(32)
            if head.startswith(b"\x89PNG\r\n\x1a\n"):
                return struct.unpack_from(">II", head, 16)
            if head.startswith(b"\xabKTX 20\xbb\r\n\x1a\n"):
                return struct.unpack_from("<II", head, 20)
            if key.endswith(".tga"):
                return struct.unpack_from("<HH", head, 12)
        self.missing.add(ref)
        return na("texture header unavailable in this package")

    def textures(self, refs):
        return {ref: self.size(ref) for ref in sorted(set(refs)) if ref}


# EXT_meshopt_compression, Appendix A of the glTF extension. Streams in this
# extension use attribute version 0 and triangle / index sequence version 1.
def unzigzag(n):
    return (n >> 1) ^ -(n & 1)


DELTAS = tuple(map(unzigzag, range(256)))
PACKED = {bits: [tuple((n >> shift) & ((1 << bits) - 1) for shift in range(8-bits, -1, -bits))
                 for n in range(256)] for bits in (2, 4)}


def meshopt_attributes(data, count, stride):
    if not 4 <= stride <= 256 or stride % 4 or data[0] != 0xa0:
        raise ValueError("invalid ATTRIBUTES stride or header")
    block = min(256, 8192 // stride & ~15)
    end = len(data) - max(32, stride)
    if end < 1 + stride * ((count + 63) // 64):
        raise ValueError("truncated ATTRIBUTES stream")
    # Each column predicts from the last byte at that offset in the previous
    # record. The seed is the final stride bytes, after any tail padding.
    seed = data[-stride:]
    out = bytearray()
    cursor = 1
    for start in range(0, count, block):
        n = min(block, count - start)
        groups = (n + 15) // 16
        records = bytearray(n * stride)
        for col in range(stride):
            headers = cursor
            cursor += (groups + 3) // 4
            prev = seed[col]
            for group in range(groups):
                code = data[headers + group // 4] >> (2 * (group % 4)) & 3
                offset = group * 16
                length = min(n - offset, 16)
                if not code:
                    records[col+offset*stride:col+(offset+length)*stride:stride] = bytes([prev]) * length
                    continue
                if code == 3:
                    values = data[cursor:cursor+16]
                    cursor += 16
                else:
                    bits = code * 2
                    table = PACKED[bits]
                    escape = (1 << bits) - 1
                    packed = data[cursor:cursor+2*bits]
                    cursor += 2*bits
                    values = []
                    for byte in packed:
                        for value in table[byte]:
                            if value == escape:
                                value = data[cursor]
                                cursor += 1
                            values.append(value)
                for i in range(length):
                    prev = (prev + DELTAS[values[i]]) & 255
                    records[(offset+i)*stride + col] = prev
        out.extend(records)
        seed = records[-stride:]
    if cursor != end:
        raise ValueError("ATTRIBUTES stream length mismatch")
    return out


def meshopt_indices(data, count, stride, mode):
    triangles = mode == "TRIANGLES"
    if stride not in (2, 4) or data[0] != (0xe1 if triangles else 0xd1):
        raise ValueError(f"invalid {mode} stride or header")
    cursor = 1 + (count // 3 if triangles else 0)
    end = len(data) - (16 if triangles else 4)
    if (triangles and count % 3) or cursor + (0 if triangles else count) > end:
        raise ValueError(f"invalid {mode} count or truncated stream")

    def varint():
        nonlocal cursor
        value = 0
        for shift in range(0, 35, 7):
            if cursor >= end:
                raise ValueError("truncated index delta")
            byte = data[cursor]
            cursor += 1
            value |= (byte & 127) << shift
            if byte < 128 and value <= 0xffffffff:
                return value
        raise ValueError("invalid index delta")

    out = bytearray()
    pack = struct.Struct("<H" if stride == 2 else "<I").pack
    if not triangles:
        # Index sequences have two independent delta predictors.
        bases = [0, 0]
        for _ in range(count):
            token = varint()
            lane = token & 1
            bases[lane] = (bases[lane] + unzigzag(token >> 1)) & 0xffffffff
            out.extend(pack(bases[lane]))
    else:
        # Both histories store the most recent entry last. Decode all three
        # references against the old history before inserting any new ones.
        edges, vertices = [], []
        fresh = last = 0
        for code in data[1:cursor]:
            if code < 0xf0:
                a, b = edges[-1-(code >> 4)]
                ref = code & 15
                if ref == 0:
                    c = fresh
                    fresh += 1
                    vertices.append(c)
                elif ref < 13:
                    c = vertices[-1-ref]
                else:
                    delta = unzigzag(varint()) if ref == 15 else (-1 if ref == 13 else 1)
                    c = last = (last + delta) & 0xffffffff
                    vertices.append(c)
            else:
                if code < 0xfe:
                    aux = data[end + (code & 15)]
                else:
                    aux = data[cursor]
                    cursor += 1
                    if aux == 0:
                        fresh = 0
                triangle, insert = [], []
                for ref in (15 if code == 0xff else 0, aux >> 4, aux & 15):
                    if ref == 0:
                        value = fresh
                        fresh += 1
                    elif ref == 15:
                        value = last = (last + unzigzag(varint())) & 0xffffffff
                    else:
                        value = vertices[-ref]
                    triangle.append(value)
                    if ref in (0, 15):
                        insert.append(value)
                a, b, c = triangle
                vertices.extend(insert)
                edges.append((b, a))
            edges.extend(((c, b), (a, c)))
            del edges[:-16], vertices[:-16]
            out.extend(pack(a) + pack(b) + pack(c))
    if cursor != end:
        raise ValueError(f"{mode} stream length mismatch")
    return out


FLOAT = struct.Struct("<f")


def f32(x):
    return FLOAT.unpack(FLOAT.pack(x))[0]


def meshopt_filter(out, stride, method):
    if method == "NONE":
        return
    if method == "EXPONENTIAL":
        for i, (word,) in enumerate(struct.iter_unpack("<i", out)):
            mantissa = ((word & 0xffffff) ^ 0x800000) - 0x800000
            FLOAT.pack_into(out, 4*i, math.ldexp(mantissa, word >> 24))
        return
    if not ((method == "OCTAHEDRAL" and stride in (4, 8)) or (method == "QUATERNION" and stride == 8)):
        raise ValueError(f"unsupported attribute filter {method} with stride {stride}")

    # Match single-precision normalization and rounding away from zero.
    def quantize(value, scale):
        return int(f32(f32(value * scale) + math.copysign(.5, value)))

    record = struct.Struct("<4b" if stride == 4 else "<4h")
    limit = 127 if stride == 4 else 32767
    for offset in range(0, len(out), stride):
        x, y, z, w = record.unpack_from(out, offset)
        if method == "OCTAHEDRAL":
            z -= abs(x) + abs(y)
            if z < 0:
                x += z if x >= 0 else -z
                y += z if y >= 0 else -z
            length2 = f32(f32(f32(x*x) + f32(y*y)) + f32(z*z))
            scale = f32(limit / f32(math.sqrt(length2)))
            values = [quantize(v, scale) for v in (x, y, z)] + [w]
        else:
            denominator = w | 3
            remainder = f32(2 * denominator**2)
            for v in (x, y, z):
                remainder = f32(remainder - f32(v*v))
            missing = f32(math.sqrt(max(0, remainder)))
            scale = f32(f32(limit / f32(math.sqrt(2))) / denominator)
            values = [quantize(v, scale) for v in (missing, x, y, z)]
            rotate = w & 3
            values = values[-rotate:] + values[:-rotate]
        record.pack_into(out, offset, *values)


def meshopt(data, ext):
    mode, count, stride = ext["mode"], ext["count"], ext["byteStride"]
    method = ext.get("filter", "NONE")
    if not data or count <= 0:
        raise ValueError("empty compressed view")
    if mode == "ATTRIBUTES":
        out = meshopt_attributes(data, count, stride)
        meshopt_filter(out, stride, method)
        return out
    if mode in ("INDICES", "TRIANGLES") and method == "NONE":
        return meshopt_indices(data, count, stride, mode)
    raise ValueError(f"unsupported meshopt mode/filter {mode}/{method}")


READ_ERRORS = (ValueError, KeyError, IndexError, TypeError, ArithmeticError, struct.error, OSError)


class GLB:
    """Read embedded glTF buffer views, including interleaved and normalized attributes."""
    def __init__(self, path):
        raw = path.read_bytes()
        magic, version, length, size, kind = struct.unpack_from("<4sIII4s", raw)
        if (magic, version, length, kind) != (b"glTF", 2, len(raw), b"JSON"):
            raise ValueError(f"Invalid glTF header in {path.name}")
        self.doc = json.loads(raw[20:20+size])
        self.buffer = memoryview(raw)[28+size:]

        self.views = {}
        self.arrays = {}

    def region(self, spec):
        start = spec.get("byteOffset", 0)
        length = spec["byteLength"]
        if spec["buffer"] != 0 or start < 0 or length <= 0 or start + length > len(self.buffer):
            raise ValueError("range outside embedded binary buffer")
        return self.buffer[start:start+length]

    def view(self, index):
        if index not in self.views:
            view = self.doc["bufferViews"][index]
            ext = view.get("extensions", {}).get("EXT_meshopt_compression")
            if ext is None:
                data = self.region(view)
            else:
                if ext["count"] * ext["byteStride"] != view["byteLength"]:
                    raise ValueError("compressed view size disagrees with count and stride")
                if view.get("byteStride", ext["byteStride"]) != ext["byteStride"]:
                    raise ValueError("compressed stride disagrees with view")
                # The parent buffer can be a placeholder with no payload.
                data = meshopt(self.region(ext), ext)
            self.views[index] = data
        return self.views[index]

    def accessor(self, index):
        if index < 0:
            raise ValueError(f"negative accessor {index}")
        try:
            return self.doc["accessors"][index]
        except (KeyError, IndexError) as error:
            raise ValueError(f"accessor {index} missing") from error

    def array(self, index):
        if index not in self.arrays:
            try:
                self.arrays[index] = self.unpack_array(self.accessor(index))
            except READ_ERRORS as error:
                raise ValueError(f"accessor {index}: {error}") from error
        return self.arrays[index]

    def unpack_array(self, acc):
        if "sparse" in acc:
            raise ValueError("sparse data unsupported")
        view = self.doc["bufferViews"][acc["bufferView"]]
        data = self.view(acc["bufferView"])
        offset = acc.get("byteOffset", 0)
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
        kind = {5120:"b", 5121:"B", 5122:"h", 5123:"H", 5125:"I", 5126:"f"}[acc["componentType"]]
        unpack = struct.Struct("<" + kind * width)
        stride = view.get("byteStride", unpack.size)
        count = acc["count"]
        if count <= 0 or offset < 0 or stride < unpack.size or offset + (count-1)*stride + unpack.size > len(data):
            raise ValueError("accessor range outside buffer view")
        values = [unpack.unpack_from(data, offset + i*stride) for i in range(count)]
        if acc.get("normalized") and kind != "f":
            limit = 2 ** (8 * unpack.size // width - int(kind.islower())) - 1
            return [tuple(max(-1., x / limit) for x in row) for row in values]
        return values


def triangle_density(positions, uv, indices, size, scale):
    """sqrt(texel area / surface area) per triangle. The two factors of 1/2 cancel."""
    for i, j, k in zip(*[iter(indices)]*3, strict=True):
        a, b, c = positions[i], positions[j], positions[k]
        x, y, z = [(v-u)*s for u, v, s in zip(a, b, scale)]
        r, t, w = [(v-u)*s for u, v, s in zip(a, c, scale)]
        double_area = math.hypot(y*w-z*t, z*r-x*w, x*t-y*r)
        if double_area:
            (u, v), (p, q), (m, n) = uv[i], uv[j], uv[k]
            area = abs((p-u)*(n-v) - (m-u)*(q-v))
            yield math.sqrt(area * size[0] * size[1] / double_area)


def xyz(value):
    return tuple(value) if isinstance(value, list) else (value,)*3


def density(values):
    return round(median(values), 5) if values else na("no measurable UV triangles with a base texture")


@cache
def geometry(pkg, ref, scale=(1, 1, 1)):
    plug = pkg.read(ref) if ref.endswith(".csplug") else {}
    mesh = plug.get("mesh") or plug.get("cloak", {}).get("grid") or ref
    if mesh not in pkg.files or not mesh.endswith(".glb"):
        pkg.missing.add(mesh)
        return None, []
    scale = tuple(a*b for a, b in zip(scale, xyz(plug.get("scale", 1))))
    try:
        return measure_mesh(pkg, ref, mesh, scale, plug)
    except READ_ERRORS as error:
        pkg.missing.add(f"{mesh}: {error}")
        return None, []


def measure_mesh(pkg, ref, mesh, scale, plug):
    glb = GLB(pkg.files[mesh])
    doc = glb.doc
    all_nodes = doc.get("nodes", [])
    nodes = [n for n in all_nodes if "mesh" in n]
    roots = [n for n in all_nodes if "CS_shape" in n.get("extensions", {})]
    if roots:
        root, = roots
        shape = root["extensions"]["CS_shape"]
        hidden = (shape.get("collision"), shape.get("climb"))
        nodes = [all_nodes[i] for i in root.get("children", []) if i not in hidden]
        scale = tuple(a*b for a, b in zip(scale, xyz(root.get("scale", 1))))
    elif any(re.fullmatch("lod[0-3]", n.get("name", "")) for n in nodes):
        nodes = [n for n in nodes if n.get("name") == "lod0"]
    elif not nodes:
        nodes = [{"mesh": i} for i in range(len(doc.get("meshes", [])))]
    triangles = vertices = 0
    samples, materials, textures = [], set(), set()
    for node in nodes:
        # KHR_mesh_quantization can move the position range into the instance transform.
        instance_scale = tuple(a*b for a, b in zip(scale, xyz(node.get("scale", 1))))
        used = set()
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            if "CS_collision" in prim.get("extensions", {}) or prim.get("mode", 4) != 4:
                continue
            attrs = prim["attributes"]
            position = attrs["POSITION"]
            if position not in used:
                vertices += glb.accessor(position)["count"]
                used.add(position)
            count = glb.accessor(prim.get("indices", position))["count"]
            triangles += count // 3
            mat = {}
            if "material" in plug:
                mat = plug["material"]
                materials.add("plug")
            elif "material" in prim:
                materials.add(prim["material"])
                detail = doc["materials"][prim["material"]]
                mat = detail.get("extensions", {}).get("CS_material", {})
            refs = [mat.get("texture"), mat.get("texture2"), *mat.get("texture_frames", [])]
            textures.update(x for x in refs if x)
            base = mat.get("texture") or next(iter(mat.get("texture_frames", [])), None)
            if not base or "TEXCOORD_0" not in attrs or not isinstance(pkg.size(base), tuple):
                continue
            try:
                positions = glb.array(position)
                uv = glb.array(attrs["TEXCOORD_0"])
                if "indices" in prim:
                    indices = [i for i, in glb.array(prim["indices"])]
                    label = f"accessor {prim['indices']}"
                else:
                    indices = range(count)
                    label = f"unindexed accessor {position}"
                if count % 3 or min(indices) < 0 or max(indices) >= min(len(positions), len(uv)):
                    raise ValueError(f"{label}: invalid triangle indices {min(indices)}..{max(indices)} "
                                     f"for {len(positions)} positions and {len(uv)} UVs")
                # Avoid partially counting a corrupt primitive.
                densities = list(triangle_density(positions, uv, indices, pkg.size(base), instance_scale))
                if not all(map(math.isfinite, densities)):
                    raise ValueError(f"{label}: non-finite texel density")
                samples.extend(densities)
            except READ_ERRORS as error:
                pkg.missing.add(f"{mesh}: {error}")
    return dict(asset=ref, mesh=mesh, triangles=triangles, vertices=vertices, materials=len(materials),
                textures=pkg.textures(textures), texels_per_m=density(samples),
                measured_triangles=len(samples)), samples


def assembly(pkg, parts, scale=1):
    rows, samples = {}, []
    for slot, ref in parts.items():
        row, values = geometry(pkg, ref, xyz(scale))
        if row is not None:
            rows[slot] = row
            samples.extend(values)
    complete = rows and len(rows) == len(parts)
    result = {key: sum(p[key] for p in rows.values()) if complete else na("missing model geometry")
              for key in ("triangles", "vertices", "materials")}
    result.update(parts=rows, textures={k: v for p in rows.values() for k, v in p["textures"].items()},
                  texels_per_m=density(samples), measured_triangles=len(samples))
    return result


@cache
def timeline(pkg, asset):
    if asset not in pkg.files:
        pkg.missing.add(asset)
        return 30, []
    try:
        return read_timeline(GLB(pkg.files[asset]))
    except READ_ERRORS as error:
        pkg.missing.add(f"{asset}: {error}")
        return 30, []


def read_timeline(glb):
    anim = glb.doc["animations"][0]
    meta = anim.get("extensions", {}).get("CS_timeline", glb.doc.get("extensions", {}).get("CS_timeline", {}))
    samplers = anim.get("samplers", [])
    times = {s["input"]: [x for x, in glb.array(s["input"])] for s in samplers}
    return meta.get("frame_rate", 30), [times[s["input"]] for s in samplers]


@cache
def animations(pkg, asset, track, kind):
    from bisect import bisect_left, bisect_right
    frame_rate, channels = timeline(pkg, track)
    roles = defaultdict(set)
    for binding in pkg.read("profile/entities/bindings.toml").get("binding", []):
        if kind in binding["kind"] or kind == "unclassified":
            for name in binding["clips"]:
                roles[name].add(binding["action"])
    variants = defaultdict(set)
    clips = []
    for index, clip in enumerate(pkg.read(asset).get("clip", [])):
        name = clip["name"]
        actions = roles[name] | roles[index]
        if not actions:
            actions = {re.sub(r"[_ -]?\d+$", "", name) or name}
        for role in actions:
            variants[role].add(name)
        a, b, rate = clip["start"], clip["end"], clip["rate"]
        seconds = (b-a)/rate if rate else na("paused clip")
        measured = na("pose, paused clip or unavailable timeline")
        if b > a and rate and channels:
            # Count authored intervals per sampler, in the actual playback window.
            left, right = a/frame_rate - 1e-5, b/frame_rate + 1e-5
            measured = round(median(max(0, bisect_right(c, right) - bisect_left(c, left) - 1)
                                    for c in channels) / seconds, 5)
        clips.append(dict(name=name, roles=sorted(actions), duration_s=seconds, playback_fps=rate,
                          keys_per_s=measured))
    if asset not in pkg.files:
        pkg.missing.add(asset)
    return dict(timeline=track, table=asset, clips=clips,
                clip_count=len(clips) if asset in pkg.files else na("clip table unavailable"),
                role_variants={k: len(v) for k, v in sorted(variants.items())})


def attached(pkg, refs):
    effects = []
    for ref in sorted(set(filter(None, refs))):
        if ref not in pkg.files:
            pkg.missing.add(ref)
            return na("attachment descriptor outside package")
        effects.extend(pkg.read(ref).get("entry", []))
    return effects


def characters(pkg):
    kinds = defaultdict(set)
    players = set()
    for table in ("races", "race_looks", "creation"):
        for race in pkg.table(table):
            if race.get("looks"):
                kinds[race["looks"]].add("player")
            if race.get("select_character"):
                players.add(race["select_character"])
    for npc in pkg.table("npc_templates"):
        kinds[npc.get("look")].add(npc.get("kind", "monster"))
    models = {p: pkg.read(p) for p in pkg.files if p.endswith(".cschr")}
    direct, rigs, plugs = defaultdict(set), defaultdict(set), defaultdict(list)
    for ref in players:
        direct[ref].add("player")
    for look in pkg.table("looks"):
        ref = look.get("character")
        direct[ref].update(kinds[look["id"]])
        if look.get("body") and not direct[ref]:
            direct[ref].add("player")
        plugs[ref].append(look.get("effect_plug"))
        if ref in models:
            rigs[models[ref]["skeleton"]].update(direct[ref])
    for ref, model in models.items():
        if "layers" in model and ref not in direct:
            rigs[model["skeleton"]].add("player")
    result, libraries = [], {}
    for ref, model in models.items():
        rig = model["skeleton"]
        classes = direct[ref] or ({"player"} if "layers" in model else rigs[rig])
        kind = next((c for c in ("player", "monster", "npc") if c in classes), "unclassified")
        body = dict(model.get("parts", {}))
        body.update({"plug." + k: v for k, v in model.get("plugs", {}).items() if v})
        row = assembly(pkg, body, model.get("scale", 1))
        for key in ("triangles", "vertices"):
            row["body_"+key] = sum(v[key] for s, v in row["parts"].items() if not s.startswith("plug."))
            row["plug_"+key] = sum(v[key] for s, v in row["parts"].items() if s.startswith("plug."))
        library = "|".join((kind, model["clips"], model["timeline"]))
        if library not in libraries:
            libraries[library] = animations(pkg, model["clips"], model["timeline"], kind)
        effects = attached(pkg, [*plugs[ref], model.get("effect_plug")])
        row.update(asset=ref, kind=kind, bound_kinds=sorted(classes), skeleton=rig, animation_library=library,
                   bones=bones(pkg, rig), clips=libraries[library]["clip_count"],
                   role_variants=libraries[library]["role_variants"], attached_effects=effects,
                   effect_count=len(effects) if isinstance(effects, list) else effects)
        result.append(row)
    return result, libraries


@cache
def bones(pkg, rig):
    if rig not in pkg.files:
        pkg.missing.add(rig)
        return na("skeleton unavailable")
    try:
        return len(GLB(pkg.files[rig]).doc["skins"][0]["joints"])
    except READ_ERRORS as error:
        pkg.missing.add(f"{rig}: {error}")
        return na("skeleton unreadable")


def inventory(pkg):
    profile = pkg.read("profile/items.toml")
    divisor = profile.get("variant_divisor", 0)
    variants = defaultdict(list)
    if divisor:
        for v in pkg.table("item_variants"):
            variants[v["id"] // divisor].append(v)
    for base in pkg.table("items"):
        options = variants.get(base.get("variant_set"))
        if not options:
            yield base
        else:
            for v in options:
                yield dict(base, **{k: v[k] for k in ("model", "icon", "effect_plug", "glow_effect") if k in v},
                           id=base["id"] + v["id"] % divisor, grade=base.get("grade", 0)+v.get("grade", 0))


def items(pkg, stock):
    bodies = defaultdict(list)
    for look in pkg.table("looks"):
        if look.get("body"):
            bodies[look["body"]].append(look["id"])
    ground = pkg.read("profile/items.toml").get("ground", {})
    world = ([assembly(pkg, {"model": ground["model"]}, ground.get("model_scale", 1))]
             if ground.get("model") else [])
    worn, looks = [], defaultdict(list)
    for look in pkg.table("item_looks"):
        fields = {k: look[k] for k in ("part", "plug") if look.get(k)}
        row = assembly(pkg, fields)
        row.update(model=look["model"], body=look.get("body", 0), id=look["id"])
        row["fits_looks"] = sorted(bodies[row["body"]]) if row["body"] else "all bodies"
        worn.append(row)
        looks[look["model"]].append((row["body"], tuple(sorted(fields.items()))))
    groups, icons = defaultdict(set), defaultdict(set)
    item_rows = []
    for item in stock:
        tier = item.get("grade", 0)
        category = item.get("category", "other")
        visual = tuple(sorted(looks.get(item.get("model"), [])))
        for slot in item.get("slots", []):
            group = groups[tier, slot]
            if visual:
                group.add((visual, item.get("effect_plug"), item.get("glow_effect")))
        icons[category].update([item["icon"]] if item.get("icon") else [])
        item_rows.append(dict(id=item["id"], category=category, grade=tier, slots=item.get("slots", []),
                              model=item.get("model"), icon=item.get("icon")))
    return dict(world=world, worn=worn, catalog=item_rows,
                variants=[dict(tier=k[0], slot=k[1], visual_variants=len(v)) for k, v in sorted(groups.items())],
                icons_by_class={k: len(v) for k, v in sorted(icons.items())})


class Reader:
    """Little-endian fields within one bounded section."""
    def __init__(self, data):
        self.data = memoryview(data)
        self.pos = 0

    def take(self, n):
        if n < 0 or n > len(self.data) - self.pos:
            raise ValueError("truncated section")
        self.pos += n
        return self.data[self.pos-n:self.pos]

    def fields(self, fmt):
        record = struct.Struct("<"+fmt)
        return record.unpack(self.take(record.size))

    def number(self, fmt="I"):
        return self.fields(fmt)[0]

    def string(self, fmt="H"):
        return bytes(self.take(self.number(fmt))).decode("utf-8")


def csb(path, magic):
    raw = path.read_bytes()
    stream = Reader(raw)
    kind, version, flags, count = stream.fields("4sHHI")
    if kind != magic or version != 1 or flags or count > 64:
        raise ValueError("invalid CSB header")
    parts, spans = {}, [(0, 12 + count*12)]
    for _ in range(count):
        tag, pos, size = stream.fields("4sII")
        if (tag in parts or pos % 8 or pos+size > len(raw)
                or any(pos < b and pos+size > a for a, b in spans)):
            raise ValueError(f"invalid CSB section {tag!r}")
        spans.append((pos, pos+size))
        parts[tag] = memoryview(raw)[pos:pos+size]
    return parts


def strings(data):
    stream = Reader(data)
    return [stream.string() for _ in range(stream.number())]


def binary_zone(path):
    parts = csb(path, b"CSBZ")
    head = Reader(parts[b"HEAD"])
    head.take(44)
    zone = dict(terrain=head.string(), objects=[], sound_sets=[], sound_areas=[])
    if b"OBJS" in parts:
        shapes = strings(parts[b"SHAP"])
        records = Reader(parts[b"OBJS"])
        for index, x, y, z in struct.iter_unpack("<I3f52x", records.take(68*records.number())):
            zone["objects"].append(dict(shape=shapes[index], position=[x, y, z]))
    if b"SOND" in parts:
        sound = Reader(parts[b"SOND"])
        for _ in range(sound.number()):
            slots = [dict(sound=sound.string(), interval=sound.number("f")) for _ in range(8)]
            zone["sound_sets"].append(dict(loops=slots[:4], points=slots[4:], music=sound.string()))
        for _ in range(sound.number()):
            zone["sound_areas"].append(dict(set=sound.number("16xH2x")))
    return zone


def binary_terrain(path):
    parts = csb(path, b"CSBT")
    samples, cell, x, z = Reader(parts[b"HEAD"]).fields("I3f")
    if not 2 <= samples <= 1025 or cell <= 0 or len(parts[b"CELL"]) != (samples-1)**2 * 8:
        raise ValueError("invalid terrain dimensions")
    water = Reader(parts[b"WATR"]).number() if b"WATR" in parts else 0
    tiles = strings(parts[b"TILE"]) if b"TILE" in parts else []
    cells = struct.iter_unpack("<HH2xBx", parts[b"CELL"])
    return dict(samples_per_side=samples, cell_size=cell, origin=[x, z], water_count=water,
                tile_textures=tiles, layers=cell_layers(cells, tiles, 1, samples-1))


def binary_walk(path):
    parts = csb(path, b"CSBW")
    x, z, step, width, height, flags = Reader(parts[b"HEAD"]).fields("3f3I")
    if not 0 < width*height == len(parts[b"CELL"]) <= 16777216 or step <= 0:
        raise ValueError("invalid walk grid dimensions")
    return x, z, step, width, height, flags & 1, bytes(parts[b"CELL"])


def table_column(stream):
    """Read the self-describing CSTABLE schema, including defaults we can skip."""
    name = stream.string("I")
    shape, size, flags, tag = stream.fields("BIBB")
    enum, fields = [], []
    fmt = ("?", "b", "h", "i", "q", "B", "H", "I", "Q", "f", "d",
           "s", "s", "s", None, "H", "Q", None)[tag]
    if 1 <= tag <= 10:
        stream.take(8 * stream.number("B").bit_count())
    elif tag == 11:
        stream.take(4)
    elif tag in (13, 15, 16):
        enum = [stream.string("I") for _ in range(stream.number())]
    elif tag == 14:
        stream.string("I")
        fmt = "IiQs"[stream.number("B")]
    elif tag == 17:
        fields = [table_column(stream) for _ in range(stream.number("B"))]
    column = name, shape, size, fmt, enum if tag == 15 else [], fields, flags
    if flags & 2:
        skip_default(stream, column)
    return column


def skip_default(stream, column):
    _, shape, size, fmt, _, fields, _ = column
    count = stream.number() if shape == 2 else size if shape else 1
    if fmt == "s":
        for _ in range(count):
            stream.string("I")
    elif fields:
        for _ in range(count):
            for child in fields:
                if child[-1] & 1 and stream.number("B"):
                    continue
                skip_default(stream, child)
    elif count:
        stream.take(count * struct.calcsize("<"+fmt))


def compiled_table(path, columns):
    """Read projected scalar, array and list columns from TBL-030 framing 1/2."""
    data = memoryview(path.read_bytes())
    magic, version, flags, rows, count = struct.unpack_from("<8sHHII", data)
    directory, length, layout, pool, pool_size, total = struct.unpack_from("<6I", data, 56)
    if (magic != b"CSTABLE\0" or version not in (1, 2) or flags or total != len(data)
            or rows > 1_000_000 or count > 1024 or layout + 24*count > total):
        raise ValueError("invalid compiled table header")
    schema = Reader(data[directory:directory+length])
    tag, rev, _, n, _ = schema.fields("8sHHII")
    if tag != b"CSSCHEMA" or rev not in (1, 2, 3) or n != count:
        raise ValueError("bad column directory")
    pool = Reader(data[pool:pool+pool_size])
    length = pool.number()
    offsets = pool.take((length+1)*4)
    strings = pool.data[pool.pos:]

    def string(index):
        a, b = struct.unpack_from("<II", offsets, index*4)
        if b > len(strings) or a > b:
            raise ValueError("invalid string range")
        return bytes(strings[a:b]).decode("utf-8")

    result = []
    for i in range(count):
        name, shape, size, fmt, enum, _, _ = table_column(schema)
        if name not in columns or not fmt:
            continue
        if not result:
            result = [{} for _ in range(rows)]
        bitmap, bits, indices, nbytes, values, size_bytes = struct.unpack_from("<6I", data, layout+i*24)
        values = data[values:values+size_bytes]
        indices = data[indices:indices+nbytes]
        field = struct.Struct("<"+("I" if fmt == "s" else fmt))

        def value(j):
            v, = field.unpack_from(values, j*field.size)
            return string(v) if fmt == "s" else enum[v] if enum else v

        for j, row in enumerate(result):
            if bits and data[bitmap+j//8] & (1 << (j%8)):
                continue
            if shape == 0:
                row[name] = value(j)
            else:
                a, b = struct.unpack_from("<II", indices, j*4) if shape == 2 else (j*size, (j+1)*size)
                if b < a or b*field.size > size_bytes:
                    raise ValueError("invalid array offsets")
                row[name] = [value(k) for k in range(a,b)]
    return result


COLUMNS = {
    "zones": "id zone server environment music_town music_battle",
    "respawn_points": "zone to_zone area",
    "npc_templates": "id kind look level",
    "races": "id looks select_character", "race_looks": "race looks", "creation": "race looks",
    "looks": "id body character effect_plug", "sound": "id asset",
    "items": "id category model variant_set icon effect_plug glow_effect grade slots",
    "item_variants": "id model icon effect_plug glow_effect grade",
    "item_looks": "id model body part plug",
    "skills": "id name classes icon cast_effect release_effect projectile_effect target_effect cast_action release_action",
    "effects": "id sound effect",
}


def cell_layers(cells, tiles, colour_mask, width):
    """Generic surface hints only. Numerical or unlabelled texture IDs imply no land use."""
    valid = {i for i, name in enumerate(tiles) if name}
    labels = {i: set(re.findall("[a-z]+", Path(tiles[i]).stem.lower())) for i in valid}
    roads = {i for i, words in labels.items() if words & {"road", "path", "street", "track", "trail", "lane"}}
    grass = {i for i, words in labels.items() if words & {"grass", "turf", "sward"}}
    road_cells = bytearray(width*width)
    grassy, counts = 0, Counter()
    for i, (first, second, flags) in enumerate(cells):
        if first not in valid or flags & colour_mask:
            counts[0] += 1
            continue
        counts[1 + (second in valid)] += 1
        if first in roads or second in roads:
            road_cells[i] = 1
        if first in grass or second in grass:
            grassy += 1
    return dict(max_layers=max(counts), mean_layers=(counts[1]+2*counts[2])/sum(counts.values()),
                cells_by_layers=dict(sorted(counts.items())), detail_cells=counts[2],
                grass_texture_cells=grassy if grass else na("no grass-labelled texture"),
                road_texture_cells=road_cells.count(1), mask=road_cells)


def corridor(pkg, row, server, ground, objects, layers):
    """Rasterise unions of 50 m buffers. Count each placement and each cell at most once."""
    size = ground["samples_per_side"]-1
    cell = ground["cell_size"]
    ox, oz = ground.get("origin", [0, 0])
    grid = server.get("walk_grid")
    walk = None
    if grid in pkg.files:
        try:
            walk = binary_walk(pkg.files[grid])
        except READ_ERRORS as error:
            pkg.missing.add(f"{grid}: {error}")
    # The denominator includes blocked ground, where buildings and props often stand.
    # Only the road seeds must be walkable. Respawn and bind areas are independent.
    def walkable(x, z):
        if not walk:
            return True
        x0, z0, step, nx, nz, closed, mask = walk
        i = math.floor((x-x0)/step)
        j = math.ceil((z-z0)/step)-1 if closed else math.floor((z-z0)/step)
        return 0 <= i < nx and 0 <= j < nz and mask[j*nx+i]

    def grid_point(pos):
        return (pos[0]-ox)/cell, (pos[-1]-oz)/cell

    def place(pos):
        x, z = grid_point(pos)
        return x, z, x, z

    towns = [place(server["start"]["position"])] if server.get("start") else []
    for respawn in pkg.table("respawn_points"):
        if (respawn.get("to_zone") or respawn["zone"]) == row["id"]:
            area = respawn["area"]
            towns.append((*grid_point(area[:2]), *grid_point(area[2:])))
    camps = [place(b["position"]) for b in server.get("bind", [])]
    mask = layers.get("mask") if isinstance(layers, dict) else None

    def road_runs():
        if not mask:
            return
        for j in range(size):
            start = None
            for i in range(size+1):
                if i < size and mask[j*size+i] and walkable(ox+(i+.5)*cell, oz+(j+.5)*cell):
                    if start is None:
                        start = i
                elif start is not None:
                    yield start, j, i, j+1
                    start = None

    radius = 50/cell
    union = bytearray(size*size)
    points = []
    for obj in objects:
        if "position" in obj:
            x, z = grid_point(obj["position"])
            if 0 <= x < size and 0 <= z < size:
                points.append(int(z)*size + int(x))
    areas = {}
    def record(name, data, selected):
        cells = data.count(selected)
        square_km = cells * (cell/1000)**2
        n = sum(data[p] == selected for p in points)
        areas[name] = dict(area_km2=square_km, objects=n, objects_per_km2=(
            n/square_km if cells else na("empty survey area")))

    for kind, features in (("roads", road_runs()), ("towns", towns), ("camps", camps)):
        coverage = bytearray(size*size)
        for left, top, right, bottom in features:
            begin = max(0, math.ceil(top-radius-.5))
            stop = min(size, math.floor(bottom+radius-.5)+1)
            for j in range(begin, stop):
                dz = max(top-j-.5, j+.5-bottom, 0)
                dx = math.sqrt(max(0, radius**2 - dz**2))
                a = max(0, math.ceil(left-dx-.5))
                b = min(size, math.floor(right+dx-.5)+1)
                if b > a:
                    start, end = j*size+a, j*size+b
                    coverage[start:end] = union[start:end] = b"\x01"*(b-a)
        if coverage.count(1):
            record(kind, coverage, 1)
    if areas:
        record("roads_towns_camps", union, 1)
        record("wild", union, 0)
    return dict(regions=areas, walkable_cells=walk[-1].count(1) if walk else na("no binary walk grid"),
                placed_centres_in_bounds=len(points), excluded_centres=len(objects)-len(points))


@cache
def tile_layers(pkg, ref, tiles):
    """TER-060. Decode both 8 and 16 bit non-interlaced RGBA cell maps."""
    if ref not in pkg.files:
        return na("no tile image in package")
    data = pkg.files[ref].read_bytes()
    width, height, depth, colour, _, _, interlace = struct.unpack_from(">IIBBBBB", data, 16)
    if colour != 6 or depth not in (8, 16) or interlace or max(width, height) > 1024:
        return na("expected non-interlaced RGBA terrain cells")
    chunks, i = [], 8
    while i < len(data):
        length, tag = struct.unpack_from(">I4s", data, i)
        if tag == b"IDAT":
            chunks.append(data[i+8:i+8+length])
        i += 12 + length
    length = (depth // 2) * width
    image = zlib.decompressobj().decompress(b"".join(chunks), height*(length+1))
    if width != height:
        return na("expected square terrain cells")
    return cell_layers(image_cells(image, width, height, depth), tiles, 8, width)


def image_cells(image, width, height, depth):
    stride = depth // 2
    length = stride * width
    previous = bytearray(length)
    for start in range(0, height * (length+1), length+1):
        mode = image[start]
        row = bytearray(image[start+1:start+1+length])
        if mode:
            for i, byte in enumerate(row):
                left = row[i-stride] if i >= stride else 0
                above = previous[i]
                if mode == 1:
                    pred = left
                elif mode == 2:
                    pred = above
                elif mode == 3:
                    pred = (left+above)//2
                elif mode == 4:
                    diag = previous[i-stride] if i >= stride else 0
                    a, b, c = abs(above-diag), abs(left-diag), abs(left+above-2*diag)
                    pred = left if a <= min(b, c) else above if b <= c else diag
                else:
                    raise ValueError("Unknown PNG filter")
                row[i] = (byte+pred) & 255
        yield from struct.iter_unpack(">3Bx" if depth == 8 else ">3H2x", row)
        previous = row


def environment(pkg, ref):
    env = pkg.read(ref)
    if not env:
        return dict.fromkeys(("sky_keys", "fog_keys", "light_keys", "day_phases", "fog_distances"),
                             na("no environment descriptor"))
    keys = env.get("change", [])
    phases = {k["at"] for k in keys if k["kind"] in ("sky_colour", "fog_colour") or
              k["kind"].startswith("light_")}
    fog = env.get("fog", {})
    mode = fog.get("mode", "linear")
    distances = dict(mode=mode, metres=na("far plane and visibility depend on the client and weather"))
    if mode == "linear":
        distances.update(start_fraction=fog.get("start", .1), end_fraction=1)
    else:
        distances.update(density=fog.get("density", 0))
    return dict(sky_keys=sum(k["kind"] == "sky_colour" for k in keys),
                fog_keys=sum(k["kind"] == "fog_colour" for k in keys),
                light_keys=sum(k["kind"].startswith("light_") for k in keys),
                day_phases=len(phases), fog_distances=distances)


def zones(pkg):
    templates = {n["id"]: n for n in pkg.table("npc_templates")}
    sound = {s["id"]: s["asset"] for s in pkg.table("sound") if s.get("asset")}
    rows = list(pkg.table("zones"))
    linked = {r.get("zone") for r in rows}
    for path in pkg.files:
        if path.endswith((".cszone", ".zone.toml")):
            asset = path.removesuffix(".zone.toml") + ".cszone" if path.endswith(".toml") else path
            if asset not in linked:
                linked.add(asset)
                rows.append(dict(id=asset, zone=asset))
    result = []
    for row in rows:
        ref = row.get("zone")
        if not ref:
            continue
        zone = pkg.landscape(ref, "zone")
        ground = pkg.landscape(zone.get("terrain"), "terrain")
        server = pkg.read(row.get("server"))
        area = ((ground["samples_per_side"]-1)*ground["cell_size"]/1000)**2 if ground else None
        objects = zone.get("objects", [])
        distinct = len({o["shape"] for o in objects})
        spawns = server.get("spawn", [])
        mobs = [s for s in spawns if s["template"] in templates and
                templates[s["template"]].get("kind", "monster") == "monster"]
        species = {templates[s["template"]].get("look", s["template"]) for s in mobs}
        levels = [templates[s["template"]].get("level", 1) for s in mobs]
        residents = [s for s in spawns if templates.get(s["template"], {}).get("kind") == "npc"]
        sets = zone.get("sound_sets", [])
        emitters = 0
        tracks = {s["music"] for s in sets if s.get("music")}
        for a in zone.get("sound_areas", []):
            field = sets[a["set"]]
            emitters += sum(bool(slot.get("sound")) for k in ("loops", "points") for slot in field.get(k, []))
        for music in [row.get("music_town"), *row.get("music_battle", [])]:
            if music:
                tracks.add(sound.get(music, str(music)))
        tiles = ground.get("tile_textures", [])
        layers = ground.get("layers") or tile_layers(pkg, ground.get("tile_image"), tuple(tiles))
        survey = corridor(pkg, row, server, ground, objects, layers) if ground else {"regions": {}}
        if isinstance(layers, dict):
            layers = {k: v for k, v in layers.items() if k != "mask"}
        no_area = na("terrain source unavailable")
        no_zone = na("zone authoring source unavailable")
        no_server = na("no server descriptor")
        no_species = no_server if not server else na("unresolved NPC template")
        known = bool(server) and all(s["template"] in templates for s in spawns)
        no_districts = na("no standardized road, town or camp boundaries in zone data")
        entry = dict(id=row["id"], asset=ref, area_km2=area or no_area,
                     objects=len(objects) if zone else no_zone, distinct_models=distinct if zone else no_zone,
                     reuse_ratio=len(objects)/distinct if distinct else na("no objects"),
                     grid_spacing_m=ground.get("cell_size", no_area), tile_textures=pkg.textures(tiles),
                     tile_count=len(set(filter(None, tiles))) if ground else no_area,
                     texture_layers=layers["max_layers"] if isinstance(layers, dict) else layers,
                     layers=layers, water_bodies=ground.get("water_count", len(ground.get("water", []))) if ground else no_area,
                     survey=survey,
                     grass_per_km2=na("TER-050 defines no grass instances. Grass texture coverage is separate"),
                     ambient_emitters=emitters if zone else no_zone, music_tracks=sorted(tracks),
                     track_count=len(tracks) if zone else no_zone,
                     spawn_points=len(spawns) if server else no_server,
                     monster_spawn_points=len(mobs) if known else no_species,
                     monsters=sum(s.get("count", 1) for s in mobs) if known else no_species,
                     monster_templates=len({s["template"] for s in mobs}) if known else no_species,
                     monster_species=len(species) if known else no_species,
                     npcs=sum(s.get("count", 1) for s in residents) if known else no_species,
                     npcs_per_town=no_districts, **environment(pkg, row.get("environment")))
        for key in ("detail_cells", "grass_texture_cells"):
            value = layers[key] if isinstance(layers, dict) else layers
            entry[key+"_per_km2"] = value/area if area and isinstance(value, int) else value
        for label in ("roads", "towns", "camps", "roads_towns_camps"):
            region = survey["regions"].get(label, {})
            entry["objects_per_km2_within_50m_of_"+label] = region.get("objects_per_km2", na("no mapped "+label))
        entry["wild_objects_per_km2"] = survey["regions"].get("wild", {}).get("objects_per_km2", no_districts)
        for k in ("objects", "ambient_emitters", "spawn_points", "monster_spawn_points", "monster_species"):
            entry[k+"_per_km2"] = (entry[k]/area if area and isinstance(entry[k], int)
                                   else no_area if not area else entry[k])
        for k, f in (("level_min", min), ("level_max", max)):
            entry[k] = f(levels) if levels and known else na("no resolved monster levels")
        result.append(entry)
    return result


def binary_effect(path):
    """Read the CSBE part lengths and skip the variable-sized frame list (FXF-010)."""
    raw = path.read_bytes()
    magic, version, _, count = struct.unpack_from("<4sHHI", raw)
    if magic != b"CSBE" or version != 1 or count > 64:
        raise ValueError("Invalid CSBE v1 header")
    sections, used = {}, []
    for i in range(count):
        key, start, length = struct.unpack_from("<4sII", raw, 12+12*i)
        end = start+length
        if (start < 12+count*12 or end > len(raw) or key in sections or
                any(start < b and a < end for a, b in used)):
            raise ValueError("Invalid CSBE section")
        sections[key] = memoryview(raw)[start:end]
        used.append((start, end))
    parts = sections[b"PART"]
    expected, = struct.unpack_from("<H", sections[b"HEAD"], 14)
    offset, result = 0, []
    for _ in range(expected):
        size, = struct.unpack_from("<I", parts, offset)
        offset += 4
        block = parts[offset:offset+size]
        offset += size
        if len(block) != size or size < 86:
            raise ValueError("Invalid effect block")
        row = {}
        if block[0] == 1:
            frames, = struct.unpack_from("<H", block, 84)
            pos = 86
            for _ in range(frames):
                pos += 2+struct.unpack_from("<H", block, pos)[0]
            limit, burst = struct.unpack_from("<HH", block, pos)
            row = dict(particle=dict(max_particles=limit, burst=burst))
        result.append(row)
    if offset != len(parts):
        raise ValueError("Incomplete effect part list")
    return result


def effects(pkg):
    bundles = {}
    for ref in pkg.files:
        if ref.endswith(".effect.toml"):
            parts = pkg.read(ref).get("part", [])
            asset = ref.removesuffix(".effect.toml")+".cseffect"
        elif ref.endswith(".cseffect"):
            asset, parts = ref, binary_effect(pkg.files[ref])
        else:
            continue
        pools = [part["particle"] for part in parts if "particle" in part]
        bundles[asset] = dict(asset=asset, parts=len(parts), emitters=len(pools),
                              particles=sum(p["max_particles"] for p in pools),
                              burst=sum(p.get("burst", 0) for p in pools))
    index = {r["id"]: r for r in pkg.table("effects")}
    actions = defaultdict(set)
    for binding in pkg.read("profile/entities/bindings.toml").get("binding", []):
        actions[binding["action"]].update(binding["clips"])
    skills = []
    for skill in pkg.table("skills"):
        stages = {}
        sounds = set()
        total = 0
        for stage in ("cast", "release", "projectile", "target"):
            ref = skill.get(stage+"_effect")
            if ref is None:
                continue
            fx = index.get(ref, {})
            asset = fx.get("effect")
            stages[stage] = dict(id=ref, asset=asset)
            if asset not in bundles:
                pkg.missing.add(asset or f"effect {ref}")
                total = na("missing effect source")
            elif isinstance(total, int):
                total += bundles[asset]["parts"]
            if fx.get("sound"):
                sounds.add(fx["sound"])
        animations_by_stage = {}
        for stage in ("cast", "release", "impact"):
            action = skill.get(stage+"_action")
            if action:
                animations_by_stage[stage] = dict(action=action, clips=sorted(actions[action], key=str))
            else:
                animations_by_stage[stage] = na("no "+stage+" action in skill record")
        skills.append(dict(id=skill["id"], name=skill.get("name"), stages=stages,
                           effect_parts=total, sound_ids=sorted(sounds), sound_count=len(sounds),
                           animations=animations_by_stage,
                           **{k+"_animations": len(v["clips"]) if isinstance(v, dict) else v
                              for k, v in animations_by_stage.items()}))
    return list(bundles.values()), skills


def dimensions(rows, key):
    sizes = {name: size for row in rows for name, size in row[key].items()}
    return {label: stats(v[i] if isinstance(v, tuple) else v for v in sizes.values())
            for i, label in enumerate(("width_px", "height_px"))}


def interface(pkg, stock, categories):
    icons = defaultdict(set)
    # Find all tables with actual icon columns, including profile-defined ones.
    for name in sorted(pkg.tables):
        rows = stock if name == "items" else pkg.table(name)
        for row in rows:
            if isinstance(row.get("icon"), str) and row["icon"].endswith((".ktx2", ".cstexseq")):
                icons[name].add(row["icon"])
    by_class = defaultdict(set)
    for skill in pkg.table("skills"):
        if skill.get("icon"):
            for key in skill.get("classes") or ["unrestricted"]:
                by_class[str(key)].add(skill["icon"])
    return dict(icons=pkg.textures(set().union(*icons.values())),
                item_icons_by_category=categories,
                skill_icons_by_class={key: len(refs) for key, refs in sorted(by_class.items())},
                by_table={k: pkg.textures(v) for k, v in icons.items()})


def measure(path):
    pkg = Package(path)
    stock = list(inventory(pkg))
    characters_list, libraries = characters(pkg)
    gear, locations = items(pkg, stock), zones(pkg)
    bundles, skills = effects(pkg)
    ui = interface(pkg, stock, gear["icons_by_class"])
    overview = {}
    model_metrics = "triangles vertices materials measured_triangles texels_per_m"
    for kind in sorted({m["kind"] for m in characters_list}):
        group = [m for m in characters_list if m["kind"] == kind]
        clips = [c for key in sorted({m["animation_library"] for m in group}) for c in libraries[key]["clips"]]
        overview[kind] = dict(models=len(group), **grouped(group, model_metrics + " body_triangles body_vertices plug_triangles plug_vertices bones clips effect_count"),
                              **dimensions(group, "textures"), **grouped(clips, "duration_s playback_fps keys_per_s"))
        parts = defaultdict(list)
        for model in group:
            for slot, part in model["parts"].items():
                parts[slot].append(part)
        for slot, rows in sorted(parts.items()):
            overview[f"{kind} / {slot}"] = dict(**grouped(rows, model_metrics), **dimensions(rows, "textures"))
        roles = sorted({k for m in group for k in m["role_variants"]})
        overview[kind+" variants per role"] = {k: stats(m["role_variants"].get(k, 0) for m in group)
                                              for k in roles}
    for kind in ("world", "worn"):
        rows = gear[kind]
        overview["items / "+kind] = dict(models=len(rows), **grouped(rows, model_metrics),
                                         **dimensions(rows, "textures"))
    for category in gear["icons_by_class"]:
        ids = {r["model"] for r in gear["catalog"] if r["category"] == category}
        rows = [r for r in gear["worn"] if r["model"] in ids]
        if rows:
            overview["worn / "+category] = dict(**grouped(rows, model_metrics), **dimensions(rows, "textures"))
    overview["item variants"] = grouped(gear["variants"], "visual_variants")
    overview["zones"] = grouped(locations, """area_km2 objects distinct_models reuse_ratio objects_per_km2
        objects_per_km2_within_50m_of_roads objects_per_km2_within_50m_of_towns objects_per_km2_within_50m_of_camps
        objects_per_km2_within_50m_of_roads_towns_camps wild_objects_per_km2 grid_spacing_m texture_layers
        tile_count grass_per_km2 detail_cells_per_km2 grass_texture_cells_per_km2 water_bodies day_phases sky_keys fog_keys light_keys ambient_emitters
        ambient_emitters_per_km2 track_count npcs npcs_per_town spawn_points spawn_points_per_km2
        monster_spawn_points monster_spawn_points_per_km2 monsters monster_templates monster_species
        monster_species_per_km2 level_min level_max""")
    overview["zones"]["fog_start_fraction"] = stats(z["fog_distances"].get("start_fraction")
        for z in locations if isinstance(z["fog_distances"], dict))
    overview["zones"]["fog_end_fraction"] = stats(z["fog_distances"].get("end_fraction")
        for z in locations if isinstance(z["fog_distances"], dict))
    overview["zones"]["fog_metres"] = na("runtime far plane and weather")
    overview["terrain textures"] = dimensions(locations, "tile_textures")
    overview["skills"] = grouped(skills, "effect_parts sound_count cast_animations release_animations impact_animations")
    overview["effects"] = grouped(bundles, "parts emitters particles burst")
    overview["interface"] = dict(**dimensions([ui], "icons"), unique_icons=stats(gear["icons_by_class"].values()),
                                 unique_skill_icons=stats(ui["skill_icons_by_class"].values()))
    for key, values in ui["by_table"].items():
        overview["icons / "+key] = dimensions([dict(icons=values)], "icons")
    totals = dict(character_models=len(characters_list), clip_tables=len({v["table"] for v in libraries.values()}),
                  items=len(stock), worn_looks=len(gear["worn"]), world_models=len(gear["world"]),
                  zones=len(locations), scenes=len({r["asset"] for r in locations}),
                  music_tracks=len({t for r in locations for t in r["music_tracks"]}),
                  skills=len(skills), effects=len(bundles), icons=len(ui["icons"]))
    table_inputs = {key: dict(files=pkg.tables.get(key, []), rows=len(pkg.table(key)))
                    for key in COLUMNS}
    return dict(format=1, table_inputs=table_inputs, package=pkg.manifest.get("name", path.name), totals=totals, summary=overview,
                characters=characters_list, animations=libraries, items=gear, zones=locations,
                effects=bundles, skills=skills, interface=ui, unresolved=sorted(pkg.missing), methods=METHODS)


METHODS = [
    "Samples are folder assets. Percentiles use linear interpolation at (n − 1) × p and exclude unavailable values.",
    "Each character descriptor counts once, including outfit previews. Direct player bindings take precedence "
    "for shared looks. Layered player assemblies and shared skeletons classify additional descriptors.",
    "Model totals include default plugs. Body and plug subtotals are separate. Geometry uses LOD 0, excluding collision. Vertices count position records once per mesh instance. "
    "Materials count referenced slots per part. Texture statistics count each referenced asset once per group.",
    "Texels per metre are the median square root of UV pixel area divided by scaled surface area over "
    "nondegenerate triangles with a readable base texture. Missing UVs are excluded. The first frame represents a sequence.",
    "Clip statistics sample each animation library once per kind. Roles come from action bindings, falling back "
    "to clip names without numeric suffixes. Duration is (end − start) / rate. Key rate uses the median sampler "
    "interval count within the inclusive clip window divided by playback seconds.",
    "World items use the shared ground shape. Worn looks count body fits. A visual variant is a distinct set of "
    "body-to-part and plug references with the same attachment settings. Tier means item grade. Slots use table IDs.",
    "Each hosted zone counts once even when two IDs share a scene. Area uses the full terrain square. "
    "Reuse is placements per distinct shape. A spawn point is a spawn row. Species are distinct monster looks. "
    "Level ranges use spawned monsters. Ambient emitters count occupied sound slots per assigned area.",
    "50 m corridors are estimates. Road seeds are walkable tile cells labelled road, path, street, track, "
    "trail or lane. Towns use starts and respawn rectangles, camps use binds. Overlapping buffers count once. "
    "Area uses terrain cell centres, including blocked ground. Object centres outside the terrain are excluded. "
    "Wilds are the complement of the mapped union. No mapped features means no estimate.",
    "Detail cells have two active tile layers. Grass texture coverage uses grass, turf or sward in a tile name. "
    "TER-050 has no vegetation instance layer.",
    "Day phases count distinct sky colour, fog colour or light change times. Keys exclude initial values. "
    "Linear fog distances are fractions of the live far plane.",
    "Skill totals count one bundle per linked stage and distinct effect sound IDs. Particles are pool capacity "
    "with burst counts reported separately. Release actions are caster animations. No impact animation is inferred.",
    "Icon resolution is measured from texture headers. Each item category counts distinct icon references."
]


def fmt(value):
    if type(value) is float:
        return f"{value:,.4f}".rstrip("0").rstrip(".")
    return str(value).replace("|", "&#124;").replace("\n", " ")


def markdown(report):
    totals = [f"{v:,} {k.replace('_', ' ').removesuffix('s') if v == 1 else k.replace('_', ' ')}"
              for k, v in report["totals"].items()]
    lines = ["# Package quality measurements", "", f"**{fmt(report['package'])}**", "",
             " · ".join(totals), "",
             "## Hosted zones", "", "| ID | Scene | km² | Objects | Per km² | Shapes | Reuse | Spawns | Species | Levels |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for z in report["zones"]:
        levels = (f"{z['level_min']}–{z['level_max']}" if isinstance(z["level_min"], int)
                  else z["level_min"])
        lines.append("| " + " | ".join(fmt(v) for v in [z["id"], z["asset"], z["area_km2"], z["objects"],
                     z["objects_per_km2"], z["distinct_models"], z["reuse_ratio"], z["spawn_points"],
                     z["monster_species"], levels]) + " |")
    lines += ["", "## Placement density by region", "",
              "| Zone | Within 50 m per km² | Wilds per km² | Detail cells per km² |",
              "|---|---:|---:|---:|"]
    for z in report["zones"]:
        lines.append("| " + " | ".join(fmt(z[k]) for k in ("id", "objects_per_km2_within_50m_of_roads_towns_camps",
                          "wild_objects_per_km2", "detail_cells_per_km2")) + " |")
    lines += ["", "## Distinct icons by skill class", ""]
    lines.extend(f"- {fmt(k)} · {n}" for k, n in report["interface"]["skill_icons_by_class"].items())
    lines += ["", "## Distinct icons by item category", ""]
    lines.extend(f"- {fmt(k)} · {n}" for k, n in report["items"]["icons_by_class"].items())
    lines += ["", "## Visual variants by grade and slot", ""]
    groups = defaultdict(list)
    for v in report["items"]["variants"]:
        groups[v["tier"]].append(f"slot {v['slot']} × {v['visual_variants']}")
    lines.extend(f"- Grade {k} · " + ", ".join(v) for k, v in groups.items())
    lines += ["", "## Distributions", "",
              "N counts measured samples. The JSON includes every model, clip library, skill, effect, zone and texture.",
              "Sums of rates, ratios, sizes and levels are omitted here.", ""]
    for name, metrics in report["summary"].items():
        lines += ["### "+fmt(name), "", "| Metric | N | Missing | Sum | p10 | p50 | p90 |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for key, value in metrics.items():
            if isinstance(value, dict):
                total = value["total"]
                if ("per_" in key or key.endswith(("_px", "_ratio", "_fraction", "_m", "_fps"))
                        or key in ("level_min", "level_max", "texture_layers")):
                    total = "—"
                cells = [key.replace("_", " "), value["n"], value["unavailable"], total,
                         value["p10"], value["p50"], value["p90"]]
            else:
                cells = [key.replace("_", " "), value, "", "", "", "", ""]
            lines.append("| " + " | ".join(map(fmt, cells)) + " |")
        lines.append("")
    lines += ["## Measurement notes", ""] + ["- "+s for s in report["methods"]]
    if report["unresolved"]:
        lines += ["", "## Unresolved assets", ""] + ["- "+fmt(ref) for ref in report["unresolved"]]
    return "\n".join(lines)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    try:
        data = measure(args.package)
    except (ValueError, OSError, KeyError, IndexError, struct.error) as exc:
        parser.error(str(exc))
    Path("quality.json").write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                                    encoding="utf8")
    Path("quality.md").write_text(markdown(data), encoding="utf8")


if __name__ == "__main__":
    main()
