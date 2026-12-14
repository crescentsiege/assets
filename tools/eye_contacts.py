"""Check rigid painted eyes against the actual triangles in the four head meshes."""
import numpy as np

from measure_quality import GLB

# Bind-space centres identify the separate lobes after the exporter has
# combined all the patches into a single primitive. The atlas seams duplicate
# vertices, so join coincident positions before finding connected components.
OTTER = ((0, .2806, .38), (.08265, .31395, .4525))
CENTRES = {
    "chalk-burrower": ((0, .28, .39), (.1127, .312, .49)),
    "lamp-gnat": ((0, .44, .19), (.068, .463, .258)),
    "wick-otter": OTTER,
    "tidecrest-otter": OTTER,
    "sillback": ((0, .671, .58), (.1881, .75075, .745)),
    "silt-heron": ((0, 1.62, .46), (.081, 1.65, .53)),
    "reedspoon": ((0, .772, .23), (.077, .788, .28)),
}


def lobes(positions, triangles):
    groups = {}
    for triangle in positions[triangles].round(6):
        keys = set(map(tuple, triangle))
        for key in list(keys):
            if key in groups:
                keys.update(groups[key])
        for key in keys:
            groups[key] = keys
    pieces = {}
    for face in triangles:
        group = groups[tuple(positions[face[0]].round(6))]
        pieces.setdefault(id(group), []).append(face)
    return [np.array(piece) for piece in pieces.values()]


def intersects(eye, head):
    """At least one eye edge must cross the interior of a cheek triangle."""
    a, b, c = head.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    start = eye.reshape(-1, 3)
    edge = np.roll(eye, -1, axis=1).reshape(-1, 3) - start
    # Intersect segments with the planes, then test all three half-spaces.
    with np.errstate(divide="ignore", invalid="ignore"):
        t = ((normal * a).sum(1) - start @ normal.T) / (edge @ normal.T)
    i, j = np.nonzero((t > 0) & (t < 1))
    point = start[i] + t[i, j, None] * edge[i]
    inside = np.ones(len(i), dtype=bool)
    for u, v in ((a, b), (b, c), (c, a)):
        inside &= (np.cross(v[j] - u[j], point - u[j]) * normal[j]).sum(1) > 0
    return inside.any()


def check_eyes(name, path):
    face, right = CENTRES[name]
    model = GLB(path)
    for level in range(4):
        mesh, = [n["mesh"] for n in model.doc["nodes"] if n.get("name") == f"lod{level}"]
        primitive, = model.doc["meshes"][mesh]["primitives"]
        pos, joints, weights = (np.array(model.array(primitive["attributes"][key]))
                                for key in ("POSITION", "JOINTS_0", "WEIGHTS_0"))
        triangles = np.array(model.array(primitive["indices"])).reshape(-1, 3)
        pieces = lobes(pos, triangles)
        centres = np.array([(pos[p].min((0, 1)) + pos[p].max((0, 1))) / 2 for p in pieces])

        def nearest(target):
            distances = np.linalg.norm(centres - target, axis=1)
            assert distances.min() < .015, (name, level, "missing lobe", target)
            return pieces[distances.argmin()]

        skull = nearest(face)
        for side in (-1, 1):
            eye = nearest(np.array(right) * (side, 1, 1))
            label = name, level, side
            # Rigid attachment to the same joint preserves the intersection in every clip.
            vertices = np.unique(np.concatenate((eye, skull)))
            assert np.all(weights[vertices, 0] == 1), label
            assert len(np.unique(joints[vertices, 0])) == 1, label
            assert intersects(pos[eye], pos[skull]), (label, "eye outside cheek")
