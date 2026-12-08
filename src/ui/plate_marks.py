"""Two small transparent insignia for the leader and the elected First Seal."""
from pathlib import Path

from PIL import Image, ImageDraw

DEST = Path(__file__).resolve().parents[2] / "package/ui/plates"


def marks():
    image = Image.new("RGBA", (32, 32))
    draw = ImageDraw.Draw(image)
    outline = "#17262a"
    # A forked river pennant flies from a brass-tipped staff.
    draw.polygon([(6, 4), (14, 4), (19, 7), (29, 7), (24, 13), (29, 18),
                  (18, 18), (12, 15), (6, 16)], fill="#53bfae", outline=outline, width=2)
    draw.line([(8, 6), (13, 6), (19, 9), (25, 9)], fill="#c7eed5", width=2)
    draw.rounded_rectangle((4, 2, 8, 29), radius=2, fill="#e9bd72", outline=outline)
    draw.line((5, 5, 5, 26), fill="#ffe7a8")
    yield "party-pennant", image

    image = Image.new("RGBA", (32, 32))
    draw = ImageDraw.Draw(image)
    # A three-point circlet around the red impression of the First Seal.
    draw.polygon([(2, 9), (10, 14), (16, 3), (22, 14), (30, 9),
                  (26, 25), (6, 25)], fill="#dba758", outline=outline, width=2)
    draw.line([(6, 13), (10, 17), (16, 7), (21, 17), (26, 14)], fill="#fff0bb", width=2)
    draw.rectangle((6, 23, 26, 27), fill="#c98c4d", outline=outline)
    draw.ellipse((13, 16, 19, 23), fill="#b8423e", outline="#ffe7a8")
    yield "first-seal", image


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    for name, image in marks():
        image.save(DEST / f"{name}.png")
