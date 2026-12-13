"""Paint, orient and place Bellwater's two-layer material transitions."""

from itertools import combinations
import hashlib
import struct
import zlib
import numpy as np
from PIL import Image
from groundcover import KINDS, fields

# Where the local NW, NE, SW, SE samples land in the source texture (TER-020).
D4 = (
    (0, 1, 2, 3),
    (1, 3, 0, 2),
    (3, 2, 1, 0),
    (2, 0, 3, 1),
    (1, 0, 3, 2),
    (0, 2, 1, 3),
    (2, 3, 0, 1),
    (3, 1, 2, 0),
)
MOTIFS = {
    "edge": (1, 1, 0, 0),
    "outer": (1, 0, 0, 0),
    "inner": (0, 1, 1, 1),
    "saddle": (1, 0, 0, 1),
}
V, U = np.mgrid[0:1:256j, 0:1:256j]


def orientations(pattern, local):
    return [i for i, p in enumerate(D4) if tuple(pattern[k] for k in p) == tuple(local)]


def rotatable(rgb):
    # Preserve the interior brushwork and join all eight orientations with the same painted edge.
    y, x = np.indices(rgb.shape[:2])
    depth = np.minimum.reduce((x, y, 255 - x, 255 - y))
    along = np.where(np.minimum(x, 255 - x) < np.minimum(y, 255 - y), y, x)
    border = rgb[depth, np.minimum(along, 255 - along)]
    t = np.clip(depth / 13, 0, 1)
    weight = (t * t * (3 - 2 * t))[..., None]
    return np.uint8(np.rint(weight * rgb + (1 - weight) * border))


def linear(rgb):
    t = rgb / 255.0
    return np.where(t <= 0.04045, t / 12.92, ((t + 0.055) / 1.055) ** 2.4)


def srgb(values):
    return np.uint8(
        np.rint(
            255
            * np.clip(
                np.where(
                    values <= 0.0031308,
                    12.92 * values,
                    1.055 * values ** (1 / 2.4) - 0.055,
                ),
                0,
                1,
            )
        )
    )


def weights(pattern, seed, brush):
    phase = (seed % 997) * 2 * np.pi / 997
    inside = (np.maximum(0, np.sin(np.pi * U) * np.sin(np.pi * V))) ** 1.25
    stroke = (brush[..., 1].astype(float) - brush[..., 2]) / 450

    def warp(u, v, shift):
        texture = (
            0.083 * np.sin(2 * np.pi * v + shift)
            + 0.038 * np.cos(4 * np.pi * u + shift)
            + 0.018 * np.sin(8 * np.pi * v - shift)
        )
        return np.clip(u + inside * (texture + stroke), 0, 1)

    x, z = warp(U, V, phase), warp(V, U, phase + 0.94)
    corners = ((1 - x) * (1 - z), x * (1 - z), (1 - x) * z, x * z)
    values = {
        k: sum(c for c, id_ in zip(corners, pattern) if id_ == k) ** 1.8
        for k in set(pattern)
    }
    total = sum(values.values())
    return {k: v / total for k, v in values.items()}


def paint(pattern, filename, materials):
    keys = sorted(set(pattern))
    seed = int.from_bytes(hashlib.sha256(filename.name.encode()).digest()[:4], "little")
    mixture = weights(pattern, seed, materials[keys[-1]])
    # Derive alpha from the same quantized two-way coverage on either side of a cell edge.
    opacity = np.clip(1 - mixture[keys[0]], 0, 1)
    if len(keys) == 2:
        rgb = materials[keys[1]]
    else:
        colour = sum(linear(materials[k]) * mixture[k][..., None] for k in keys[1:])
        rgb = srgb(colour / np.maximum(opacity[..., None], 1e-12))
    alpha = np.uint8(np.rint(opacity * 255))
    im = Image.fromarray(rgb)
    im.putalpha(Image.fromarray(alpha))
    im.save(filename)


def png16(path, array):
    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    h, w, _ = array.shape
    payload = b"".join(b"\0" + row.astype(">u2").tobytes() for row in array)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(payload, 9))
        + chunk(b"IEND", b"")
    )


