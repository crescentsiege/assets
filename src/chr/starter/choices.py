"""Alternative face planes, festival paint and coiffures for each Bellrest ancestry."""
from dataclasses import replace

import numpy as np

from tailor import BODIES, PACKAGE, Workshop, assemble, bake, bind_rig, body_levels, layout, write_part
from pigments import colour, edge, mix


def sculpt(patch, choice):
    """Keep the neck, eye line, ear roots and hairline seated on the base body."""
    x, y, z = np.moveaxis(patch.rest, -1, 0)
    xyz = patch.xyz.copy()
    if patch.material == "face":
        jaw = edge(y-1.577, .037)
        cheeks = edge(y-1.64, .026)
        front = np.clip(z/.06, 0, 1)
        if choice == 1:
            xyz[..., 0] *= 1 + .16*jaw + .065*cheeks
            xyz[..., 2] += .009*front*(jaw + edge(y-1.679, .013))
        else:
            xyz[..., 0] *= 1 - .12*jaw + .11*cheeks
            xyz[..., 1] -= .008*front*edge(y-1.546, .025)
            xyz[..., 2] += .008*cheeks*edge(abs(x)-.052, .028)*front
    elif patch.material in ("strand", "plait", "fur", "tie"):
        # Raise the crown and part it to one side, or fan the locks over
        # the temples and lengthen the ends without moving their roots.
        high = np.clip((y-1.73)/.09, 0, 1)
        tips = np.clip((1.63-y)/.19, 0, 1)
        if choice == 1:
            xyz[..., 0] += .058*high**2 + .028*tips
            xyz[..., 1] += .075*high**2 + .045*tips
            xyz[..., 2] -= .040*high**2
        else:
            xyz[..., 0] -= .049*high**2
            xyz[..., 0] *= 1 + .27*edge(y-1.75, .047)
            xyz[..., 1] += .034*high - .065*tips
            xyz[..., 2] += .021*high - .021*tips
    return replace(patch, xyz=xyz)


def paint(choice, body, patch, s, t, rest, xyz, normal):
    rgb = colour(body, patch, s, t, rest, xyz, normal)
    if patch.material != "face":
        return rgb
    x, y, z = np.moveaxis(rest, -1, 0)
    front = np.clip(z/.047, 0, 1)
    if choice == 1:
        # A pair of swept copper wings below the eyes, edged in saffron.
        height = y-1.614-.34*abs(x)
        wing = front*np.clip((abs(x)-.018)*155, 0, 1)
        rgb = mix(rgb, np.array([126, 38, 22]), wing*edge(height, .014)*.86)
        rgb = mix(rgb, np.array([252, 191, 81]), wing*edge(height+.013, .003))
        rgb *= 1-.24*(edge(y-1.68, .008)*front)[..., None]
    else:
        # An indigo sash from the left temple to the cheek and three
        # white beads on the opposite side. Leave the irises uncovered.
        band = x+.052+.32*(y-1.65)
        cover = front*edge(y-1.646, .062)*(1-.86*edge(y-1.66, .011))
        rgb = mix(rgb, np.array([22, 56, 86]), cover*edge(band, .020))
        rgb = mix(rgb, np.array([113, 228, 216]), cover*edge(band-.015, .0035))
        for i in range(3):
            bead = edge(x-.027-.017*i, .005)*edge(y-1.631-.006*i, .005)
            rgb = mix(rgb, np.array([251, 232, 173]), front*bead)
    return rgb


def build(body):
    rig = bind_rig(body)
    parts = Workshop(body).slots
    # Preserve the per-patch triangle allocation at all four distances so
    # every fitted outfit stays inside its existing budget.
    levels = body_levels(parts)
    path = f"chr/{body.path}"
    folder = PACKAGE/path/"choices"
    folder.mkdir(exist_ok=True)
    for slot in ("head", "hair"):
        original = parts[slot]
        for index, dye in enumerate((body.hair_colour, (219, 192, 143), (43, 55, 93))):
            if index == 1 and body.hair_colour[0] >= 170:
                dye = (166, 55, 25)
            style = replace(body, hair_colour=dye) if slot == "hair" else body
            key = f"{slot}{index:02d}"
            patches = [sculpt(p, index) for p in original] if index else original
            rects = layout(patches)
            cuts = [{id(b): level[id(a)] for a,b in zip(original, patches) if id(a) in level}
                    for level in levels]
            texture = f"{path}/{slot}.ktx2"
            if index:
                texture = f"{path}/choices/{key}.ktx2"
                bake(folder/f"{key}.png", style, patches, rects, lambda *args: paint(index, *args))
            write_part(folder/f"{key}.part.glb", texture, rig,
                       lambda lod: assemble(patches, rects, cuts[lod]))


if __name__ == "__main__":
    for body in BODIES.values():
        build(body)
