"""Draw the road schools' painted marks and mount each on its authored skill beat."""
import csv
import json
import sys
import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "package"


@dataclass(frozen=True)
class Mark:
    name: str
    beat: str
    colour: str
    edge: str
    width: float
    height: float
    rise: float
    spin: float
    strokes: str


@cache
def marks(role):
    path = Path(__file__).with_name("road") / (role + ".csv")
    if not path.exists():
        return {}
    with path.open() as stream:
        return {r[0]: Mark(*r[:4], *map(float, r[4:8]), r[8]) for r in csv.reader(stream, delimiter="|")
                if r and not r[0].startswith("#")}


def paint(mark):
    image = Image.new("RGBA", (256, 256))
    pen = ImageDraw.Draw(image)
    for stroke in mark.strokes.split("/"):
        # Each pair of hexadecimal digits is one point on the 16 by 16 drawing grid.
        points = [(15*int(p[0], 16)+15, 15*int(p[1], 16)+15) for p in stroke.split()]
        pen.line(points, fill=mark.colour, width=17, joint="curve")
        pen.line([(x-2, y-3) for x,y in points], fill=mark.edge, width=5, joint="curve")
        for x, y in (points[0], points[-1]):
            pen.ellipse((x-5,y-5,x+5,y+5), fill=mark.edge)
    halo = Image.new("RGBA", image.size, mark.colour)
    halo.putalpha(image.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point(lambda a: a//2))
    halo.alpha_composite(image)
    return halo.resize((128,128), Image.Resampling.LANCZOS)


def fields(values):
    return "\n".join(f"{key} = {json.dumps(value)}" for key, value in values.items())


def board(role, mark, life, y):
    common = dict(kind="billboard", address="clamp", blend=["src_alpha", "inv_src_alpha"],
                  frames=[f"fx/road/{role}/{mark.name}.ktx2"], life=life,
                  fade_in=min(.06, life*.1), fade_out=min(.18, life*.25),
                  offset=[0,y,0], velocity=[0,mark.rise/life,0])
    face = dict(board_count=1, width=mark.width, height=mark.height,
                grow=[mark.width*.14/life, mark.height*.14/life],
                turn_axis=[0,0,1], turn_rate=mark.spin/life)
    return "\n"+fields(common)+"\n[part.billboard]\n"+fields(face)+"\n"


def finish(role, name, beat, text):
    mark = marks(role).get(name)
    if mark is None or mark.beat != beat:
        return text
    chunks = text.split("[[part]]")
    doc = tomllib.loads(text)
    # Keep the primary illustration and the particle trail. At the four-part
    # ceiling the painted rim takes the place of the separate glow plane.
    if len(doc["part"]) == 4:
        index = next(i for i,p in enumerate(doc["part"]) if p["kind"] != "particle"
                     and p.get("blend", ["src_alpha","one"])[-1] == "one")
        del chunks[index+1]
    # Retain the soft additive emission and motes. Painted surfaces need normal
    # alpha so their highlights survive against armour and other bright parts.
    for index in range(1, len(chunks)):
        chunk = chunks[index]
        if 'kind = "billboard"' in chunk and not any(key in chunk for key in ("-bloom.ktx2", "/bloom.ktx2", "-halo.ktx2")):
            chunks[index] = chunk.replace('blend = ["src_alpha", "one"]',
                                          'blend = ["src_alpha", "inv_src_alpha"]')
    anchor = doc["part"][0].get("offset", [0,0,0])[1]
    chunks.append(board(role, mark, doc["life"], max(.16, anchor)))
    return "[[part]]".join(chunks)


# IDs sit outside the original art tables. Held stages follow the applied status.
SIGNATURES = {
    "clear-the-vent": (2244, "release", 0.87, .24),
    "deep-upwelling": (2243, "release", 0.89, .24),
    "wake-thread": (2242, "release", 0.52, .24),
    "gauge-break": (2241, "release", 0.61, .24),
    "keepers-measure": (2234, "release", 0.83, .16),
    "ridge-echo": (2233, "release", 0.77, .16),
    "skimming-cut": (2232, "release", 0.53, .16),
    "line-anchor": (2231, "release", 0.82, .16),
    "gate-step": (2201, "held", 1.2, .65), "flange-break": (2202, "target", .68, .58),
    "reedshot": (2203, "release", .52, 0), "rain-on-tin": (2204, "release", .58, 0),
    "glasswake": (2205, "release", .66, 0), "cinder-ring": (2206, "release", .72, 0),
    "hearth-mend": (2207, "release", .74, 0), "quiet-ward": (2208, "held", 4.5, .95),
}


def build(role):
    dest = PACKAGE / "fx/road" / role
    dest.mkdir(parents=True, exist_ok=True)
    for name, mark in marks(role).items():
        paint(mark).save(dest / (name+".png"))
        if name not in SIGNATURES:
            continue
        _, stage, life, y = SIGNATURES[name]
        # A quiet outline keeps the body visible through a held status.
        part = board(role, mark, life, y)
        emitter = dict(kind="particle", frames=[f"fx/starter/{role}/mote-0.ktx2"],
                       address="clamp", blend=["src_alpha","one"], life=life*.76,
                       fade_out=min(.22,life*.2), offset=[0,y,0])
        particles = dict(max_particles=24, emit="spread", burst=4, emit_interval=life/8,
                         size_min=.025, size_max=.085, life_min=.14, life_max=.28,
                         box_min=[-.22,-.09,-.12], box_max=[.22,.09,.12],
                         emit_direction=[0,1,0], spread=80, speed=.82, gravity=.38,
                         keys=[mark.edge+"b0",mark.colour+"90",mark.colour+"00"])
        (dest/f"{name}-{stage}.effect.toml").write_text(
            f"life = {life}\n\n[[part]]"+part+"\n[[part]]\n"+fields(emitter)+
            "\n[part.particle]\n"+fields(particles)+"\n")


if __name__ == "__main__":
    build(sys.argv[1])
