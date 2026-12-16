#!/usr/bin/env python3
"""Check Crescent Siege source budgets and optionally validate with cs-pack."""
import argparse
from collections import defaultdict
from itertools import product
import json
from fnmatch import fnmatchcase
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import tomllib
import wave

from check_provenance import ROOT, licence_allowed, relative_path, require

PACKAGE = ROOT / "package"
SLOTS = {"upper", "lower", "head", "hands", "feet"}
NPC_LIMITS = {"small": (300, 800), "medium": (800, 1800), "large": (1800, 3000)}
AUDIO_DEFAULTS = {"sound_bitrate": 32, "music_bitrate": 64, "encode_flac": False}


def load_toml(path):
    return tomllib.loads(path.read_text())


def source(path):
    canonical = relative_path(path)
    full = PACKAGE / canonical
    require(full.is_file() and full.resolve().is_relative_to(PACKAGE), f"missing source {path}")
    return full


def glb(path):
    with source(path).open("rb") as file:
        magic, version, length = struct.unpack("<4sII", file.read(12))
        size, kind = struct.unpack("<I4s", file.read(8))
        require(magic == b"glTF" and version == 2 and kind == b"JSON"
                and length == file.seek(0, 2) and 20 < 20 + size <= length,
                "invalid GLB header")
        file.seek(20)
        document = json.loads(file.read(size))
    # Props and character parts can share textures across generator directories.
    for material in document.get("materials", []):
        shader = material.get("extensions", {}).get("CS_material", {})
        for texture in texture_refs(shader):
            require(texture.endswith(".ktx2"), f"{path}: invalid texture ID {texture}")
            source(str(Path(texture).with_suffix(".png")))
    return document


def triangle_count(document, primitive):
    require(primitive.get("mode", 4) == 4, "expected triangle-list primitive")
    accessor = primitive.get("indices", primitive["attributes"]["POSITION"])
    count = document["accessors"][accessor]["count"]
    require(type(count) is int and count >= 0 and count % 3 == 0,
            "invalid triangle-list accessor count")
    return count // 3


def primitives(document, mesh):
    return document["meshes"][mesh]["primitives"]


def render_primitives(document):
    return [
        primitive for mesh in document["meshes"] for primitive in mesh["primitives"]
        if "CS_collision" not in primitive.get("extensions", {})
    ]


def texture_refs(material):
    if "texture" in material:
        yield material["texture"]
    if "texture2" in material:
        yield material["texture2"]
    yield from material.get("texture_frames", [])


def png_size(path):
    require(path.endswith(".png"), "expected a PNG source path")
    with source(path).open("rb") as file:
        magic, length, chunk, width, height = struct.unpack(">8sI4sII", file.read(24))
    require(magic == b"\x89PNG\r\n\x1a\n" and length == 13 and chunk == b"IHDR"
            and width > 0 and height > 0, "invalid PNG header")
    return width, height


def check_material(material, low, high):
    textures = set(texture_refs(material))
    require(textures, "expected a colour texture")
    for texture in textures:
        require(texture.endswith(".ktx2"), f"expected a texture asset ID, got {texture}")
        dimensions = png_size(str(Path(texture).with_suffix(".png")))
        require(dimensions[0] == dimensions[1] and low <= dimensions[0] <= high,
                f"{texture}: expected a square {low}–{high} px texture, got {dimensions}")


def part_triangles(part, player):
    document = glb(part)
    lods = {}
    for node in document["nodes"]:
        if node.get("name") in {"lod0", "lod1", "lod2", "lod3"} and "mesh" in node:
            lod = int(node["name"][-1])
            require(lod not in lods, f"{part}: duplicate {node['name']}")
            lods[lod] = primitives(document, node["mesh"])
    counts = [0] * 4
    for lod, items in lods.items():
        counts[lod] = sum(triangle_count(document, item) for item in items)
        if player:
            for item in items:
                material = document["materials"][item["material"]]["extensions"]["CS_material"]
                check_material(material, 256, 512)
    require(lods.get(0), f"{part}: missing LOD 0 geometry")
    return counts


