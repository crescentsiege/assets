"""Single-pixel brass trim on translucent blue glass for the live HUD."""
from pathlib import Path
from PIL import Image, ImageDraw

# Give each piece a clear gutter. Keep borders at their authored size,
# except for the log controls which scale with the two log windows.
PANES = {
    "vitals": (4, 4, 276, 80),
    "map": (4, 92, 302, 110),
    "target": (4, 210, 344, 66),
    "location": (4, 284, 324, 35),
    "strip": (4, 326, 202, 24),
    "key": (214, 326, 38, 38),
    "page": (260, 326, 25, 38),
    "tab": (294, 326, 48, 20),
    "chosen": (350, 326, 48, 20),
}


def pane(name, w, h):
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = round(13 * (1 - y / (h-1)))
        opacity = 192 if name in ("key", "page", "strip") else 205
        d.line((0,y,w-1,y), (6+t,17+t,30+2*t,opacity))
    brass = (211,166,99,218)
    sea = (93,187,189,210)
    if name in ("tab", "chosen"):
        if name == "tab":
            im = Image.new("RGBA", (w,h))
            d = ImageDraw.Draw(im)
        else:
            d.rectangle((0,0,w-1,h-1), fill=(16,77,83,202))
            d.line((1,h-1,w-2,h-1), brass)
        d.line((w-1,4,w-1,h-5), (117,160,166,140))
    elif name == "strip":
        d.line((0,h-1,w-1,h-1), brass)
    else:
        d.rounded_rectangle((0,0,w-1,h-1), radius=3, outline=brass)
        for x,y in ((0,0),(0,h-1),(w-1,0),(w-1,h-1)):
            d.point((x,y), (0,0,0,0))
        if name != "page":
            mid = w//2
            d.line((mid-6,0,mid+5,0), sea)
            d.line((mid-2,0,mid+1,0), (255,225,162,255))
    return im


def main():
    atlas = Image.new("RGBA", (512,384))
    for name,(x,y,w,h) in PANES.items():
        atlas.paste(pane(name,w,h),(x,y))
    atlas.save(Path(__file__).resolve().parents[2]/"package/ui/twinlight/field-trim.png")


if __name__ == "__main__":
    main()
