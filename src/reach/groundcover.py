"""Continuous Bellwater ground-cover fields for both close and distant paintings."""

import numpy as np
from landscape import ROAD, TRAIL, elevation

KINDS = (
    "meadow-grass",
    "lake-grass",
    "upland-grass",
    "packed-dirt",
    "root-dirt",
    "pale-road",
    "moss-road",
    "slate-rock",
    "scree-rock",
    "forest-floor",
    "lake-sand",
    "wet-mud",
    "snow-edge",
)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ribbon(x, z, line):
    result = np.full(x.shape, np.inf)
    for (a, b), (c, d) in zip(line, line[1:]):
        dx, dz = c - a, d - b
        t = np.clip(((x - a) * dx + (z - b) * dz) / (dx * dx + dz * dz), 0, 1)
        result = np.minimum(result, np.hypot(x - a - t * dx, z - b - t * dz))
    return result


def fields(x, z):
    """Paint in metres. Banks, footing, verges and rock follow the same contours at any resolution."""
    heights = np.vectorize(elevation, otypes=[float])(x, z)
    weights = np.zeros((*x.shape, len(KINDS)), dtype=np.float32)
    weights[..., 0] = 1

    def paint(kind, coverage):
        weights[:] *= 1 - coverage[..., None]
        weights[..., KINDS.index(kind)] += coverage

    grain = 0.60 * np.sin(0.61 * x + 0.33 * z) + 0.37 * np.cos(0.25 * x - 0.47 * z)
    wav = 2.4 * np.sin(z / 6) + 1.15 * np.cos(x / 4) + 0.49 * grain
    paint(
        "upland-grass",
        smooth((np.sin(x / 14) + np.cos(z / 13) - 0.28 + 0.12 * grain) / 0.62),
    )
    shore = np.hypot((x - 89) * 0.72, z - 22) - 0.55 * wav
    paint("lake-grass", smooth((26 - shore) / 6))
    paint("lake-sand", smooth((17.2 - shore) / 4.1))
    paint("wet-mud", smooth((12.0 - shore) / 2.9))
    forest = (
        smooth((51 + wav - x) / 5) * smooth((z - 51 - wav) / 5) * smooth((114 - z) / 6)
    )
    paint("forest-floor", forest)
    paint(
        "root-dirt",
        forest * smooth((0.20 - np.sin(x / 8 + z / 10) + 0.10 * grain) / 0.47),
    )
    rock = smooth((heights - 11.7 + grain * 0.63) / 2.9)
    paint("slate-rock", rock)
    paint(
        "scree-rock",
        rock * smooth((0.34 - np.sin(x / 6 + z / 9) + grain * 0.12) / 0.59),
    )
    snow = (
        smooth((z - 104 - wav) / 6)
        * smooth((x - 68 - wav) / 8)
        * smooth((heights - 15.3 + grain * 0.25) / 3.2)
    )
    paint("snow-edge", snow)
    road = ribbon(x, z, ROAD)
    plaza = np.hypot((x - 32) * 0.82, z - 36)
    edge = np.minimum(road - 2.15, plaza - 6.7) + 0.18 * grain
    trail = ribbon(x, z, TRAIL) - 1.4 + 0.16 * grain
    paint(
        "packed-dirt",
        np.maximum(smooth((1.9 - edge) / 1.65), smooth((1.2 - trail) / 2)),
    )
    paved = smooth((0.75 - edge) / 1.4)
    paint("pale-road", paved)
    paint("moss-road", paved * smooth((z - 66 + 0.7 * grain) / 6))
    return weights, heights


def far_colour(materials):
    # Each of the sixteen colour-map records has a one-texel guard (TER-021).
    spacing = 32 / 126
    coord = (np.arange(506) - 0.5) * spacing
    x, z = np.meshgrid(coord, coord)
    weights, heights = fields(x, z)
    rgb = np.zeros((*x.shape, 3), dtype=np.float32)
    for kind, pixels in enumerate(materials):
        yy = (64 * z + 8 * np.sin(x * 0.16)).astype(int) % 256
        xx = (64 * x + 7 * np.sin(z * 0.20)).astype(int) % 256
        closest = pixels[yy, xx].astype(float)
        broad = pixels[(21 * z + 39).astype(int) % 256, (21 * x + 61).astype(int) % 256]
        rgb += weights[..., kind, None] * (
            0.59 * closest + 0.18 * broad + 0.23 * pixels.mean(axis=(0, 1))
        )
    from meadow import pigment
    tint,alpha=pigment(x,z,weights[:,:,:3].sum(2))
    rgb=rgb*(1-alpha[...,None])+tint*alpha[...,None]
    dz, dx = np.gradient(heights, spacing)
    light = np.clip(1 - 0.34 * dx - 0.25 * dz, 0.69, 1.20)
    painting = np.uint8(np.rint(np.clip(rgb * light[..., None], 0, 255)))
    texels = np.arange(512)
    world_indices = texels // 128 * 126 + texels % 128
    return painting[np.ix_(world_indices, world_indices)]