def character(path, npc_sizes, covered, part_counts=None):
    entry = load_toml(source(path))
    player = path.startswith("chr/")
    if player:
        require(len(Path(path).parts) >= 3, "expected chr/<body>/ character descriptor")
        minimum, maximum = 1500, 3000
    else:
        size = npc_sizes.get(path)
        require(size in NPC_LIMITS, "declare this NPC as small, medium or large in tools/budgets.toml")
        minimum, maximum = NPC_LIMITS[size]
    source(entry["timeline"])
    source(entry["clips"])
    skeleton = entry["skeleton"]
    covered.add(skeleton)
    document = glb(skeleton)
    skins = document["skins"]
    require(len(skins) == 1 and skins[0]["joints"], "expected one nonempty skeleton skin")
    joints = len(skins[0]["joints"])
    if player:
        require(joints <= 64, f"{joints} joints exceed the limit of 64")
        ranges = []
        joint_names = {document["nodes"][node].get("name"): index
                       for index, node in enumerate(skins[0]["joints"])}
        for layer in ("upper", "lower"):
            bounds = entry["layers"][layer]
            start, end = (joint_names[value] if isinstance(value, str) else value
                          for value in (bounds["first"], bounds["last"]))
            require(type(start) is int and type(end) is int and 0 <= start <= end < joints,
                    f"invalid {layer} joint range")
            ranges.append(set(range(start, end + 1)))
        require(not ranges[0] & ranges[1], "upper and lower joint ranges overlap")
        slots = set(entry["parts"])
        require(slots in (SLOTS | {"hair"}, SLOTS | {"helmet"}),
                "expected upper, lower, head, hands, feet, and hair or helmet slots")
    if pick := entry.get("collision"):
        document = glb(pick)
        lod0, = [node for node in document["nodes"] if node.get("name") == "lod0"]
        require(all("JOINTS_0" in item["attributes"] and triangle_count(document, item) > 0
                    for item in primitives(document, lod0["mesh"])), f"{pick}: empty or unskinned pick mesh")
        covered.add(pick)
    totals = [0] * 4
    for part in entry["parts"].values():
        covered.add(part)
        counts = part_triangles(part, player)
        totals = [a+b for a,b in zip(totals, counts, strict=True)]
        if player and part_counts is not None:
            part_counts[part] = tuple(counts)
    check_totals(totals, minimum, maximum)


def check_totals(totals, minimum, maximum):
    require(minimum <= totals[0] <= maximum,
            f"LOD 0 has {totals[0]} triangles, expected {minimum}–{maximum}")
    for lod, target in enumerate((0.60, 0.30, 0.12), start=1):
        require(abs(totals[lod] / totals[0] - target) <= 0.100000001,
                f"LOD {lod} has {totals[lod]} triangles, expected about {target:.0%} of LOD 0")


def outfit_pairs(items, looks, defaults):
    """Each class can independently leave either clothing slot unequipped."""
    by_body = {(r["model"], r["body"]): r["part"] for r in looks if "part" in r}
    choices = defaultdict(set)
    for item in items:
        if item.get("slots") not in ([2], [3]):
            continue
        slot, = item["slots"]
        for body in item.get("races", range(1, 9)):
            asset = by_body.get((item.get("model"), body))
            if asset is None:
                continue
            for calling in item.get("classes", range(1, 5)):
                choices[body, calling, slot].add(asset)
    pairs = set()
    for body, parts in defaults.items():
        for calling in range(1, 5):
            uppers = choices[body, calling, 2] | {parts["upper"]}
            lowers = choices[body, calling, 3] | {parts["lower"]}
            pairs.update((body, upper, lower) for upper, lower in product(uppers, lowers))
    return sorted(pairs)


def appearance_parts(defaults, part_counts, covered):
    """Expand the active face and hair patterns before checking equipment."""
    races = load_toml(source("tables/races.toml"))["row"]
    looks = {r["id"]: r for r in load_toml(source("tables/looks.toml"))["row"]}
    choices = {}
    for race in races:
        look = looks[race["looks"]]
        body = look["body"]
        alternatives = []
        for field, slot in (("face", "head"), ("hair", "hair")):
            pattern = look.get(field + "_pattern")
            if not pattern:
                alternatives.append([defaults[body][slot]])
                continue
            count = race[field + "_count"]
            require(pattern.count("{nn}") == 1 and 1 <= count <= 100, f"Invalid {field} options")
            parts = [pattern.replace("{nn}", f"{i:02d}") for i in range(count)]
            for part in parts:
                part_counts[part] = tuple(part_triangles(part, True))
                covered.add(part)
            alternatives.append(parts)
        choices[body] = list(product(*alternatives))
    return choices


