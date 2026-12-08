"""Bake Bellwater's rehearsed terrain and collision clearance into its authored mask."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from check_launch import bellwater_grid

if __name__ == "__main__":
    Image.fromarray(bellwater_grid().astype(np.uint8) * 255).save(ROOT / "src/zones/reach-walk.png")
