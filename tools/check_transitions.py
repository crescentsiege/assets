"""Verify painted terrain joins using the release inputs and TER-020 UVs."""

from functools import lru_cache
from itertools import combinations
from pathlib import Path
import struct
import sys
import tomllib
import zlib

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/reach"))
from groundcover import KINDS, fields

# Source corners sampled at NW, NE, SW and SE respectively, from TER-020.
UV = ("0123", "1302", "3210", "2031", "1032", "0213", "2301", "3120")
SIDES = ((0, 2), (1, 3), (0, 1), (2, 3))
CORNERS = np.array(((0, 0), (255, 0), (0, 255), (255, 255)))


def cell_image(path):
    raw = path.read_bytes()
    width, height, depth, kind, *_ = struct.unpack_from(">IIBBBBB", raw, 16)
    assert (depth, kind) == (16, 6)
    offset = 8
    compressed = bytearray()
    while offset < len(raw):
        size, chunk = struct.unpack_from(">I4s", raw, offset)
        if chunk == b"IDAT":
            compressed.extend(raw[offset + 8 : offset + 8 + size])
        offset += 12 + size
    rows = np.frombuffer(zlib.decompress(compressed), dtype=np.uint8).reshape(
        height, width * 8 + 1
    )
    assert not rows[:, 0].any(), "unexpected row filter in the generated index image"
    return rows[:, 1:].copy().view(">u2").reshape(height, width, 4)


def check_light_map(zone, package, recipe):
    light = recipe["light_map"]
    stride = light["texels_per_cell"]
    used = light["used_texels"]
    assert stride == used + 2 and used > 0
    with Image.open(package / light["image"]) as image:
        shade = np.array(image)
    side = (recipe["samples_per_side"] - 1) * stride
    assert shade.shape == (side, side, 4)
    # Each cell stores one guard texel on either side of the used
    # span. Compare each guard with the adjacent cell's edge sample.
    shade[shade[..., 3] == 0] = 0
    for axis in (shade, shade.swapaxes(0, 1)):
        for offset in (used, used + 1):
            assert np.array_equal(axis[offset:-2:stride], axis[offset+2::stride]), (
                "light map seam", zone, offset
            )


def check_additional_maps(zone):
    package = ROOT / "package"
    recipe = tomllib.loads((package / f"terrain/{zone}.terrain.toml").read_text())
    with Image.open(package / recipe["colour_map"]["image"]) as image:
        distant = np.asarray(image)
    record = 128 if zone == "spillway" else 512
    assert distant.shape == (4 * record, 4 * record, 3)
    for axis in (distant, distant.swapaxes(0, 1)):
        for seam in range(record, 4 * record, record):
            assert np.array_equal(axis[seam - 2:seam], axis[seam:seam + 2]), (
                "far-colour record seam", zone, seam
            )
    check_light_map(zone, package, recipe)


