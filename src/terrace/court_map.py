"""Draw the playable shelf shared by the Measured Ground and Sounding Court."""
from pathlib import Path
import tomllib

from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "package"


def read(path):
    return tomllib.loads(path.read_text())


def build():
    terrain = read(PACKAGE / "terrain/terrace.terrain.toml")
    walk = read(ROOT / "src/zones/match-court.walk.toml")
    server = read(ROOT / "src/zones/court.cszsrv")
    width = (terrain["samples_per_side"] - 1) * terrain["cell_size"]
    size = 512
    scale = size / width

    with Image.open(PACKAGE / terrain["colour_map"]["image"]) as source:
        land = source.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    # Keep surrounding hills for orientation. Only the fenced shelf admits players.
    image = ImageEnhance.Color(land).enhance(.35)
    image = ImageEnhance.Brightness(image).enhance(.65)
    left, top, right, bottom = [round(v * walk["cell"] * scale) for v in walk["bounds"]]
    image.paste(land.crop((left, top, right, bottom)), (left, top))
    pen = ImageDraw.Draw(image)
    pen.rectangle((left, top, right - 1, bottom - 1), outline="#493d33", width=4)
    pen.rectangle((left + 1, top + 1, right - 2, bottom - 2), outline="#ded1a5", width=2)
    for point in server["bind"]:
        x, _, z = point["position"]
        cx, cy = round(x * scale), round(z * scale)
        pen.ellipse((cx - 6, cy - 6, cx + 6, cy + 6),
                    fill={1: "#605987", 2: "#ac5743"}[point["nation"]], outline="#f5e7b5", width=2)
    image.save(PACKAGE / "ui/terrace/match-court.png")


if __name__ == "__main__":
    build()
