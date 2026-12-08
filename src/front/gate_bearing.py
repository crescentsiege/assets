"""Bronze pivot collar shared by the Weir's linked lift and gate NPCs."""
from math import pi, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "chr/human_f"))
from build_body import Glb, PACKAGE, hierarchy, lod_thresholds, skin, write_motion, write_part
from assetlib import Mesh

PREFIX = "npc/weir-bearing"
RIG = (("housing", None, (0, 0, 0)), ("journal", 0, (0, .25, 0)))


def bearing(lod):
    mesh = Mesh()
    # Two broad flanges retain the socket. The spindle has a hex head.
    sides = (24, 15, 8, 5)[lod]
    sections = [(0, .20), (.04, .23), (.08, .23), (.09, .15),
                (.19, .15), (.20, .19), (.24, .19), (.25, .13)]
    if lod == 3:
        sections = [sections[i] for i in (0, 2, 4, 6, 7)]
    mesh.rings([(h, 0, 0, r, r) for h, r in sections], sides)
    mesh.rings([(.25, 0, 0, .12, .12), (.30, 0, 0, .12, .12),
                (.32, 0, 0, .10, .10)], 6 if lod < 2 else 4,
               skin=lambda height: ((1, 1), 0))
    # Use the painted bronze cell of the fortifications atlas.
    mesh.uv = [((2.02 + .96 * u) / 4, (.02 + .96 * v) / 2) for u, v in mesh.uv]
    return mesh


def pose(action, phase, stance):
    angle = {
        "rest": 0,
        "turn": .18 * sin(2 * pi * phase),
        "spin": .35 * sin(2 * pi * phase),
        "drive": .62 * sin(pi * phase) ** 2,
        "recoil": -.28 * sin(2 * pi * phase) * (1 - phase),
        "jam": -.45 * phase,
    }[action]
    return {1: (0, angle)}, 0


def build():
    out = PACKAGE / PREFIX
    rig = Glb()
    rig.doc.update(nodes=hierarchy(RIG), scenes=[{"nodes": [0]}], scene=0)
    skin(rig, RIG)
    rig.write(out / "journal.skel.glb")
    write_part(out / "bearing.part.glb", "obj/blocking/front/works.ktx2", RIG, bearing)
    # Stood spawns hold still. Movement turns the journal without footstep events.
    clips = [("idle", "rest", 30), ("walk", "turn", 30), ("run", "spin", 18),
             ("attack", "drive", 24), ("hit", "recoil", 12), ("die", "jam", 24)]
    write_motion(out, RIG, [(name, action, frames, None) for name, action, frames in clips], pose,
                 starter=True)
    skeleton = f"{PREFIX}/journal.skel.glb"
    (out / "bearing.cschr").write_text(
        f'skeleton = "{skeleton}"\ntimeline = "{PREFIX}/base.timeline.glb"\n'
        f'clips = "{PREFIX}/base.csclips"\n\n[lod]\nthresholds = {lod_thresholds(skeleton)}\n'
        f'\n[parts]\nupper = "{PREFIX}/bearing.part.glb"\n')


if __name__ == "__main__":
    build()
