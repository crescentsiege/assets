"""Deterministic GLB and PNG writers for the repository's procedural sources."""
from functools import lru_cache
import json
from math import cos, pi, sin, sqrt
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "package"


@lru_cache(maxsize=None)
def lod_thresholds(skeleton, scale=1.0):
    """CHR-051 at 65 degrees: use CHR-002 bounds from the exported inverse binds."""
    import numpy as np

    raw = (PACKAGE / skeleton).read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20 + size])
    skin = doc["skins"][0]
    accessor = doc["accessors"][skin["inverseBindMatrices"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    offset = 28 + size + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    matrices = np.ndarray((accessor["count"], 4, 4), dtype="<f4", buffer=raw,
                          offset=offset, strides=(view.get("byteStride", 64), 4, 16))
    joints = np.linalg.inv(matrices)[:, :3, 3]
    extents = np.ptp(joints, axis=0)
    extents[extents < 0.5] += 0.5
    radius = float(np.linalg.norm(extents)) / 2
    return [[round(1.134 * distance / (scale * radius), 5) for distance in (20, 38, 68, 115)]]


class Glb:
    def __init__(self):
        self.bytes = bytearray()
        self.doc = {"asset": {"version": "2.0", "generator": "Crescent Siege asset tools"}}

    def accessor(self, rows, kind, component=5126, bounds=False):
        rows = list(rows)
        self.bytes.extend(bytes(-len(self.bytes) % 4))
        offset = len(self.bytes)
        code = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[component]
        for row in rows:
            self.bytes.extend(struct.pack("<" + code * len(row), *row))
        views = self.doc.setdefault("bufferViews", [])
        view = len(views)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(self.bytes) - offset})
        accessors = self.doc.setdefault("accessors", [])
        data = {"bufferView": view, "componentType": component, "count": len(rows), "type": kind}
        if bounds:
            data.update(min=[min(column) for column in zip(*rows)],
                        max=[max(column) for column in zip(*rows)])
        accessors.append(data)
        return len(accessors) - 1

    def write(self, path):
        if self.bytes:
            self.doc["buffers"] = [{"byteLength": len(self.bytes)}]
        metadata = json.dumps(self.doc, separators=(",", ":")).encode()
        metadata += b" " * (-len(metadata) % 4)
        body = struct.pack("<I4s", len(metadata), b"JSON") + metadata
        if self.bytes:
            self.bytes.extend(bytes(-len(self.bytes) % 4))
            body += struct.pack("<I4s", len(self.bytes), b"BIN\0") + self.bytes
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, len(body) + 12) + body)


class Mesh:
    def __init__(self):
        self.positions = []
        self.normals = []
        self.uv = []
        self.joints = []
        self.weights = []
        self.indices = []

    def vertex(self, position, normal, uv, joint=(0, 0), weight=0):
        self.positions.append(position)
        self.normals.append(normal)
        self.uv.append(uv)
        if len(joint) == 3:
            # A draped panel can span two moving joints and their parent.
            assert len(weight) == 3 and min(weight) >= 0 and abs(sum(weight)-1) < 1e-6
            self.joints.append((*joint, 0))
            self.weights.append((*weight, 0))
        else:
            self.joints.append((*joint, 0, 0))
            self.weights.append((1 - weight, weight, 0, 0))
        return len(self.positions) - 1

    def primitive(self, glb, skinned=False, collision=False):
        attributes = {"POSITION": glb.accessor(self.positions, "VEC3", bounds=True)}
        if not collision:
            attributes.update(NORMAL=glb.accessor(self.normals, "VEC3"),
                              TEXCOORD_0=glb.accessor(self.uv, "VEC2"))
        if skinned:
            attributes.update(JOINTS_0=glb.accessor(self.joints, "VEC4", 5121),
                              WEIGHTS_0=glb.accessor(self.weights, "VEC4"))
        data = {"attributes": attributes, "indices": glb.accessor(
            ((index,) for index in self.indices), "SCALAR", 5123,
        )}
        if collision:
            data["extensions"] = {"CS_collision": {"kind": "solid"}}
        else:
            data["material"] = 0
        return data

    def rings(self, rows, sides, band=(0, 1), skin=None):
        """Loft elliptical (y, x, z, x-radius, z-radius) sections."""
        first = len(self.positions)
        for number, (y, x, z, rx, rz) in enumerate(rows):
            fraction = number / (len(rows) - 1)
            u0, u1 = band
            joints, weight = skin(y) if skin else ((0, 0), 0)
            for side in range(sides + 1):
                angle = -pi + 2 * pi * side / sides
                sx, sz = sin(angle), cos(angle)
                nx, nz = sx / rx, sz / rz
                length = sqrt(nx * nx + nz * nz)
                self.vertex((x + rx * sx, y, z + rz * sz), (nx / length, 0, nz / length),
                            (u0 + (u1 - u0) * side / sides, 1 - fraction), joints, weight)
        for row in range(len(rows) - 1):
            for side in range(sides):
                a = first + row * (sides + 1) + side
                b = a + sides + 1
                self.indices.extend((a, a + 1, b + 1, a, b + 1, b))
        for is_top in (False, True):
            row = len(rows) - 1 if is_top else 0
            y, x, z, _, _ = rows[row]
            joints, weight = skin(y) if skin else ((0, 0), 0)
            centre = self.vertex((x, y, z), (0, 1 if is_top else -1, 0),
                                 (sum(band) / 2, 0 if is_top else 1), joints, weight)
            for side in range(sides):
                a = first + row * (sides + 1) + side
                self.indices.extend((centre, a, a + 1) if is_top else (centre, a + 1, a))


def material(glb, texture):
    glb.doc.setdefault("extensionsUsed", []).append("CS_material")
    glb.doc["materials"] = [{"extensions": {"CS_material": {
        "texture": texture, "colour_op": "texture",
    }}}]


def png(path, width, height, pixel):
    """Write an RGB PNG from a pixel sampler."""
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            rows.extend(max(0, min(255, round(channel))) for channel in pixel(x, y))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes.fromhex("89504e470d0a1a0a")
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
