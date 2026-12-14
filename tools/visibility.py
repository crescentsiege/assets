"""Measure separated regions against the native viewer's uniform background."""
import re
from PIL import Image, ImageChops


def components(image, minimum=16):
    """Return areas and inclusive bounds, largest first, with diagonal contact."""
    pixels = image.convert("RGB")
    flat = Image.new("RGB", pixels.size, pixels.getpixel((0, 0)))
    red, green, blue = ImageChops.difference(pixels, flat).split()
    # Even one level of difference in a single channel is foreground.
    mask = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    rows = mask.tobytes()
    width = mask.width
    parents = []
    boxes = []

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    # Join horizontal runs when their inclusive intervals touch in adjacent rows.
    previous = []
    for y in range(mask.height):
        current = []
        start = y * width
        for run in re.finditer(rb"[^\x00]+", rows[start:start + width]):
            left, end = run.span()
            i = len(parents)
            parents.append(i)
            box = [end - left, left, y, end - 1, y]
            boxes.append(box)
            for a, b, j in previous:
                if a > end:
                    break
                if b < left:
                    continue
                old = root(j)
                if old == i:
                    continue
                parents[old] = i
                area, x0, y0, x1, _ = boxes[old]
                box[0] += area
                box[1] = min(box[1], x0)
                box[2] = min(box[2], y0)
                box[3] = max(box[3], x1)
            current.append((left, end, i))
        previous = current
    return sorted((b for i, b in enumerate(boxes) if parents[i] == i and b[0] >= minimum),
                  reverse=True)
