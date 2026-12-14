"""Draw the Bellwater minimap in the terrain's 0–1,024 m x/z frame."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def build():
    sys.path.insert(0, str(ROOT / "src/sedge"))
    from zones.hunting import field_chart
    from landscape import ROAD, TRAIL
    chart = field_chart("reach", (31,39), "Bellwater Reach", approaches=(ROAD, TRAIL))
    chart.save(ROOT/"package/ui/reach/bellwater-map.png")


if __name__=="__main__": build()
