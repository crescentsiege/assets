"""Exercise the retired world with its original dependencies in an isolated tree."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def check():
    old = ROOT/"archive"
    maps = tomllib.loads((old/"package/tables/zones.toml").read_text())["row"]
    assert len(maps) == 12 and len({r['zone'] for r in maps}) == 11
    assert len({r['server'] for r in maps}) == 12
    for row in maps:
        path = old/"package"/row["server"]
        assert path.is_file()
        assert (old/"package"/tomllib.loads(path.read_text())["walk_grid"]).is_file()
    with tempfile.TemporaryDirectory(prefix="crescent-archive-") as tmp:
        tree = Path(tmp)
        for part in ("src","package","tools"):
            # Start with the shared assets and overlay the retired profile,
            # front end, quests and maps. No writes into the live package.
            shutil.copytree(ROOT/part,tree/part,ignore=shutil.ignore_patterns(
                "__pycache__","twinlight","twinlight.*","twinlight-?.toml","twinlight-edges",
                "hushback","dawn.csevt","vale.toml"))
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
