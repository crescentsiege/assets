#!/usr/bin/env python3
"""Check package provenance and replay trusted repository generators."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import glob
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
WARDROBE = ROOT / "archive/wardrobe"
LICENCES = {"CC0-1.0", "CC-BY-4.0"}
METHODS = {"script", "tool", "generated-image", "generated-audio", "hand", "third-party"}
FONT_SUFFIXES = {".otf", ".ttf"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def relative_path(value):
    path = Path(value)
    require(not path.is_absolute() and ".." not in path.parts, f"unsafe path {value!r}")
    return path


def licence_allowed(licence, asset, package=None):
    if package is None:
        package = ROOT / "package"
    if licence in LICENCES:
        return True
    if licence != "OFL-1.1" or not asset.is_relative_to(package / "fonts"):
        return False
    family_path = asset.relative_to(package / "fonts")
    return len(family_path.parts) == 2 and (asset.suffix in FONT_SUFFIXES or asset.name == "ofl.txt")


def expand_alternatives(pattern):
    """Expand packer glob alternatives such as *.{otf,ttf} for Python glob."""
    group = re.search(r"\{([^{}]*)\}", pattern)
    if group is None:
        yield pattern
        return
    for alternative in group[1].split(","):
        yield from expand_alternatives(pattern[:group.start()] + alternative + pattern[group.end():])


def package_rules(package, table, assets, name):
    require(isinstance(table, dict), f"[{name}] must be a table")
    resolved = {}
    for key, patterns in table.items():
        if name == "licences":
            require(re.fullmatch(r"[A-Za-z0-9.+-]{1,64}", key), f"invalid SPDX identifier {key!r}")
        require(isinstance(patterns, list), f"[{name}] {key!r} must be an array of globs")
        for pattern in patterns:
            require(isinstance(pattern, str) and pattern, f"[{name}] {key!r}: expected a glob")
            for expanded in expand_alternatives(pattern):
                relative_path(expanded)
                paths = glob.iglob(expanded, root_dir=package, recursive=True, include_hidden=True)
                for path in map(package.joinpath, paths):
                    if path in assets:
                        resolved[path] = key
    return resolved


def check_ofl(entry, matches, kinds):
    require(entry["made_by"]=="third-party" and not entry.get("script"),
            "OFL fonts must come unmodified from upstream")
    sources = [s for s in entry["sources"] if s.get("licence")=="OFL-1.1" and s.get("url")]
    require(sources, "OFL font needs an upstream URL and licence")
    for family in {path.parent for path in matches}:
        notice = family / "ofl.txt"
        require(any(p.suffix in FONT_SUFFIXES and p.is_file() for p in family.iterdir()), "OFL family needs a font")
        require(notice.is_file(), f"{notice}: missing adjacent lower-case OFL notice")
        require(kinds.get(notice) == "raw", f"{notice}: requires raw kind")
        text = notice.read_text(encoding="utf-8-sig")
        normalized = " ".join(text.casefold().split())
        require("sil open font license" in normalized and "version 1.1" in normalized,
                f"{notice}: missing OFL-1.1 licence text")
        for source in sources:
            require(source.get("version") or entry.get("version"), "OFL font needs the upstream version")
            copyright_line = source.get("copyright") or entry.get("copyright") or source.get("attribution")
            require(copyright_line and copyright_line in text, f"{notice}: upstream copyright line missing")


def verify_entry(entry, manifest, assets, credits, licences, kinds, package):
    pattern = relative_path(entry["path"]).as_posix()
    matches = set(manifest.parent.glob(pattern)) & assets
    require(matches, f"{pattern}: matches no asset")
    method = entry["made_by"]
    require(method in METHODS, f"{pattern}: invalid made_by")
    require(all(licence_allowed(entry["licence"], p, package) for p in matches), f"{pattern}: disallowed licence")
    for asset in matches:
        if not asset.is_relative_to(package):
            continue
        asset_id = asset.relative_to(package).as_posix()
        if asset.is_relative_to(package / "fonts") or asset.suffix.lower() in FONT_SUFFIXES:
            require(asset_id == asset_id.lower(), f"{asset_id}: font asset ID must be lower case")
        if asset.suffix.lower() in FONT_SUFFIXES:
            require(asset in licences, f"{asset_id}: missing package.toml [licences] rule for font")
        if asset in licences:
            require(licences[asset] == entry["licence"],
                    f"{asset}: package licence {licences[asset]!r} differs from provenance {entry['licence']!r}")
    if entry["licence"]=="OFL-1.1":
        check_ofl(entry, matches, kinds)
    require(entry["author"].strip(), f"{pattern}: missing author")
    require(isinstance(entry["tools"], list) and all(
        isinstance(tool, str) and tool.strip() for tool in entry["tools"]
    ), f"{pattern}: tools must list tool names and versions")
    if method in {"script", "tool", "generated-image", "generated-audio"}:
        require(entry["tools"], f"{pattern}: missing tools and versions")
    if method == "generated-image":
        require(len(matches) == 1 and next(iter(matches)) == manifest.parent / pattern,
                f"{pattern}: give each generated image its own entry")
        require(isinstance(entry.get("model"), str) and entry["model"].strip(),
                f"{pattern}: missing image generator model")
        request_id = entry.get("request_id")
        require(type(entry.get("seed")) is int or (isinstance(request_id, str) and request_id.strip()),
                f"{pattern}: missing generation seed or request ID")
    else:
        require(type(entry["seed"]) is int, f"{pattern}: seed must be an integer")
    if "texture_script" in entry or (method == "generated-image" and manifest.is_relative_to(ROOT / "src")):
        baker = relative_path(entry["texture_script"])
        require(baker.is_relative_to("src") and (ROOT / baker).is_file(),
                f"{pattern}: missing texture processing script")
    prompt = entry["prompt"]
    require(isinstance(prompt, str), f"{pattern}: prompt must be a string")
    if method in {"generated-image", "generated-audio"}:
        require(prompt.strip(), f"{pattern}: missing generation prompt")
    sources = entry["sources"]
    require(isinstance(sources, list), f"{pattern}: sources must be an array")
    if method == "third-party" and "sha256" in entry:
        require(all(hashlib.sha256(asset.read_bytes()).hexdigest() == entry["sha256"] for asset in matches),
                f"{pattern}: source digest differs from provenance")
    if method == "third-party":
        require(sources, f"{pattern}: missing third-party sources")
    for source in sources:
        locator = source.get("url") or source.get("path")
        licence = source["licence"]
        attribution = source["attribution"]
        require(locator and attribution.strip(), f"{pattern}: incomplete source attribution")
        require(licence in LICENCES or licence == entry["licence"] == "OFL-1.1",
                f"{pattern}: disallowed source licence {licence}")
        if source.get("path"):
            require((ROOT / relative_path(source["path"])).is_file(), f"{pattern}: missing local source")
        require(any(all(value in line for value in (locator, licence, attribution))
                    for line in credits.splitlines()), f"{pattern}: source missing from CREDITS.md")
    invocation = None
    if method == "script" or entry.get("script"):
        script = relative_path(entry["script"])
        require(script.is_relative_to("src") and (ROOT / script).is_file(), f"{pattern}: missing src generator")
        command = entry.get("command", [sys.executable, script.as_posix()])
        require(isinstance(command, list) and all(
            isinstance(arg, str) and arg for arg in command
        ) and script.as_posix() in command, f"{pattern}: command must name the generator")
        invocation = tuple(command)
    return matches, invocation


def replay(command, outputs):
    with tempfile.TemporaryDirectory(prefix="crescent-provenance-") as temporary:
        copy = Path(temporary) / "assets"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(
            ".*", "__pycache__", "out",
        ))
        # Some shared art is baked from the retired landscape and its service
        # tables. Restore those inputs only for the old campaign's recipes,
        # inside the throwaway tree and before deleting the expected outputs.
        retired = {"reach", "homelands", "sedge", "lower_banks", "chalkbank",
                   "fen", "copper", "terrace", "weir", "front", "zones"}
        if (copy / "archive/package").is_dir() and any(
                arg.startswith("src/") and arg.split("/")[1] in retired for arg in command):
            # Town scenes use the Reach sky and paint destination names on signs.
            for folder in ("terrain", "obj", "npc", "music", "sound", "zones", "events", "tables",
                           "profile", "strings", "environment"):
                shutil.copytree(copy / "archive/package" / folder,
                                copy / "package" / folder, dirs_exist_ok=True)
        # Tailors budget a coat against every compatible pair of leggings.
        # Put the later outfits back in their original locations, then
        # remove and regenerate this recipe's outputs from both catalogues.
        targets = {}
        if any(output.is_relative_to(WARDROBE) for output in outputs):
            shutil.copytree(WARDROBE, copy / "package", dirs_exist_ok=True)
        for output in outputs:
            if output.is_relative_to(WARDROBE):
                targets[output] = copy / "package" / output.relative_to(WARDROBE)
            else:
                targets[output] = copy / output.relative_to(ROOT)
            targets[output].unlink()
        subprocess.run(command, cwd=copy, check=True, timeout=600)
        for output, regenerated in sorted(targets.items()):
            require(regenerated.is_file() and regenerated.read_bytes() == output.read_bytes(),
                    f"{output.relative_to(ROOT)}: generator did not reproduce the file")


def replay_result(invocation):
    command, outputs = invocation
    try:
        replay(command, outputs)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return f"{' '.join(command)}: {error}"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata-only", action="store_true", help="skip generator replay")
    parser.add_argument("--jobs", type=int, default=os.environ.get("CS_ASSET_REPLAY_JOBS", "1"),
                        help="simultaneous isolated generator copies (default 1 or CS_ASSET_REPLAY_JOBS)")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs requires a positive integer")
    package = ROOT / "package"
    assets = {
        path for path in package.rglob("*") if path.is_file()
        and path.name not in {"provenance.toml", ".gitkeep"} and path != package / "package.toml"
    }
    staged = ROOT / "src/ui/font-sources"
    staged_fonts = {p for p in (staged / "fonts").rglob("*") if p.is_file() and p.name != "provenance.toml"}
    credits = (ROOT / "CREDITS.md").read_text()
    try:
        licences, kinds = {}, {}
        for root, files in ((package, assets), (staged, staged_fonts)):
            settings = tomllib.loads((root / "package.toml").read_text())
            licences.update(package_rules(root, settings.get("licences", {}), files, "licences"))
            kinds.update(package_rules(root, settings.get("kinds", {}), files, "kinds"))
    except (OSError, ValueError) as error:
        print(f"{root}/package.toml: {error}", file=sys.stderr)
        return True
    covered = set()
    generators = defaultdict(set)
    errors = []
    src = ROOT / "src"
    # Include original paintings even if a manifest is accidentally removed.
    source_images = {path for path in src.rglob("*") if path.is_file()
                     and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}}
    outfits = {p for p in WARDROBE.rglob("*") if p.is_file() and p.name != "provenance.toml"}
    for p in outfits:
        if (package / p.relative_to(WARDROBE)).exists():
            errors.append(f"{p.relative_to(ROOT)}: archived outfit also present in live package")
    all_files = assets | source_images | staged_fonts | outfits
    for manifest in sorted(p for tree in (package, src, WARDROBE)
                           for p in tree.rglob("provenance.toml")):
        try:
            entries = tomllib.loads(manifest.read_text())["file"]
            require(isinstance(entries, list), "file must be an array of tables")
        except (OSError, KeyError, ValueError) as error:
            errors.append(f"{manifest.relative_to(ROOT)}: {error}")
            continue
        for entry in entries:
            try:
                root = staged if manifest.is_relative_to(staged) else package
                if manifest.is_relative_to(WARDROBE):
                    root = WARDROBE
                matches, command = verify_entry(entry, manifest, all_files, credits, licences, kinds, root)
                require(not covered & matches, f"{entry['path']}: overlapping provenance entries")
                covered.update(matches)
                if command:
                    generators[command].update(matches)
            except (OSError, KeyError, TypeError, AttributeError, ValueError) as error:
                errors.append(f"{manifest.relative_to(ROOT)}: {error}")
    for asset in sorted(all_files - covered):
        errors.append(f"{asset.relative_to(ROOT)}: missing provenance")
    if not errors and not args.metadata_only:
        # Every invocation owns its temporary tree, including its output paths.
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            errors.extend(message for message in pool.map(replay_result, generators.items()) if message)
    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        mode = "metadata only" if args.metadata_only else f"{len(generators)} generator invocation(s) verified"
        print(f"T-ART-02: {len(assets)} package asset(s), {len(source_images)} source image(s), {len(staged_fonts)} staged font/notice file(s), {len(outfits)} archived outfit file(s), {mode}")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
