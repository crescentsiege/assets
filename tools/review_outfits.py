"""Inspect a checked channel with fixed cameras for every modular player fit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import json
import os
import sys
import tomllib

from PIL import Image

import review_a1 as viewer
from visibility import components

sys.path.append(str(viewer.ROOT / "src/chr/starter"))
from proportions import BODIES


# Clip fractions are local to the clip. The viewer samples absolute frames.
# Fix distances across all eight bodies so height differences survive comparison.
VIEWS = (
    ("Front", "idle", 0, 0, 3),
    ("Quarter", "idle", 0, 39, 5),
    ("Profile", "idle", 0, 90, 2),
    ("Back", "idle", 0, 166, 6),
    ("Step", "walk", .25, -66, 8),
    ("Run", "run", .51, 68, 4),
    ("Sit", "sitting", .5, -35, 9),
    ("Cast", "cast_release", .42, 29, 5),
)
DISTANT = (("Far", 13), ("Away", 158))
DISTANT_LABELS = {label for label, _ in DISTANT}
TARGET = (0, 1, .02)
DISTANCE = 4.93
FRAME_SIZE = (650, 650)


@lru_cache(maxsize=None)
def read(asset):
    return tomllib.loads((viewer.PACKAGE / asset).read_text())


def outfits():
    for body in BODIES.values():
        folder = viewer.PACKAGE / "chr" / body.path
        yield body, "base", (folder / "base.cschr").relative_to(viewer.PACKAGE).as_posix()
        for path in sorted(folder.glob("*/worn.cschr")):
            yield body, path.parent.name, path.relative_to(viewer.PACKAGE).as_posix()


def shots(folder, asset, distant=False):
    desc = read(asset)
    clips = {c["name"]: c for c in read(desc["clips"])["clip"]}
    for label, action, fraction, angle, pitch in VIEWS:
        clip = clips[action]
        frame = clip["start"] + round(fraction * (clip["end"] - clip["start"]))
        yield (label, folder, asset, action, frame, angle, TARGET, DISTANCE, pitch, FRAME_SIZE)
    if distant:
        for label, angle in DISTANT:
            yield (label, folder, asset, "idle", clips["idle"]["start"], angle,
                   TARGET, 14.5, 8, FRAME_SIZE)


def check_inventory():
    sets = {}
    frames = {}
    for body, name, asset in outfits():
        ref = read(f"chr/{body.path}/base.cschr")
        desc = read(asset)
        for key in ("skeleton", "timeline", "clips", "layers"):
            if desc[key] != ref[key]:
                raise ValueError(f"{asset} differs from body in {key}")
        if set(ref["parts"]) != set(desc["parts"]):
            raise ValueError(f"{asset} has inconsistent slots")
        if name in sets.setdefault(body.key, set()):
            raise ValueError(f"duplicate fit for {body.key} in {name}")
        sets[body.key].add(name)
        for label, _, _, action, frame, *camera in shots(None, asset, distant=True):
            expected = frames.setdefault(label, (action, frame, camera))
            if expected != (action, frame, camera):
                raise ValueError(f"inconsistent {label} frame or camera on {asset}")
    for body in BODIES.values():
        group = [b for b in BODIES.values() if (b.cloth >= 2) == (body.cloth >= 2)]
        expected = set.union(*(sets[b.key] for b in group))
        if sets[body.key] != expected:
            raise ValueError(f"{body.key} missing fits {sorted(expected - sets[body.key])}")
    count = sum(len(group) - 1 for group in sets.values())
    print(f"Outfit cameras checked on {len(sets)} base bodies and {count} fits at {len(frames)} views.")


def render(fits, dest, threads, distant=False):
    os.environ.setdefault("LP_NUM_THREADS", "1")
    os.environ.setdefault("RAYON_NUM_THREADS", "1")
    with ThreadPoolExecutor(max_workers=threads) as pool:
        for body, name, asset in fits:
            folder = dest / body.key
            jobs = list(shots(folder, asset, distant))
            clipped = [job[0] for job, hit in zip(jobs, pool.map(viewer.capture, jobs), strict=True) if hit]
            if clipped:
                raise ValueError(f"{asset} touched the frame edge in {clipped}")
            panels = [(label, folder / (label + ".png")) for label, *_ in jobs]
            regions = {}
            for label, path in panels:
                with Image.open(path) as frame:
                    regions[label] = components(frame)
                    if not regions[label]:
                        raise ValueError(f"empty capture for {asset} in {label}")
                    if label in DISTANT_LABELS:
                        frame.crop((225, 200, 425, 450)).save(folder / f"{label}-detail.png")
            (folder / "regions.json").write_text(json.dumps(regions, indent=2) + "\n")
            viewer.sheet(folder / "poses.jpg", f"{body.title}   /   {name}", panels, 4, (350, 350))
            print(asset, flush=True)
    if len(fits) > 1:
        for label, *_ in (VIEWS + DISTANT if distant else VIEWS):
            panels = [(body.key + " / " + name, dest / body.key / (label + ".png"))
                      for body, name, _ in fits]
            viewer.sheet(dest / (label + ".jpg"), label, panels, 4, (375, 375))
            if label in DISTANT_LABELS:
                crops = [(path.parent.name, path.with_name(label + "-detail.png")) for _, path in panels]
                viewer.sheet(dest / (label + "-detail.jpg"), f"{dest.name}   /   {label} at 14.5 m",
                             crops, 4, (212, 262))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--store", type=Path, help="checked unsigned package store")
    parser.add_argument("--channel", default="asset-check")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--body", choices=sorted(BODIES))
    parser.add_argument("--outfit", default="base", help="base or a worn set directory name")
    parser.add_argument("--distant", action="store_true", help="also inspect front and rear at 14.5 m")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    check_inventory()
    if args.check_only:
        return
    if not args.store or not args.output or args.jobs < 1:
        parser.error("provide --store, --output and a positive number of jobs")
    viewer.STORE = args.store.resolve()
    viewer.CHANNEL = args.channel
    fits = [(body, name, asset) for body, name, asset in outfits()
            if name == args.outfit and (not args.body or body.key == args.body)]
    if not fits:
        parser.error("no matching outfit for the selected body")
    render(fits, args.output / args.outfit, args.jobs, args.distant)


if __name__ == "__main__":
    main()
