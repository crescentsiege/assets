"""Daylight on the two steep, opposing muster faces at Siltglass Weir."""
from pathlib import Path

ENVIRONMENT = Path(__file__).resolve().parents[2] / "package/environment"

if __name__ == "__main__":
    sky = (ENVIRONMENT / "reach.csenv").read_text()
    # Bounce from the eastern bank opens the sunward ridge's reverse slope.
    # The low ambient floor also leaves the dusk and night sky keys in control.
    (ENVIRONMENT / "weir.csenv").write_text(sky + '\n[lights]\nsupport_direction = [-2,-3,1]\nambient = "#242A30FF"\n')
