"""Compare authored creature or player meshes in the native viewer at fixed cameras."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import tomllib

import numpy as np
from PIL import Image

import review_a1 as viewer
from visibility import components

# Frames are offsets in each clip. Use a profile, a forward quarter and a
# rear quarter to see the feet and the overlap between the head and trunk.
SHOTS = (("idle", 0, -84), ("run", 5, 42), ("hit", 5, 130))
CHANNEL = "creature-lods"


PLAYER_SHOTS = (("idle", 0, 32), ("run", 6, -74), ("sitting", 3, 116))


def inventory(players=False):
    if players:
        from review_outfits import outfits
        for body, style, relative in outfits():
            name = body.key.replace("_", "-") + "-" + style
            yield describe(viewer.PACKAGE / relative, name, PLAYER_SHOTS)
        return
    for path in sorted(viewer.PACKAGE.glob("npc/*/creature.cschr")):
        yield describe(path, path.parent.name, SHOTS)


def describe(path, name, shots):
    source = path.read_text()
    desc = tomllib.loads(source)
    clips = tomllib.loads((viewer.PACKAGE / desc["clips"]).read_text())
    frames = {c["name"]: c for c in clips["clip"]}
    for clip, offset, _ in shots:
        if frames[clip]["start"] + offset > frames[clip]["end"]:
            raise ValueError(f"{path} has no frame {offset} in {clip}")
    return name, source, desc, frames


def prepare(folder, characters):
    """Keep shared skeleton and motion IDs. Only the rendered part aliases change."""
    config = 'name = "crescent.review"\nversion = "0.1.0"\n'
    if any(desc["skeleton"].startswith("chr/") for _, _, desc, _ in characters):
        # Preserve the player texture encodings from the authored package.
        rules = tomllib.loads((viewer.PACKAGE / "package.toml").read_text())["textures"]
        config += "\n[textures]\n"
        for pattern, rule in rules.items():
            if pattern.startswith("chr/"):
                config += f'{json.dumps(pattern)} = {{ encode = {json.dumps(rule["encode"])} }}\n'
    (folder / "package.toml").write_text(config)
    for name, source, desc, _ in characters:
        if desc["skeleton"].startswith("chr/"):
            textures = [part.removesuffix(".part.glb") + ".png" for part in desc["parts"].values()]
        else:
            textures = [f"npc/{name}/hide.png"]
        for asset in (desc["skeleton"], desc["timeline"], desc["clips"], *textures):
            dest = folder / asset
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                shutil.copyfile(viewer.PACKAGE / asset, dest)
        for level in range(4):
            prefix = f"inspection/{name}/lod{level}"
            configured = source
            for slot, part in desc["parts"].items():
                alias = f"{prefix}/{slot}.part.glb"
                viewer.use_lod(viewer.PACKAGE / part, folder / alias, level)
                configured = configured.replace(part, alias)
            (folder / (prefix + ".cschr")).write_text(configured)


def inspection(dest, characters):
    # Keep the small inspection release between captures, separate from
    # the checked content. Invalidate it on a generator or packer change.
    store = dest / "inspection-store"
    release = store / "channels" / (CHANNEL + ".release")
    receipt = dest / "inspection.json"
    with TemporaryDirectory(dir=dest) as work:
        folder = Path(work)
        prepare(folder, characters)
        packer = shutil.which("cs-pack")
        if not packer:
            raise FileNotFoundError("cs-pack is required for the inspection release")
        digest = hashlib.file_digest
        with open(packer, "rb") as binary:
            inputs = {"cs-pack": digest(binary, "sha256").hexdigest()}
        native = Path(packer).resolve().with_name("cs-pack-native")
        if native.is_file():
            with native.open("rb") as binary:
                inputs[native.name] = digest(binary, "sha256").hexdigest()
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                with path.open("rb") as stream:
                    inputs[path.relative_to(folder).as_posix()] = digest(stream, "sha256").hexdigest()
        if receipt.exists() and release.exists():
            previous = json.loads(receipt.read_text())
            if (previous["inputs"] == inputs and
                    previous["release"] == hashlib.sha256(release.read_bytes()).hexdigest()):
                return store
        viewer.command(packer, "build", folder, "--out", store)
        viewer.command(packer, "release", "--out", store, "--realm", "crescent-dev",
                       "--channel", CHANNEL, "--number", "1", "--created", "2026-01-01T00:00:00Z",
                       "--package", "crescent.review@0.1.0")
        receipt.write_text(json.dumps(dict(inputs=inputs, release=hashlib.sha256(release.read_bytes()).hexdigest()),
                                      indent=2) + "\n")
    return store


def compare(paths):
    """Measure foreground overlap at the same screen coordinates before cropping."""
    masks, regions = [], []
    for path in paths:
        with Image.open(path) as im:
            pixels = np.asarray(im.convert("RGB"))
            masks.append(np.any(pixels != pixels[0, 0], axis=-1))
            regions.append(components(im, minimum=1))
        if not regions[-1]:
            raise ValueError(f"Empty silhouette in {path}")
    return [{"level": i, "area": int(mask.sum()), "regions": regions[i],
             "overlap": int((mask & masks[0]).sum()) / int((mask | masks[0]).sum())}
            for i, mask in enumerate(masks)]


def render(dest, name, clips, shots=SHOTS):
    panels, records = [], {}
    for clip, offset, angle in shots:
        frame = clips[clip]["start"] + offset
        folder = dest / name / clip
        for distance in (9, 12, 16):
            jobs = [(f"lod{i}", folder, f"inspection/{name}/lod{i}.cschr", clip, frame, angle,
                     (0, .75, .01), distance, 5, (512, 512)) for i in range(4)]
            if not any(viewer.capture(job) for job in jobs):
                break
        else:
            raise ValueError(f"Clipped frame for {name} in {clip}")
        paths = [folder / (job[0] + ".png") for job in jobs]
        levels = compare(paths)
        records[clip] = dict(frame=frame, distance=distance, levels=levels)
        # A shared crop preserves the relative sizes of all four silhouettes.
        boxes = []
        for path in paths:
            with Image.open(path) as im:
                boxes.extend(components(im, minimum=1))
        bounds = (max(0, min(b[1] for b in boxes) - 3), max(0, min(b[2] for b in boxes) - 3),
                  min(512, max(b[3] for b in boxes) + 4), min(512, max(b[4] for b in boxes) + 4))
        for level, path in zip(levels, paths):
            with Image.open(path) as im:
                tile = path.with_suffix(".crop.png")
                im.crop(bounds).save(tile)
            panels.append((f"{clip} / LOD {level['level']} / {level['overlap']:.1%}", tile))
    viewer.sheet(dest / name / "levels.jpg", name, panels, 4, (310, 266))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--build-lock", type=Path,
                        default=viewer.ROOT / "out/standing/build.lock")
    parser.add_argument("--players", action="store_true",
                        help="inspect body and outfit combinations, for example solar-beast-m-base")
    parser.add_argument("names", nargs="*", help="creature folders or player fits, default all")
    args = parser.parse_args()
    characters = list(inventory(args.players))
    missing = set(args.names) - {c[0] for c in characters}
    if missing or not characters:
        parser.error(f"Check character names and package contents {sorted(missing)}")
    if args.players and args.names:
        characters = [entry for entry in characters if entry[0] in args.names]
    dest = args.output.resolve()
    if dest == viewer.PACKAGE or viewer.PACKAGE in dest.parents:
        parser.error("Use an output directory outside the authored package")
    dest.mkdir(exist_ok=True, parents=True)
    os.environ.setdefault("LP_NUM_THREADS", "1")
    os.environ.setdefault("RAYON_NUM_THREADS", "1")
    args.build_lock.parent.mkdir(parents=True, exist_ok=True)
    with args.build_lock.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        viewer.STORE = inspection(dest, characters)
    viewer.CHANNEL = CHANNEL
    reports = {}
    for name, _, _, clips in characters:
        if not args.names or name in args.names:
            reports[name] = render(dest, name, clips, PLAYER_SHOTS if args.players else SHOTS)
            print(name, flush=True)
    (dest / "silhouettes.json").write_text(json.dumps(reports, indent=2) + "\n")


if __name__ == "__main__":
    main()