def main(zone="reach"):
    names = KINDS
    sample = lambda x, z: fields(x, z)[0]
    if zone == "twinlight":
        sys.path.insert(0, str(ROOT / "src/twinlight"))
        from land import NAMES as names, ground, materials
        sample = lambda x, z: np.eye(len(names))[materials(x,z,ground(x,z))[0]]
    if zone == "sedge":
        sys.path.insert(0, str(ROOT / "src/sedge"))
        from land import weights as sample
        from terrain import KINDS as names

    if zone == "chalkbank":
        sys.path.insert(0, str(ROOT / "src/chalkbank"))
        from basin import cover as sample, KINDS as names

    if zone == "fen":
        sys.path.insert(0, str(ROOT / "src/fen"))
        from mire import weights as sample, KINDS as names

    if zone == "copper":
        sys.path.insert(0,str(ROOT/"src/copper"))
        from sluices import weights as sample, KINDS as names

    if zone == "terrace":
        sys.path.insert(0,str(ROOT/"src/terrace"))
        from banks import weights as sample, KINDS as names

    if zone == "weir":
        sys.path.insert(0,str(ROOT/"src/front"))
        from front_basin import weights as sample, KINDS as names

    package = ROOT / "package"
    recipe = tomllib.loads((package / f"terrain/{zone}.terrain.toml").read_text())
    cells = cell_image(package / recipe["tile_image"])
    tiles = [(package / name).with_suffix(".png") for name in recipe["tile_textures"]]
    assert recipe["layer_blend"] == "over"
    assert np.max(cells[..., 2:]) < 8

    @lru_cache(None)
    def pixels(tile):
        with Image.open(tiles[tile]) as image:
            assert image.size == (256, 256)
            return np.array(image.convert("RGBA"))

    @lru_cache(None)
    def strip(tile, orientation, side):
        start, stop = (CORNERS[int(UV[orientation][i])] for i in SIDES[side])
        x, z = np.linspace(start, stop, 256).round().astype(int).T
        return pixels(tile)[z, x]

    @lru_cache(None)
    def border(first, second, turn1, turn2, side):
        ground = strip(first, turn1, side)[:, :3]
        if second == 65535:
            return ground
        layer = strip(second, turn2, side)
        alpha = layer[:, 3:4] / 255.0
        return np.rint(
            encode_srgb(curve[ground] * (1 - alpha) + curve[layer[:, :3]] * alpha)
        ).astype(np.uint8)

    # Apply the same linear-light "over" to each side separately. The encoded
    # composite is compared at display precision, including multi-material joins.
    values = np.arange(256) / 255.0
    curve = np.where(
        values <= 0.04045, values / 12.92, ((values + 0.055) / 1.055) ** 2.4
    )

    def encode_srgb(values):
        return 255 * np.where(
            values <= 0.0031308, 12.92 * values, 1.055 * values ** (1 / 2.4) - 0.055
        )

    n = recipe["samples_per_side"]
    axis = np.arange(n) * recipe["cell_size"]
    x, z = np.meshgrid(axis, axis)
    material_weights = sample(x, z)
    kinds = material_weights.argmax(axis=2)
    patterns = np.stack(
        (kinds[:-1, :-1], kinds[:-1, 1:], kinds[1:, :-1], kinds[1:, 1:]), axis=2
    )
    if zone == "reach":
        # Both dirt shoulders follow the toll road east of the village green.
        cx, cz = x[:-1, :-1], z[:-1, :-1]
        east_road = (cx >= 42) & (cx < 69) & (cz >= 38) & (cz < 54)
        grass = np.isin(
            patterns, [i for i, kind in enumerate(names) if kind.endswith("-grass")]
        ).any(axis=2)
        paving = (patterns == names.index("pale-road")).any(axis=2)
        dirt = (patterns == names.index("packed-dirt")).any(axis=2)
        assert np.any(east_road & paving & dirt) and np.any(east_road & grass & dirt)
        assert not np.any(east_road & grass & paving & ~dirt), "gap in a toll-road shoulder"
    mixed = np.ptp(patterns, axis=2) != 0
    rim = np.zeros_like(mixed)
    if zone == "twinlight":
        # Read the packed tile indices independently of the generator.
        # Lio and the west road use signs set in the paving.
        signs = {p:"-star" for p in [(260,249),(262,248),(264,247)]}
        signs.update({p:"-moth" for p in [(254,251),(251,253),(248,254),(245,254)]})
        plain = {t.stem:i for i,t in enumerate(tiles)}
        for (x0,z0),suffix in signs.items():
            tile,layer,turn,_ = cells[z0,x0]
            base = f"pale-road--setts-{z0%4}-{x0%4}"
            assert tiles[tile].stem == base+suffix and layer==65535 and turn==0
            rgb = pixels(tile)[...,:3].astype(int)
            delta = (rgb!=pixels(plain[base])[...,:3]).any(axis=2)
            assert not delta[:7].any() and not delta[-7:].any()
            assert not delta[:,:7].any() and not delta[:,-7:].any()
            r,g,b = rgb.transpose(2,0,1)
            paint = r-b if suffix=="-star" else b-r
            assert (paint>85).sum()>18000
            assert ((r>205)&(g>175)&(b<135)).sum()>2800
        # The market lane uses the road directly under the signs.
        index = plain["pale-road--reed-stone"]
        rows, cols = np.where(cells[...,0] == index)
        assert set(zip(cols, rows)) == {(223,254), (225,250), (225,246), (224,242)}
        assert np.all(cells[rows,cols,1] == 65535) and not cells[rows,cols,2].any()
        rgb = pixels(index)[...,:3].astype(int)
        road = pixels(plain["pale-road"])[...,:3]
        v, u = np.mgrid[:256,:256] - 127.5
        edge = np.hypot(u,v) > 125
        assert np.array_equal(rgb[edge], road[edge])
        r,g,b = rgb.transpose(2,0,1)
        assert ((g-r > 47) & (g-b > 24)).sum() > 16500
        white = (r > 206) & (g > 200) & (b > 165)
        assert white[:140].sum() > 2900 and white[140:].sum() < 100
        assert ((r-g > 104) & (v > 16) & (v < 50)).sum() > 600
        # Continue the northeast star over the road and the dirt seam.
        index = plain["pale-road--star-stone"]
        rows, cols = np.where(cells[...,0] == index)
        assert set(zip(cols, rows)) == {(267,245), (270,243), (273,241), (276,238)}
        assert not cells[rows,cols,2].any()
        rgb = pixels(index)[...,:3].astype(int)
        r,g,b = rgb.transpose(2,0,1)
        assert (r-b > 85).sum() > 18000
        assert ((r>205)&(g>175)&(b<135)).sum() > 2800
        width = np.maximum.reduce([abs(u), abs(v), (abs(u)+abs(v)+39)*.5])
        assert np.array_equal(rgb[width>=125], road[width>=125])
        dust = plain["pale-road--star-dust"]
        assert np.argwhere(cells[...,1] == dust).tolist() == [[241,273]]
        layer = pixels(dust)
        original = pixels(plain["pale-road--packed-dirt-saddle-2"])
        assert not layer[...,3][width<119].any()
        assert np.array_equal(layer[width>=125], original[width>=125])
        # Seven westward moths turn north at the last blue pennant.
        index = plain["pale-road--moth-stone"]
        rows, cols = np.where(cells[...,0] == index)
        assert set(zip(cols, rows)) == {
            (240,255), (235,255), (230,255), (225,256), (220,256), (215,256), (211,256),
            (208,254), (208,251), (208,247), (208,243)}
        assert np.all(cells[rows,cols,1] == 65535)
        for x0,z0 in zip(cols, rows):
            turn = cells[z0,x0,2]
            assert UV[turn] == ("2031" if x0 == 208 else "0123")
        rgb = pixels(index)[...,:3].astype(int)
        r,g,b = rgb.transpose(2,0,1)
        assert ((b-r > 150) & (b-g > 115)).sum() > 18000
        assert ((r>205)&(g>175)&(b<135)).sum() > 2800
        assert np.array_equal(rgb[width>=125], road[width>=125])
        # The gold star on the skipper lane has a longer southern tip.
        index = plain["pale-road--lantern-stone"]
        rows, cols = np.where(cells[...,0] == index)
        assert set(zip(cols, rows)) == {(206,257), (207,261), (208,264), (206,268)}
        assert np.all(cells[rows,cols,1] == 65535) and not cells[rows,cols,2].any()
        rgb = pixels(index)[...,:3].astype(int)
        r,g,b = rgb.transpose(2,0,1)
        gold = (r > 190) & (g > 142) & (r-b > 70) & (u*u+v*v < 99**2)
        assert gold.sum() > 6000 and gold[148:].sum() > gold[:86].sum()
        assert np.array_equal(rgb[edge], road[edge])
        # The brass ring, bevel and feathered soil match the market stones.
        rim = np.hypot(u,v) >= 102
        reed = pixels(plain["pale-road--reed-stone"])[...,:3]
        assert np.array_equal(rgb[rim], reed[rim])
        # Only the outermost course can carry a second layer of road dust.
        paved = np.isin(cells[...,0], [i for i,t in enumerate(tiles) if '--setts-' in t.stem])
        p = np.pad(paved,1)
        interior = np.logical_and.reduce([p[z:z+n-1,x:x+n-1] for z,x in np.ndindex(3,3)])
        rim = paved & ~interior
        assert rim.sum() > 100 and not (mixed & rim).any()
    assert np.array_equal(mixed | rim, cells[..., 1] != 65535)
    assert set(np.unique(cells[..., 3][mixed])) == set(range(8))
    assert set(np.unique(kinds)) == set(range(len(names)))
    pairs = set()
    worst = edges = 0
    for (j, i), pattern in zip(np.ndindex(cells.shape[:2]), patterns.reshape(-1, 4)):
        local = tuple(map(int, cells[j, i]))
        pairs.update(combinations(sorted(set(pattern)), 2))
        ground_name=tiles[local[0]].stem
        if "--setts-" in ground_name:
            assert zone == "twinlight" and len(set(pattern)) == 1
            assert names[min(pattern)] == "pale-road" and local[2] == 0
            if rim[j,i]:
                assert tiles[local[1]].stem.startswith("pale-road--sett-dust-")
                # Each corner on the outside of the square must resolve to
                # road. Check the rotated alpha even where the RGB matches.
                alpha = pixels(local[1])[...,3]
                for k,(z,x) in enumerate(np.ndindex(2,2)):
                    u,v = CORNERS[int(UV[local[3]][k])]
                    stone = p[j+z:j+z+2,i+x:i+x+2].all()
                    assert alpha[v,u] == (0 if stone else 255)
            suffix = signs.get((i,j), "")
            assert ground_name == f"pale-road--setts-{j%4}-{i%4}{suffix}"
        elif ground_name == "pale-road--star-stone":
            assert zone == "twinlight"
            assert {names[k] for k in pattern} == (
                {"pale-road", "packed-dirt"} if local[1] == dust else {"pale-road"})
        elif ground_name in ("pale-road--reed-stone", "pale-road--moth-stone",
                             "pale-road--lantern-stone"):
            assert zone == "twinlight" and set(pattern) == {names.index("pale-road")}
        else:
            if "--clover-" in ground_name:
                assert len(set(pattern)) == 1 and local[1] == 65535
            assert ground_name.split("--clover-")[0] == names[min(pattern)]
        for side in (0, 1):
            ends = border(*local, side)[[0, -1]]
            expected = np.stack(
                [pixels(int(pattern[k]))[0, 0, :3] for k in SIDES[side]]
            )
            assert np.max(np.abs(ends.astype(int) - expected)) <= 1, (
                i,
                j,
                "corner coverage",
            )
        for side, dz, dx, opposite in ((1, 0, 1, 0), (3, 1, 0, 2)):
            if i + dx >= n - 1 or j + dz >= n - 1:
                continue
            a = border(*local, side).astype(np.int16)
            b = border(*map(int, cells[j + dz, i + dx]), opposite)
            delta = int(np.abs(a - b).max())
            assert delta <= 2, (i, j, side, "visible cell seam", delta)
            worst = max(worst, delta)
            edges += 1
    with Image.open(package / recipe["colour_map"]["image"]) as image:
        distant = np.asarray(image)
    side = {"twinlight": 1024, "reach": 2048, "chalkbank": 2048, "fen": 2048, "copper": 2048, "terrace": 2048, "weir": 2048}.get(zone, 512)
    record = 512 if zone in ("twinlight","reach","chalkbank","fen","copper","terrace","weir") else 128
    assert distant.shape == (side, side, 3)
    for axis in (distant, distant.swapaxes(0, 1)):
        for seam in range(record, side, record):
            assert np.array_equal(axis[seam - 2 : seam], axis[seam : seam + 2]), (
                "far-colour record seam"
            )
    check_light_map(zone, package, recipe)
    for a, b in sorted(pairs):
        for motif in ("edge", "outer", "inner"):
            prefix = f"{names[a]}--{names[b]}-{motif}"
            masks = []
            for variant in (1, 2):
                with Image.open(
                    next(p for p in tiles if p.stem == f"{prefix}-{variant}")
                ) as image:
                    mask = np.array(image.getchannel("A"))
                assert (
                    mask.shape == (256, 256) and mask.min() == 0 and mask.max() == 255
                )
                assert np.count_nonzero((mask > 10) & (mask < 245)) > 1000
                masks.append(mask)
            assert np.count_nonzero(masks[0] != masks[1]) > 1000, prefix
    print(
        f"ART-005 {zone}: {len(names)} kinds, {len(pairs)} touching pairs, {mixed.sum()} mixed cells, "
        f"eight overlay orientations, {edges} shared edges, worst RGB difference {worst}/255."
    )


if __name__ == "__main__":
    if (ROOT/"package/terrain/twinlight.terrain.toml").exists():
        main("twinlight")
        sys.exit(0)
    main()
    main("sedge")
    main("chalkbank")
    main("fen")
    main("copper")
    main("terrace")
    main("weir")
    for zone in ("spillway", "stillmere", "embercut"):
        check_additional_maps(zone)