def check_outfit_budgets(part_counts, covered):
    items = load_toml(source("tables/items.toml"))["row"]
    looks = load_toml(source("tables/item_looks.toml"))["row"]
    folders = {}
    for row in looks:
        if "part" in row:
            folder = Path(row["part"]).parent.parent
            require(folders.setdefault(row["body"], folder) == folder, "conflicting outfit body paths")
    defaults = {body: load_toml(source((folder / "base.cschr").as_posix()))["parts"]
                for body, folder in folders.items()}
    pairs = outfit_pairs(items, looks, defaults)
    choices = appearance_parts(defaults, part_counts, covered)
    combinations = 0
    for body, upper, lower in pairs:
        for head, hair in choices[body]:
            parts = dict(defaults[body], upper=upper, lower=lower, head=head, hair=hair)
            counts = [part_counts[part] for part in parts.values()]
            try:
                check_totals([sum(level) for level in zip(*counts, strict=True)], 1500, 3000)
            except ValueError as error:
                raise ValueError(f"{upper} with {lower}, {head} and {hair}: {error}") from error
            combinations += 1
    print(f"ART-001: {len(pairs)} compatible outfit combinations checked at four mesh levels."
          f" {combinations} fits including face and hair choices.")


def rigid(path, covered, descriptor=None):
    plug = descriptor is not None
    covered.add(path)
    document = glb(path)
    items = render_primitives(document)
    counts = [triangle_count(document, item) for item in items]
    limit = 400 if plug else 3000
    require(50 <= sum(counts) <= limit, f"{sum(counts)} triangles, expected 50–{limit}")
    if plug:
        data = load_toml(source(descriptor))
        check_material(data["material"], 128, 256)
        if descriptor.startswith("item/melee/") or "trail" in data:
            require({"steps", "point_a", "point_b", "colour"} <= data.get("trail", {}).keys()
                    and data["trail"]["steps"] > 0, "missing or incomplete melee trail")
        return
    if sum(counts) > 300:
        require(all("CS_progressive_mesh" in item.get("extensions", {}) for item in items),
                "props over 300 triangles require progressive geometry")
    if path.startswith("obj/blocking/"):
        nodes = document["nodes"]
        scene = document["scenes"][document.get("scene", 0)]
        collision = [
            shape["collision"] for index in scene["nodes"]
            if "collision" in (shape := nodes[index].get("extensions", {}).get("CS_shape", {}))
        ]
        require(any(
            item.get("extensions", {}).get("CS_collision", {}).get("kind") == "solid"
            and triangle_count(document, item) > 0
            for index in collision for item in primitives(document, nodes[index]["mesh"])
        ), "blocking prop requires a referenced solid collision mesh")


def texture(path, settings):
    width, height = png_size(path)
    if path.startswith("terrain/data/"):
        return
    encode, mips = "basis-etc1s", True
    for pattern, values in settings.items():
        if fnmatchcase(path, pattern):
            encode = values.get("encode", "basis-etc1s")
            mips = values.get("mips", True)
    if mips:
        require(not (width & (width - 1) or height & (height - 1)),
                "mipmapped textures require power-of-two dimensions")
    if path.startswith("terrain/"):
        require((width, height) == (256, 256), "terrain tiles must be 256×256")
        require(encode == "basis-etc1s", "terrain tiles require basis-etc1s")
    if path.startswith("ui/icons/"):
        require((width, height) == (32, 32), "icons must be 32×32")
    if path.startswith("ui/") and encode == "rgba8":
        require(mips is False, "pixel-exact UI requires no mips")
    else:
        require(encode in {"basis-etc1s", "basis-uastc"}, "colour textures require a Basis encoding")