def make(package, data, axis):
    sources = [
        np.asarray(Image.open(package / f"terrain/tiles/{k}.png").convert("RGB"))
        for k in KINDS
    ]
    materials = [rotatable(a) for a in sources]
    base = package / "terrain/reach-ground"
    tiles = package / "terrain/reach-transitions"
    base.mkdir(exist_ok=True, parents=True)
    tiles.mkdir(exist_ok=True, parents=True)
    textures = []
    for name, material in zip(KINDS, materials):
        path = base / (name + ".png")
        Image.fromarray(material).save(path)
        textures.append(path.relative_to(package).with_suffix(".ktx2").as_posix())
    x, z = np.meshgrid(axis, axis)
    values, _ = fields(x, z)
    vertices = values.argmax(axis=2)
    cells = overlay_cells(package, tiles, KINDS, materials, vertices, textures)
    # Decorate only the interiors of homogeneous grass cells. Every existing
    # layer-2 index, orientation and transition painting stays byte-identical.
    from meadow import clover_tile, colonies
    centre = axis[:-1] + .5
    cx, cz = np.meshgrid(centre,centre)
    coverage = colonies(cx,cz)
    random_cells = np.random.default_rng(2801)
    selected = (cells[:,:,1]==65535) & (cells[:,:,0]<3) & (random_cells.random(cx.shape)<coverage)
    variants = random_cells.integers(0,2,size=cx.shape)
    for kind in range(3):
        for variant in range(2):
            chosen = selected & (cells[:,:,0]==kind) & (variants==variant)
            if not np.any(chosen):
                continue
            path = base/f"{KINDS[kind]}--clover-{variant+1}.png"
            clover_tile(materials[kind],730+kind*7+variant).save(path)
            cells[:,:,0][chosen]=len(textures)
            textures.append(path.relative_to(package).with_suffix(".ktx2").as_posix())
    # Retire obsolete generated masks when a path changes which materials touch.
    current = {(package / texture).with_suffix(".png") for texture in textures}
    for painted in (*tiles.glob("*.png"), *base.glob("*--clover-*.png")):
        if painted not in current:
            painted.unlink()
    png16(data / "cells.png", cells)
    return textures, sources


def overlay_cells(package, tiles, kinds, materials, vertices, textures):
    """Append the painted TER-020 transitions and encode their oriented cell records."""
    patterns = np.stack(
        (vertices[:-1, :-1], vertices[:-1, 1:], vertices[1:, :-1], vertices[1:, 1:]),
        axis=2,
    )
    unique = {tuple(map(int, p)) for p in patterns.reshape(-1, 4)}
    pairs = sorted({pair for p in unique for pair in combinations(sorted(set(p)), 2)})
    ids = {}

    def add(pattern, name, key):
        ids[key] = len(textures)
        path = tiles / (name + ".png")
        paint(pattern, path, materials)
        textures.append(path.relative_to(package).with_suffix(".ktx2").as_posix())

    for a, b in pairs:
        for motif, bits in MOTIFS.items():
            pattern = tuple(b if v else a for v in bits)
            if motif == "saddle" and not any(orientations(pattern, p) for p in unique):
                continue
            for variant in range(2):
                add(
                    pattern,
                    f"{kinds[a]}--{kinds[b]}-{motif}-{variant + 1}",
                    (a, b, motif, variant),
                )

    def canonical(p):
        return min(tuple(p[k] for k in perm) for perm in D4)

    junctions = sorted({canonical(p) for p in unique if len(set(p)) > 2})
    for p in junctions:
        name = "junction-" + "-".join(f"{i:02d}" for i in p)
        add(p, name, p)
    cells = np.zeros(patterns.shape, dtype=np.uint16)
    cells[:, :, 1] = 65535
    for j in range(cells.shape[0]):
        for i in range(cells.shape[1]):
            local = tuple(map(int, patterns[j, i]))
            keys = sorted(set(local))
            sequence = zlib.crc32(struct.pack("<HH", i, j))
            cells[j, i, 0] = keys[0]
            cells[j, i, 2] = sequence % 8
            if len(keys) == 1:
                continue
            if len(keys) > 2:
                pat = canonical(local)
                second = ids[pat]
                choose = orientations(pat, local)
            else:
                a, b = keys
                for motif, bits in MOTIFS.items():
                    pat = tuple(b if v else a for v in bits)
                    choose = orientations(pat, local)
                    if choose:
                        second = ids[(a, b, motif, (sequence // 17) % 2)]
                        break
                else:
                    raise ValueError(
                        f"No transition for cell {(i, j)} with corners {local}"
                    )
            cells[j, i, 1] = second
            cells[j, i, 3] = choose[(sequence // 7) % len(choose)]
    return cells
