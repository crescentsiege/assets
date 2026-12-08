"""Sunlit plaster off the green and cooler reflected fill below the ferry bank."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
TONES = {
    "bellwater": ("#F7D29EFF", "#B1C6D8FF", "#D3CBB7FF", "[-2,-3,1]", "#292C32FF"),
    "sedge": ("#E8D3AEFF", "#9DCAD1FF", "#BDCFCCFF", "[1,-3,2]", "#233038FF"),
}


def build(zone):
    sun, fill, fog, direction, ambient = TONES[zone]
    source = (ROOT/"src/reach/reach.csenv").read_text()
    # Keep the shared day length and weather schedule. Only the morning/
    # afternoon colour keys and the direction of bounce differ on these banks.
    env = source.replace("#F4DEB8FF", sun).replace("#AFCAD2FF", fill).replace("#CCD4C8FF", fog)
    env += f'\n[lights]\nsupport_direction = {direction}\nambient = "{ambient}"\n'
    (ROOT/f"package/environment/{zone}.csenv").write_text(env)


if __name__=="__main__":
    build(sys.argv[1])
