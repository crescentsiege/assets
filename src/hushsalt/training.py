"""Paint the four Hushsalt school marks in a mineral-edged journal frame."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/fx'))
from road_style import marks, paint

SCHOOLS = {"warrior": "gauge-break", "rogue": "wake-thread",
           "mage": "deep-upwelling", "priest": "clear-the-vent"}


def build():
    for role, name in SCHOOLS.items():
        mark = marks(role)[name]
        tile = Image.new("RGBA", (128, 128))
        frame = ImageDraw.Draw(tile)
        frame.polygon([(5,26),(24,6),(106,6),(122,23),(122,101),(103,121),(26,121),(5,102)],
                      fill="#25383e", outline=mark.edge, width=5)
        for x, y in [(13,29),(18,22),(102,110),(109,103)]:
            frame.line([(x,y),(x+5,y-5)], fill=mark.colour, width=3)
        tile.alpha_composite(paint(mark).resize((107,107), Image.Resampling.LANCZOS), (10,10))
        tile.resize((32,32), Image.Resampling.LANCZOS).save(ROOT / "package/ui/hushsalt" / (name+".png"))


if __name__ == "__main__":
    build()
