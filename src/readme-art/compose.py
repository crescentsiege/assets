"""Publish the two river paintings and the Crescent Siege wordmark with Pillow."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
MEDIA = ROOT / "media"
SOURCES = Path(__file__).resolve().parent
SERIF = ROOT / "package/fonts/notoserif/regular.ttf"
RESAMPLE = Image.Resampling.LANCZOS


def publish(image, name, quality):
    target = MEDIA / (name + ".webp")
    image.convert("RGB").save(target, quality=quality, method=6, exact=True)
    if target.stat().st_size >= 400_000:
        raise ValueError(f"{target.name} exceeds the README image allowance")


def wordmark():
    # Supersample the crescent and gauge so their fine edges also work at half size.
    scale = 2
    face = Image.new("RGBA", (1280, 800))
    draw = ImageDraw.Draw(face)
    brass = "#d8af70"
    ivory = "#fff2d9"
    crest = Image.new("L", face.size)
    pen = ImageDraw.Draw(crest)
    pen.ellipse((86, 251, 363, 533), fill=255)
    pen.ellipse((148, 222, 397, 474), fill=0)
    face.paste(brass, mask=crest)
    # A water staff at the opening of the crescent, with three graduated marks.
    draw.line([(280, 278), (280, 444)], fill=brass, width=7)
    for y, length in [(302, 43), (336, 27), (370, 43)]:
        draw.line([(280, y), (280 + length, y)], fill=brass, width=7)
    for label, y, size, spacing in [("CRESCENT", 113, 55, 5), ("SIEGE", 179, 87, 9)]:
        font = ImageFont.truetype(SERIF, size * scale)
        x = 211 * scale
        for glyph in label:
            draw.text((round(x), y * scale), glyph, font=font, anchor="lt", fill=ivory)
            x += font.getlength(glyph) + spacing * scale
    return face.resize((640, 400), RESAMPLE)


def title(painting):
    ink = (18, 31, 43)
    banner = Image.new("RGB", (1600, 400), ink)
    # Keep the standard, chain and spillway in the wide crop.
    backdrop = ImageOps.fit(painting, (1112, 400), RESAMPLE, centering=(0.60, 0.50))
    feather = Image.new("L", (1112, 1))
    opacity = []
    for x in range(backdrop.width):
        t = min(x / 330, 1)
        opacity.append(round(255 * t * t * (3 - 2 * t)))
    feather.putdata(opacity)
    banner.paste(backdrop, (488, 0), feather.resize(backdrop.size))
    mark = wordmark()
    banner.paste(mark, (0, 0), mark)
    return banner


def main():
    MEDIA.mkdir(exist_ok=True)
    with Image.open(SOURCES / "crossing.png") as crossing:
        publish(title(crossing), "crescent-siege", 90)
        publish(crossing, "crossing", 76)
    with Image.open(ROOT / "src/fen/paint/third-light.png") as fen:
        publish(ImageOps.fit(fen, (1024, 683), RESAMPLE, centering=(0.5, 0.0)),
                "third-light", 86)


if __name__ == "__main__":
    main()
