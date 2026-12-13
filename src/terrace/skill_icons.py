"""Frame the four working signals as hand-painted skill journal icons."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/fx'))
from road_style import marks, paint

SIGNALS = {'warrior': 'line-anchor', 'rogue': 'skimming-cut', 'mage': 'ridge-echo', 'priest': 'keepers-measure'}


def build():
    for role, name in SIGNALS.items():
        mark = marks(role)[name]
        tile = Image.new('RGBA', (128,128))
        frame = ImageDraw.Draw(tile)
        frame.rounded_rectangle((3,3,124,124), radius=14, fill='#273639', outline=mark.edge, width=5)
        frame.line([(12,108),(12,25),(24,13),(105,13)], fill=mark.colour, width=3)
        tile.alpha_composite(paint(mark).resize((109,109), Image.Resampling.LANCZOS), (9,9))
        tile.resize((32,32), Image.Resampling.LANCZOS).save(ROOT/'package/ui/terrace'/(name+'.png'))


if __name__ == '__main__':
    build()
