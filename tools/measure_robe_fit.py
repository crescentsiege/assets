"""Count where the trousers and boots cross the split robe panels.

Use this with the native views in review_outfits.py. Counts include hidden
crossings and depend on tessellation. Compare the same outfit at the same LOD.
"""
import argparse
from functools import lru_cache
import json

import numpy as np

from check_articulation import PACKAGE, read, skin_transforms
from measure_quality import GLB
from review_outfits import outfits


# The field mage cuts share a panel order, even when their budgets differ.
CUTS = {
    "leadsman", "sunplumb", "bar-reader", "sun-fulcrum", "mist-reader",
    "amber-flue", "datum-reader", "burnished-rod", "outlet-seer", "pale-vent",
    "mist-listener", "cairn-reader", "water-clerk", "ochre-well",
}
POSES = {"idle": (0,), "walk": (0, .25, .51, .75),
         "run": (0, .25, .51, .75), "sitting": (.5,)}


@lru_cache(maxsize=None)
def poses(skeleton, timeline, clips, stride=False):
    bounds = {c["name"]: c for c in read(PACKAGE/clips)["clip"]}
    frames = []
    for name in (("walk", "run") if stride else POSES):
        start, end = (bounds[name][key] for key in ("start", "end"))
        if stride:
            # Wrapped clips duplicate their first pose at the seam.
            frames.extend(range(start, end))
        else:
            frames.extend(start + round(t*(end-start)) for t in POSES[name])
    motion = GLB(PACKAGE/timeline)
    animation, = motion.doc["animations"]
    tracks = []
    for channel in animation["channels"]:
        sampler = animation["samplers"][channel["sampler"]]
        tracks.append(np.asarray(motion.array(sampler["output"]))[frames])
    return skin_transforms(GLB(PACKAGE/skeleton), animation, tracks)[:, :, :3]


def split_panels(faces):
    # surfaces.assemble writes each panel into a disjoint vertex range.
    # A row inside a panel always shares vertices with the preceding row.
    left = np.maximum.accumulate(faces.max(axis=1))
    right = np.minimum.accumulate(faces.min(axis=1)[::-1])[::-1]
    cuts = np.flatnonzero(left[:-1] < right[1:]) + 1
    leg_a, leg_b, _, flap_a, flap_b, _, _ = np.split(faces, cuts)
    return np.vstack((leg_a, leg_b)), np.vstack((flap_a, flap_b))


def crosses(edges, faces):
    """Strict edge crossings of the opposite face plane, inside its triangle."""
    normal = np.cross(faces[:, 1]-faces[:, 0], faces[:, 2]-faces[:, 0])
    delta = edges - faces[:, :1]
    depth = np.einsum("nij,nj->ni", delta, normal)
    end = np.roll(depth, 1, axis=1)
    inside = depth*end < 0
    t = np.divide(depth, depth-end, out=np.zeros_like(depth), where=inside)
    points = edges + (np.roll(edges, 1, axis=1)-edges)*t[..., None]
    for index in range(3):
        a = faces[:, index]
        b = faces[:, (index+1) % 3]
        inward = np.cross(normal, b-a)
        inside &= np.einsum("nij,nj->ni", points-a[:, None], inward) >= 0
    return inside.any(axis=1)


def intersections(legs, robe):
    """Test only triangle pairs whose boxes overlap in the same frame."""
    low, high = legs.min(axis=2), legs.max(axis=2)
    near, far = robe.min(axis=2), robe.max(axis=2)
    boxes = (low[:, :, None] < far[:, None]) & (near[:, None] < high[:, :, None])
    frame, i, j = np.where(boxes.all(axis=-1))
    a, b = legs[frame, i], robe[frame, j]
    hit = crosses(a, b) | crosses(b, a)
    return np.bincount(frame[hit], minlength=len(legs))


def triangles(path, transforms):
    model = GLB(PACKAGE/path)
    mesh, = (node["mesh"] for node in model.doc["nodes"] if node["name"] == "lod0")
    prim, = model.doc["meshes"][mesh]["primitives"]
    indices = np.asarray(model.array(prim["indices"])).reshape(-1, 3)
    xyz, joints, weights = [np.asarray(model.array(prim["attributes"][key]))
                            for key in ("POSITION", "JOINTS_0", "WEIGHTS_0")]
    rest = np.c_[xyz, np.ones(len(xyz))]
    posed = sum(np.einsum("vfrc,vc,v->fvr", transforms[joint], rest, weight)
                for joint, weight in zip(joints.T, weights.T, strict=True) if weight.max() > 0)
    return posed, indices


def measure(desc, stride=False):
    transforms = poses(desc["skeleton"], desc["timeline"], desc["clips"], stride)
    lower, indices = triangles(desc["parts"]["lower"], transforms)
    legs, robe = split_panels(indices)
    feet, boots = triangles(desc["parts"]["feet"], transforms)
    # At a deep bend the top of the boot can reach the back of the
    # skirt, even when the trousers themselves clear both panels.
    panels = lower[:, robe]
    return intersections(lower[:, legs], panels), intersections(feet[:, boots], panels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stride", action="store_true",
                        help="measure every walk and run frame except the loop endpoint")
    args = parser.parse_args()
    results, boots, lengths = {}, {}, {}
    for body, name, asset in outfits():
        if name in CUTS:
            key = f"{name}/{body.key}"
            desc = read(PACKAGE/asset)
            trouser_pairs, boot_pairs = measure(desc, args.stride)
            if args.stride:
                clips = {c["name"]: c for c in read(PACKAGE/desc["clips"])["clip"]}
                lengths[key] = {n: clips[n]["end"]-clips[n]["start"] for n in ("walk", "run")}
                assert sum(lengths[key].values()) == len(boot_pairs) == len(trouser_pairs)
            results[key] = trouser_pairs.tolist()
            boots[key] = boot_pairs.tolist()
    assert {key.split("/")[0] for key in results} == CUTS
    timing = {"frames_per_clip": lengths} if args.stride else {"fractions": POSES}
    print(json.dumps({**timing, "triangle_pairs": results, "boot_pairs": boots}, indent=2))


if __name__ == "__main__":
    main()
