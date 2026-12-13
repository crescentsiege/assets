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


def village_fields(x, z):
    """Paint in metres. Banks, footing, verges and rock follow the same contours at any resolution."""
    heights = elevation(x,z)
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


def fields(x, z):
    from zones import hunting
    from landscape import ground
    return hunting.weights("reach", x, z, lambda a,b: village_fields(a,b)[0]), ground(x,z)


def far_colour(materials):
    """Paint sixteen 256 m squares with a shared one-texel guard at each edge."""
    from meadow import wear
    from PIL import Image
    # The distant image is sampled a few metres beyond the full-detail
    # ring. Keep two samples per metre and paint in strips to bound memory.
    pitch = 256/510
    coord = (np.arange(2042)-.5)*pitch
    canvas = np.empty((len(coord),len(coord),3),dtype=np.uint8)
    colours = []
    for pixels in materials:
        # Preserve a little of each tile's brushwork at a coarser scale.
        mean = np.mean((pixels/255.)**2.2,axis=(0,1))
        swatch = np.asarray(Image.fromarray(pixels).resize((64,64),Image.Resampling.BOX))
        colours.append((mean,(swatch/255.)**2.2))
    for start in range(0,len(coord),128):
        x,z = np.meshgrid(coord,coord[start:start+128])
        weights,_ = fields(x,z)
        tint,alpha = wear(x,z,weights)
        alpha = (alpha*smooth((126-np.maximum(x,z))/18))[...,None]
        # Blend the continuous fields in linear light. The renderer already
        # applies slope lighting to this surface and to the detailed tiles.
        mix = np.maximum(0,weights)**3
        mix /= mix.sum(axis=2,keepdims=True)
        ix = np.floor(13*x+4*np.sin(1.25*z)).astype(int)%64
        iz = np.floor(13*z+5*np.cos(x*.84)).astype(int)%64
        rgb = np.zeros((*x.shape,3))
        for k,(mean,swatch) in enumerate(colours):
            if not mix[...,k].any():
                continue
            rgb += mix[...,k,None]*(.36*mean+.64*swatch[iz,ix])
        grain = 1+.086*np.sin(5.91*x+7.23*z)*np.cos(13.51*x-3.72*z)
        light = rgb*grain[...,None]*(1-alpha)+np.clip(tint/255.,0,1)**2.2*alpha
        canvas[start:start+len(x)] = np.uint8(np.rint(255*np.clip(light,0,1)**(1/2.2)))
    texels = np.arange(2048)
    indices = texels//512*510+texels%512
    return canvas[np.ix_(indices,indices)]
