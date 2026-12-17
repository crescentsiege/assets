"""Exercise the retired world with its original dependencies in an isolated tree."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def check_wardrobe(old):
    # The Vale keeps more detail at distance. Each archived fitting has
    # both its original descriptor and one for the longer viewing ranges.
    sys.path.insert(0, str(ROOT/"src"))
    from assetlib import lod_thresholds

    wardrobe = old/"wardrobe"
    views = list(wardrobe.rglob("*.cschr"))
    assert len(views) == 240
    for path in views:
        relative = path.relative_to(wardrobe)
        assert not (ROOT/"package"/relative).exists(), relative
        original = tomllib.loads((old/"package"/relative).read_text())
        original["lod"]["thresholds"] = lod_thresholds(original["skeleton"])
        assert tomllib.loads(path.read_text()) == original, relative


def live_only(directory, names):
    # The two cottages use generators exclusive to the Vale.
    skip = shutil.ignore_patterns(
        "__pycache__","twinlight","twinlight.*","twinlight-?.toml","twinlight-edges",
        "hushback","dawn.csevt","vale.toml","choices","portraits.toml")(directory,names)
    if Path(directory) == ROOT/"package/obj/blocking":
        skip.update(("reeds", "dressings"))
    if Path(directory) == ROOT/"package/obj/blocking/stillmere":
        skip.add("inn.png")
    if Path(directory) == ROOT/"package/obj/blocking/village":
        skip.add("saffron-stall.glb")
    return skip


def check():
    old = ROOT/"archive"
    check_wardrobe(old)
    maps = tomllib.loads((old/"package/tables/zones.toml").read_text())["row"]
    assert len(maps) == 12 and len({r['zone'] for r in maps}) == 11
    assert len({r['server'] for r in maps}) == 12
    environments = {old/'package'/row['environment'] for row in maps}
    assert environments == set((old/'package/environment').glob('*.csenv'))
    # The old minimaps, journal charts and story backgrounds stay together.
    charts = {row['minimap'] for row in maps}
    for table, field in (('quest_maps', 'image'), ('story_scenes', 'backdrop')):
        records = tomllib.loads((old/'package/tables'/f'{table}.toml').read_text())['row']
        charts.update(row[field] for row in records if field in row)
    assert len(charts) == 14
    for image in charts:
        src = Path(image).with_suffix('.png')
        assert (old/'package'/src).is_file() and not (ROOT/'package'/src).exists(), src
    for row in maps:
        path = old/"package"/row["server"]
        assert path.is_file()
        assert (old/"package"/tomllib.loads(path.read_text())["walk_grid"]).is_file()
    with tempfile.TemporaryDirectory(prefix="crescent-archive-") as tmp:
        tree = Path(tmp)
        for part in ("src","package","tools"):
            # Start with the shared assets and overlay the retired profile,
            # front end, quests and maps. No writes into the live package.
            shutil.copytree(ROOT/part,tree/part,ignore=live_only)
            if part == "package":
                # Restore the cloth and its provenance before applying the old LODs.
                shutil.copytree(old/"wardrobe",tree/part,dirs_exist_ok=True)
            shutil.copytree(old/part,tree/part,dirs_exist_ok=True)
        # The archive uses automatic terrain detail.
        (tree/"package/profile/terrain.toml").unlink(missing_ok=True)
        shutil.copytree(old/"exit",tree/"exit")
        shutil.copy(ROOT/"CREDITS.md",tree)
        subprocess.run(["python3","tools/check_provenance.py","--metadata-only"],
                       cwd=tree,check=True)
        subprocess.run(["bash","tools/check"],cwd=tree,check=True)


if __name__=="__main__":
    check()
