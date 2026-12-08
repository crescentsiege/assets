"""Check the travel routes against the terrain and the placed GLB collision meshes."""

from pathlib import Path
import json
import math
import struct
import sys
import tomllib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "package"
sys.path.insert(0, str(ROOT / "src/reach"))
from landscape import ground, ROAD, TRAIL


def collision_mesh(path):
    raw = path.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + size])

    def accessor(index, width):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        return np.frombuffer(
            raw,
            dtype=dtype,
            count=a["count"] * width,
            offset=28 + size + view.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape(-1, width)

    root = doc["nodes"][doc["scenes"][doc["scene"]]["nodes"][0]]
    node = root["extensions"]["CS_shape"].get("collision")
    if node is None:
        return []
    mesh = doc["meshes"][doc["nodes"][node]["mesh"]]
    return np.concatenate(
        [
            accessor(p["attributes"]["POSITION"], 3)[
                accessor(p["indices"], 1).reshape(-1, 3)
            ]
            for p in mesh["primitives"]
        ]
    )


def crossings(origin, delta, tris):
    edge1, edge2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    h = np.cross(delta, edge2)
    det = np.sum(edge1 * h, axis=1)
    inv = np.divide(1.0, det, out=np.zeros_like(det), where=np.abs(det) > 1e-8)
    s = origin - tris[:, 0]
    u = np.sum(s * h, axis=1) * inv
    q = np.cross(s, edge1)
    v = np.sum(delta * q, axis=1) * inv
    t = np.sum(edge2 * q, axis=1) * inv
    return np.any((inv != 0) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1))


def main():
    scene = tomllib.loads((PACKAGE / "zones/reach.zone.toml").read_text())
    cached = {}
    instances = []
    for obj in scene["objects"]:
        name = obj["shape"]
        if name not in cached:
            cached[name] = collision_mesh(PACKAGE / name)
        if not len(cached[name]):
            continue
        p = cached[name] * obj.get("scale", [1,1,1])
        _, qy, _, qw = obj["rotation"]
        c, s = 1 - 2 * qy * qy, 2 * qy * qw
        transform = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        tris = p @ transform + obj["position"]
        instances.append((name, tris, tris.min(axis=(0, 1)), tris.max(axis=(0, 1))))
    problems = set()
    for label, path in (("road", ROAD), ("forest trail", TRAIL)):
        peak = distance = 0.0
        for start, end in zip(path, path[1:]):
            a, b = np.array(start), np.array(end)
            length = np.linalg.norm(b - a)
            distance += length
            normal = np.array([a[1] - b[1], b[0] - a[0]]) / length
            for lateral in (-0.35, 0, 0.35):
                xz = np.linspace(a, b, math.ceil(length / 0.50) + 1) + lateral * normal
                floor = np.array([ground(x, z) for x, z in xz])
                peak = max(
                    peak,
                    np.max(
                        np.rad2deg(
                            np.arctan(np.abs(np.diff(floor)) / (length / (len(xz) - 1)))
                        )
                    ),
                )
                for height in (0.32, 1.0, 1.65):
                    xyz = np.column_stack((xz[:, 0], floor + height, xz[:, 1]))
                    for name, tris, low, high in instances:
                        if np.any(xyz.max(axis=0) < low) or np.any(
                            xyz.min(axis=0) > high
                        ):
                            continue
                        for p, q in zip(xyz, xyz[1:]):
                            if (
                                np.all(np.maximum(p, q) >= low)
                                and np.all(np.minimum(p, q) <= high)
                                and crossings(p, q - p, tris)
                            ):
                                problems.add(
                                    f"{label}: {name} at ({round(p[0])}, {round(p[2])})"
                                )
        print(f"{label}: {distance:.1f} m, maximum sampled grade {peak:.1f} degrees")
        if peak > 35:
            problems.add(label + ": grade exceeds walking target")
    if problems:
        raise ValueError("\n".join(sorted(problems)))
    print(
        f"{len(scene['objects'])} placements, both travel routes clear in the 0.70 m sampled corridor."
    )


if __name__ == "__main__":
    main()
