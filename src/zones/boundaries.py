"""Geometry shared by a zone's outer walk band, collision wall and skyline."""


def wall(side, inset):
    high = side - inset
    # The packer's right-facing triangles point into this closed x-z loop.
    ring = [[inset, inset], [high, inset], [high, high], [inset, high], [inset, inset]]
    return f'\n[[walls]]\npoints = {ring}\nfacing = "right"\narrival = true\n'


def close_band(mask, metres):
    mask[:metres, :] = mask[-metres:, :] = False
    mask[:, :metres] = mask[:, -metres:] = False


def outer_bank(x, z, base, side, inset, crest, pass_point, *, track=None):
    """Blend a bank into the local relief and cut a saddle on the approach."""
    import numpy as np

    depth = np.minimum(np.minimum(x, side - x), np.minimum(z, side - z))
    cross = np.sin((x + z) / 11) + .7 * np.cos((x - z) / 17)
    saddle = np.exp(-((x - pass_point[0]) ** 2 + (z - pass_point[1]) ** 2) / (1.4 * inset) ** 2)
    top = crest + cross - 4 * saddle
    if track is not None:
        # Long spurs break up the skyline. Their foothills taper before the old
        # settlement and the approach roads, whose grades are already surveyed.
        wild = np.clip((np.maximum(x, z) - 220) / 130, 0, 1)
        fold = (.52 * np.sin((x + z + crest) / 43) + .30 * np.cos((x - 2 * z) / 71)
                + .18 * np.sin((2 * x + z) / 19))
        top -= np.minimum(np.maximum(top - base - 6, 0), (1 - fold) * (2 + 3.5 * wild))
        width = inset + 29 + 12 * (1 + fold)
        apron = np.clip((width - depth) / (width - inset), 0, 1)
        apron = apron ** 2 * (3 - 2 * apron)
        open_road = np.clip((track - 12) / 24, 0, 1)
        base = base + wild * open_road * apron * np.maximum(top - base, 0) * (.48 + .17 * fold)
    rise = np.clip((inset - depth) / (inset * (.54 + .04 * cross)), 0, 1)
    rise = rise ** 2 * (3 - 2 * rise)
    far_slope = np.clip(1 - depth / (.32 * inset), 0, 1)
    return base + (top - base) * rise - 9 * far_slope
