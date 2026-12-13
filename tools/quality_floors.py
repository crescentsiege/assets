"""Compare measured content to the outdoor and creature production floors."""
from pathlib import Path

from measure_quality import GLB, Package, characters, zones


def failures(rows, models, policy, strict=False):
    # Exceptions belong to specific existing assets, never to a whole zone type
    # or rig family. A migrated asset must lose its entry in the same change.
    pending = policy["pending_shapes"]
    sparse = policy["pending_wild"]
    rigs = policy["pending_rigs"]
    scenes = {r["asset"]: r for r in rows}
    creatures = {m["asset"]: m for m in models
                 if m["kind"] == "monster" or m["asset"].endswith("/creature.cschr")}
    for stale in sorted((set(pending) | set(sparse)) - scenes.keys() | (rigs.keys() - creatures.keys())):
        yield f"{stale}: obsolete quality allowance"
    for asset, row in scenes.items():
        count, reuse, density = (row[k] for k in ("distinct_models", "reuse_ratio", "wild_objects_per_km2"))
        minimum, maximum = policy["min_shapes"], policy["max_reuse"]
        if asset in pending and not strict:
            if count >= minimum and reuse <= maximum:
                yield f"{asset}: retire pending_shapes allowance"
            minimum, maximum = pending[asset]
        if count < minimum or reuse > maximum:
            yield f"{asset}: {count} shapes, reuse {reuse:.5f}, need >= {minimum} and <= {maximum}"
        if asset not in policy["non_fields"]:
            floor = policy["min_wild_per_km2"]
            if asset in sparse and not strict:
                if density >= floor:
                    yield f"{asset}: retire pending_wild allowance"
                floor = sparse[asset]
            if density < floor:
                yield f"{asset}: {density:.5f} wild objects/km², need >= {floor}"
    for asset, row in creatures.items():
        counts = dict(bones=row["bones"], clips=row["clips"],
                      parts=sum(not part.startswith("plug.") for part in row["parts"]))
        counts.update({key: row["role_variants"].get(key, 0) for key in policy["roles"]})
        limits = dict(policy["creature"], **policy["roles"])
        if asset in rigs and not strict:
            if all(counts[k] >= n for k, n in limits.items()):
                yield f"{asset}: retire pending_rigs allowance"
            limits.update(bones=rigs[asset], parts=1, clips=8, idle=1, stun=0)
        for key, floor in limits.items():
            if counts[key] < floor:
                yield f"{asset}: {key} {counts[key]}, need >= {floor}"


def visible_points(path):
    """Ignore textures, vertex order, UV seams, and non-rendered collision shells."""
    glb = GLB(path)
    points = set()
    for mesh in glb.doc["meshes"]:
        for prim in mesh["primitives"]:
            if "CS_collision" not in prim.get("extensions", {}):
                positions = glb.array(prim["attributes"]["POSITION"])
                points.update(positions[i] for i, in glb.array(prim["indices"]))
    return frozenset(points)


def check_quality(package: Path, policy, strict):
    source = Package(package)
    models, _ = characters(source)
    rows = zones(source)
    problems = list(failures(rows, models, policy, strict))
    # The cross-package report counts model IDs. For our own completed zones
    # separately check that swapping an atlas cannot satisfy the shape floor.
    cache = {}
    for asset in sorted({r["asset"] for r in rows} - policy["pending_shapes"].keys()):
        objects = source.landscape(asset, "zone")["objects"]
        models_used = {o["shape"] for o in objects}
        for ref in models_used - cache.keys():
            cache[ref] = visible_points(source.files[ref])
        unique = len({cache[ref] for ref in models_used})
        if unique < policy["min_shapes"] or len(objects) > unique * policy["max_reuse"]:
            problems.append(f"{asset}: only {unique} distinct render meshes for {len(objects)} placements")
        print(f"{asset}: {unique} distinct render meshes across {len(models_used)} model IDs.")
    if problems:
        raise ValueError("\n".join(problems))
    print(f"Quality floors checked across {len(rows)} zone rows and {len(models)} character descriptors.")
