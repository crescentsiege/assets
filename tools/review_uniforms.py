"""Compare field uniforms by class at the two distant outfit cameras."""
import argparse
from itertools import combinations
import json
import math
from pathlib import Path
from statistics import median

import numpy as np
from PIL import Image

import review_outfits as fits
from review_a1 import ROOT


def rows(table):
    return fits.read(ROOT / "src/tables" / f"{table}.toml")["row"]


def field_sets():
    # Two class IDs identify matching careers on the two sides. Skip
    # starter clothes and the common work uniform issued to every class.
    items = {row["model"]: row for row in rows("items")
             if row["category"] == "armour" and len(row.get("classes", [])) == 2}
    parts = {row["part"]: items[row["model"]] for row in rows("item_looks")
             if "part" in row and row["model"] in items}
    groups = {}
    for body, name, asset in fits.outfits():
        desc = fits.read(asset)
        top, bottom = (parts.get(desc["parts"][slot]) for slot in ("upper", "lower"))
        if top is None and bottom is None:
            continue
        if not top or not bottom or any(top[k] != bottom[k] for k in ("level_min", "classes", "races")):
            raise ValueError(f"{asset} has inconsistent field pieces")
        group = groups.setdefault((body.key, top["level_min"]), {})
        role = tuple(top["classes"])
        if role in group:
            raise ValueError(f"duplicate class {role} on {asset}")
        group[role] = (name, asset)
    if not groups:
        raise ValueError("no class clothing found")
    for key, group in groups.items():
        if sorted(i for pair in group for i in pair) != list(range(1, 9)):
            raise ValueError(f"incomplete class coverage at {key}")
    return groups


def difference(a, b):
    """Separate the visible outline from colour differences inside both outfits."""
    if a.shape != b.shape or not np.array_equal(a[0, 0], b[0, 0]):
        raise ValueError("inconsistent viewport or background")
    first, second = (np.any(image != image[0, 0], axis=-1) for image in (a, b))
    union, shared = first | second, first & second
    if not shared.any():
        raise ValueError("missing or non-overlapping silhouettes")
    changed = np.max(abs(a.astype(int)-b.astype(int)), axis=-1) > 24
    return {"outline_pct": 100*np.count_nonzero(first ^ second)/np.count_nonzero(union),
            "colour_pct": 100*np.count_nonzero(shared & changed)/np.count_nonzero(shared)}


def frame(folder, name, body, asset, label):
    path = folder/name/body
    camera = fits.read(path/f"{label}.toml")
    if camera["asset"] != asset or camera["clip"] != "idle":
        raise ValueError(f"{path} has unexpected subject or pose")
    expected = next(job for job in fits.shots(path, asset, distant=True) if job[0] == label)
    _, _, _, _, frame, angle, target, distance, pitch, _ = expected
    az, el = math.radians(angle), math.radians(pitch)
    direction = [math.sin(az)*math.cos(el), math.sin(el), math.cos(az)*math.cos(el)]
    position = np.asarray(target) + distance*np.asarray(direction)
    lens = camera["camera"]
    if (camera["frame"] != frame or not np.allclose(lens["position"], position)
            or not np.allclose(lens["look_at"], target) or lens["vertical_fov_deg"] != 29):
        raise ValueError(f"{path} is not at the {label} camera and frame")
    with Image.open(path/f"{label}.png") as image:
        if image.size != fits.FRAME_SIZE:
            raise ValueError(f"{path} has unexpected frame size")
        return camera, np.asarray(image.convert("RGB"))


def compare(group, folder, body, label):
    shots = {}
    reference = None
    for name, asset in group.values():
        settings, shots[name] = frame(folder, name, body, asset, label)
        settings = {k: v for k, v in settings.items() if k != "asset"}
        if reference is not None and reference != settings:
            raise ValueError(f"{label} camera or frame changed on {body}")
        reference = settings
    return [{"first": a, "second": b, **difference(shots[a], shots[b])}
            for a, b in combinations(sorted(shots), 2)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, help="root of review_outfits.py --distant results")
    parser.add_argument("--level", type=int, help="minimum level of the selected outfits")
    parser.add_argument("--body", choices=sorted(fits.BODIES))
    parser.add_argument("--output", type=Path, help="save full pair measurements as JSON")
    args = parser.parse_args()
    groups = {k:g for k, g in field_sets().items() if args.body in (None, k[0]) and args.level in (None, k[1])}
    if not groups or (args.output and not args.frames):
        parser.error("select existing field outfits and provide --frames for JSON output")
    print(f"Checked {len(groups)} sets of four classes.")
    results = []
    if not args.frames:
        return
    for (body, level), group in sorted(groups.items()):
        for label, _ in fits.DISTANT:
            pairs = compare(group, args.frames.resolve(), body, label)
            results.extend(dict(body=body, level=level, view=label, **pair) for pair in pairs)
    print(f"{len(results)} matched pairs. Median outline difference "
          f"{median(p['outline_pct'] for p in results):.2f}%, "
          f"median colour difference {median(p['colour_pct'] for p in results):.2f}%.")
    if args.output:
        args.output.write_text(json.dumps(results, indent=2, sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
