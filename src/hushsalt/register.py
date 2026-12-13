"""Paint the strip of crystallized salt lifted from the third depth gauge."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]


def paint_strip():
    icon = Image.new("RGBA", (128, 128))
    draw = ImageDraw.Draw(icon)
    draw.rounded_rectangle((4, 4, 123, 123), radius=14, fill="#293d43", outline="#ac9991", width=5)
    draw.polygon([(23, 88), (77, 22), (97, 27), (103, 38), (49, 104), (30, 100)],
                 fill="#cfbfaa", outline="#745e60", width=4)
    draw.line([(35, 91), (83, 32)], fill="#efe5cf", width=5)
    for x, y in [(46, 87), (54, 77), (68, 60), (79, 46)]:
        draw.line([(x, y), (x + 10, y + 7)], fill="#8a716a", width=4)
    draw.line([(52, 68), (69, 78)], fill="#976078", width=6)
    icon.resize((32, 32), Image.Resampling.LANCZOS).save(ROOT / "package/ui/hushsalt/gauge-strip.png")


if __name__ == "__main__":
    paint_strip()
