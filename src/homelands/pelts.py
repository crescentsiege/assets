"""Bind regional coats to the original species' mesh and animation library."""
import json
from pathlib import Path
import struct
import tomllib

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parents[1] / "package"


def build():
    animals = tomllib.loads((HERE / "wildlife.toml").read_text())["animal"]
    looks = {r["id"]: r for r in tomllib.loads((PACKAGE / "tables/looks.toml").read_text())["row"]}
    for animal in animals:
        original = Path(looks[animal["base"]]["character"]).parent
        folder = Path("npc") / animal["slug"]
        target = PACKAGE / folder
        target.mkdir(exist_ok=True)
        source = PACKAGE / original
        character = (source / "creature.cschr").read_text()
        # The regional look shares the skeleton and clip library. Rebind
        # every skin section to the regional atlas, including the extremities.
        for path in tomllib.loads(character)["parts"].values():
            part = Path(path)
            assert part.parent == original
            character = character.replace(path, str(folder / part.name))
            data = (source / part.name).read_bytes()
            length = struct.unpack_from("<I", data, 12)[0]
            doc = json.loads(data[20:20 + length])
            for material in doc["materials"]:
                native = material["extensions"]["CS_material"]
                assert native["texture"] == str(original / "hide.ktx2")
                native["texture"] = str(folder / "hide.ktx2")
            header = json.dumps(doc, separators=(",", ":")).encode()
            header += b" " * (-len(header) % 4)
            chunks = struct.pack("<I4s", len(header), b"JSON") + header + data[20+length:]
            (target / part.name).write_bytes(struct.pack("<4sII", b"glTF", 2, 12+len(chunks)) + chunks)
        (target / "creature.cschr").write_text(character)
        skin = np.array(Image.open(source / "hide.png").convert("RGBA"), dtype=float)
        luminance = (skin[:, :, :3] @ np.array([.27, .57, .16])) / 255
        dark, light = np.asarray(animal["shadows"]), np.asarray(animal["lights"])
        dyes = dark + (light-dark) * luminance[..., None]
        skin[:, :, :3] = .7*dyes + .3*skin[:, :, :3]
        Image.fromarray(np.uint8(np.rint(skin))).save(target / "hide.png")


if __name__ == "__main__":
    build()