def sampler_loop(full):
    with full.open("rb") as file:
        magic, size, kind = struct.unpack("<4sI4s", file.read(12))
        end = size + 8
        require(magic == b"RIFF" and kind == b"WAVE" and end == full.stat().st_size,
                "invalid RIFF/WAVE size or signature")
        loop = None
        saw_sampler = False
        while file.tell() < end:
            chunk, length = struct.unpack("<4sI", file.read(8))
            next_chunk = file.tell() + length + length % 2
            require(next_chunk <= end, "truncated RIFF chunk")
            if chunk == b"smpl":
                require(not saw_sampler and length >= 36, "duplicate or truncated smpl chunk")
                saw_sampler = True
                fields = struct.unpack("<9I", file.read(36))
                count, sampler_bytes = fields[-2:]
                require(36 + count * 24 + sampler_bytes <= length, "truncated smpl loop records")
                if count:
                    _, mode, start, last, _, _ = struct.unpack("<6I", file.read(24))
                    require(mode == 0, "first smpl loop must be forward (type 0)")
                    loop = start, last + 1
            file.seek(next_chunk)
        return loop


def check_seam(file, loop):
    start, end = loop
    require(0 <= start < end <= file.getnframes(), "smpl loop lies outside the WAV samples")
    if end - start == 1:
        return
    width = file.getsampwidth()

    def samples(position):
        file.setpos(position)
        data = file.readframes(2)
        return [int.from_bytes(data[i:i + width], "little", signed=width > 1)
                for i in range(0, len(data), width)]

    beginning = samples(start)
    ending = samples(end - 2)
    channels = file.getnchannels()
    # Allow the normal local sample slope and a small quantization floor.
    floor = max(1, (1 << (width * 8 - 1)) // 1000)
    for channel in range(channels):
        first, second = beginning[channel], beginning[channel + channels]
        penultimate, last = ending[channel], ending[channel + channels]
        allowed = floor
        if end - start > 2:
            allowed = max(allowed, abs(second - first), abs(last - penultimate))
        require(abs(last - first) <= allowed,
                f"audible discontinuity at smpl loop seam in channel {channel + 1}")


def audio(path):
    full = source(path)
    require(full.stat().st_size <= 64 * 1024 * 1024, "WAV exceeds 64 MiB")
    loop = sampler_loop(full)
    with wave.open(str(full), "rb") as file:
        channels = 2 if path.startswith(("music/", "sound/ambience/")) else 1
        require(file.getframerate() == 48000 and file.getnchannels() == channels,
                f"expected {channels}-channel 48 kHz WAV")
        frames = file.getnframes()
        require(0 < frames <= 1800 * 48000, "WAV duration must be within 30 minutes")
        require(len(file.readframes(frames)) == frames * channels * file.getsampwidth(),
                "truncated WAV samples")
        if loop is not None:
            check_seam(file, loop)


def audio_settings(settings):
    require(isinstance(settings, dict), "[audio] must be a table")
    for key, value in settings.items():
        require(key in AUDIO_DEFAULTS, f"unknown [audio] key {key}")
        default = AUDIO_DEFAULTS[key]
        if key == "encode_flac":
            require(type(value) is bool, "encode_flac must be a boolean")
        else:
            require(type(value) is int and 6 <= value <= 256, f"{key} must be between 6 and 256")
        require(value == default, f"ART-008 requires the default {key} = {default!r}")


def font(path):
    full = source(path)
    for manifest in [full.parent / "provenance.toml", *(
        parent / "provenance.toml" for parent in full.parent.parents if parent.is_relative_to(PACKAGE)
    )]:
        if manifest.is_file():
            for entry in load_toml(manifest)["file"]:
                if fnmatchcase(full.relative_to(manifest.parent).as_posix(), entry["path"]):
                    require(licence_allowed(entry["licence"],full), "font licence violates the repository allowlist")
                    return
    raise ValueError("font requires recorded licence provenance")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="also run cs-pack build in a temporary directory")
    parser.add_argument("--milestone", choices=("A1", "A2", "A3", "A4"),
                        help="also enforce the milestone terrain tile count")
    parser.add_argument("--strict-quality", action="store_true",
                        help="show all remaining shortfalls against production floors")
    args = parser.parse_args()
    errors = []
    covered = set()

    def check(label, function, *values):
        try:
            function(*values)
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError,
                struct.error, wave.Error, EOFError, subprocess.SubprocessError) as error:
            errors.append(f"{label}: {error}")

    try:
        budgets = load_toml(ROOT / "tools/budgets.toml")
        package = load_toml(PACKAGE / "package.toml")
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1

    check("ART-008", audio_settings, package.get("audio", {}))
    npc_sizes = budgets.get("npc", {})
    if set(budgets) != {"npc", "quality"} or not isinstance(npc_sizes, dict):
        print("tools/budgets.toml: expected [npc] and [quality] tables", file=sys.stderr)
        return 1

    from quality_floors import check_quality
    check("Quality", check_quality, PACKAGE, budgets["quality"], args.strict_quality)

    files = {file.relative_to(PACKAGE).as_posix() for file in PACKAGE.rglob("*") if file.is_file()}
    characters = {path for path in files if path.endswith(".cschr")
                  and path.startswith(("chr/", "npc/"))}
    for path in sorted(set(npc_sizes) - {path for path in characters if path.startswith("npc/")}):
        errors.append(f"{path}: NPC size entry does not name an NPC descriptor")
    part_counts = {}
    for path in sorted(characters):
        check(path, character, path, npc_sizes, covered, part_counts)
    if {"tables/items.toml", "tables/item_looks.toml"} <= files:
        check("ART-001", check_outfit_budgets, part_counts, covered)

    def plug(path):
        data = load_toml(source(path))
        if "cloak" in data:
            cloak=data["cloak"]
            rigid(cloak["grid"], covered, path)
            doc=glb(cloak["grid"])
            primitive,=render_primitives(doc)
            vertices=doc["accessors"][primitive["attributes"]["POSITION"]]["count"]
            require(vertices==cloak["rows"]*cloak["columns"], f"{path}: cloak grid dimensions")
        else:
            rigid(data["mesh"], covered, path)
        if "effect_mesh" in data:
            source(data["effect_mesh"])
            covered.add(data["effect_mesh"])

    for path in sorted(files):
        if path.startswith("item/") and path.endswith(".csplug"):
            check(path, plug, path)

    terrain_tiles = 0
    for path in sorted(files):
        suffix = Path(path).suffix.lower()
        if path.startswith("obj/") and suffix == ".glb":
            check(path, rigid, path, covered)
        elif suffix == ".png":
            check(path, texture, path, package.get("textures", {}))
            if path.startswith("terrain/tiles/"):
                terrain_tiles += 1
        elif suffix == ".wav":
            if path.startswith(("sound/", "music/")):
                check(path, audio, path)
            else:
                errors.append(f"{path}: WAV sources belong in sound/ or music/")
        elif suffix in {".ttf", ".otf"}:
            if path.startswith("fonts/"):
                check(path, font, path)
            else:
                errors.append(f"{path}: font sources belong in fonts/")
        elif suffix in {".tga", ".ktx2", ".ogg", ".opus", ".flac"}:
            errors.append(f"{path}: use PNG texture sources or WAV audio sources")
        elif path.startswith(("chr/", "npc/")) and path.endswith((".skel.glb", ".part.glb")):
            if path not in covered:
                errors.append(f"{path}: missing reference from a character descriptor")
        elif path.startswith("item/") and suffix == ".glb" and path not in covered:
            errors.append(f"{path}: missing reference from a plug descriptor")

    if args.milestone:
        minimum = 8 if args.milestone == "A1" else 12
        check("ART-005", require, terrain_tiles >= minimum,
              f"{args.milestone} needs at least {minimum} terrain tiles, found {terrain_tiles}")

    if not errors and args.build:
        with tempfile.TemporaryDirectory(prefix="crescent-pack-") as temporary:
            try:
                subprocess.run(["cs-pack", "build", str(PACKAGE), "--out", str(Path(temporary) / "built")],
                               check=True)
            except (OSError, subprocess.SubprocessError) as error:
                errors.append(f"cs-pack build: {error}")
    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        print(f"T-ART-01: source budgets passed ({len(characters)} character descriptor(s), "
              f"{len(covered)} geometry source(s))")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
