"""Read Crescent's point placements and rectangular hunting camps."""
import math


def bounds(row):
    if "area" in row:
        x1, z1, x2, z2 = row["area"]["rect"]
        return min(x1, x2), min(z1, z2), max(x1, x2), max(z1, z2)
    x, _, z = row["position"]
    return x, z, x, z


def centre(row, ground=None):
    if "position" in row:
        return row["position"]
    left, top, right, bottom = bounds(row)
    x, z = (left + right) / 2, (top + bottom) / 2
    return [x, ground(x, z) if ground else 0, z]


def clearance(x, z, rect):
    left, top, right, bottom = rect
    return math.hypot(max(left - x, 0, x - right), max(top - z, 0, z - bottom))
