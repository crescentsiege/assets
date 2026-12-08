"""Compare the zero-alpha, opaque and mixed bands in three fixed-camera viewer renders."""

from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image
from review_a1 import sheet

ROOT = Path(__file__).resolve().parents[1]
REVIEW_LIGHT = """format = 1
[sky]
sun_disc = "environment/clear.ktx2"
sun_glow = "environment/clear.ktx2"
sun_flare = "environment/clear.ktx2"
moon = "environment/clear.ktx2"
clouds = ["environment/clear.ktx2", "environment/clear.ktx2"]
[initial]
sky_colour = "#9EBECFFF"
fog_colour = "#C9CFC7FF"
light_sun = { diffuse = "#F7E2BFFF", ambient = "#635F62FF" }
light_support = { diffuse = "#B4CDDDFF", ambient = "#434655FF" }
[fog]
start = 0.65
[weather]
snow_texture = "environment/clear.ktx2"
petal_textures = ["environment/clear.ktx2"]
[[weather.preset]]
id = 1
role = "base"
"""


def capture_controls(here, dest):
    p = here / "package"
    store = here / "store"

    def write(path, text):
        q = p / path
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(text)

    def run(*args):
        subprocess.run(args, check=True, stdout=subprocess.DEVNULL)

    write("package.toml", 'name="crescent.edge-test"\nversion="0.1.0"\n')
    for f in ("environment/clear.png", "profile/profile.toml"):
        q = p / f
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "package" / f, q)
    write("environment/reach.csenv", REVIEW_LIGHT)
    (p / "data").mkdir(exist_ok=True)
    (p / "paint").mkdir(exist_ok=True)
    for kind in ["meadow-grass", "packed-dirt"]:
        shutil.copyfile(
            ROOT / f"package/terrain/tiles/{kind}.png", p / f"paint/{kind}.png"
        )
    im = Image.open(p / "paint/packed-dirt.png").convert("RGBA")
    v, u = np.mgrid[0:1:256j, 0:1:256j]
    alpha = np.clip(
        (0.64 - v + 0.06 * np.sin(2 * np.pi * u) * np.sin(np.pi * v)) / 0.31, 0, 1
    )
    alpha = alpha * alpha * (3 - 2 * alpha)
    im.putalpha(Image.fromarray(np.uint8(np.rint(alpha * 255))))
    im.save(p / "paint/dirt-edge.png")
    Image.fromarray(np.zeros((33, 33), dtype=np.uint16)).save(p / "data/h.png")
    Image.new("RGB", (128, 128), (90, 85, 53)).save(p / "data/far.png")
    rows = []
    panels = []
    imgs = []
    for num, (name, (a, b)) in enumerate(
        (("grass", (0, 255)), ("dirt", (1, 255)), ("transition", (0, 2))), 1
    ):
        arr = np.zeros((32, 32, 4), dtype=np.uint8)
        arr[:] = (a, b, 0, 0)
        Image.fromarray(arr).save(p / f"data/{name}.png")
        write(
            f"terrain/{name}.terrain.toml",
            f"""samples_per_side=33
    cell_size=2.0
    tile_image="data/{name}.png"
    tile_textures=["paint/meadow-grass.ktx2","paint/packed-dirt.ktx2","paint/dirt-edge.ktx2"]
    layer_blend="over"
    [height]
    image="data/h.png"
    range=[0.0,0.0]
    [colour_map]
    image="data/far.png"
    """,
        )
        write(
            f"zones/{name}.zone.toml",
            f'terrain="terrain/{name}.csterrain"\nray_top=64.0\n',
        )
        rows.append(
            f'[[row]]\nid={num}\nname="edge.{name}"\nlabel="edge.{name}"\nzone="zones/{name}.cszone"\nenvironment="environment/reach.csenv"\n'
        )
    write("tables/zones.toml", "\n".join(rows))
    run("cs-pack", "build", p, "--out", store)
    run(
        "cs-pack",
        "release",
        "--out",
        store,
        "--channel",
        "test",
        "--realm",
        "crescent-dev",
        "--number",
        "1",
        "--created",
        "2026-12-01T00:00:00Z",
        "--package",
        "crescent.edge-test@0.1.0",
    )
    for name, label in (
        ("grass", "Layer 1 · meadow grass"),
        ("dirt", "Opaque dirt control"),
        ("transition", "Layer 2 · feathered dirt"),
    ):
        spec = here / (name + ".toml")
        img = here / (name + ".png")
        spec.write_text(f"""zone="zones/{name}.cszone"
    time_of_day=36000
    weather={{preset=1,percent=0}}
    [viewport]
    width=448
    height=448
    [camera]
    position=[31.0,2.02,30.999]
    look_at=[31.0,0.0,31.0]
    up=[0.0,1.0,0.0]
    vertical_fov_deg=52.1
    near=0.01
    far=120.0
    """)
        run(
            "cs-viewer",
            store,
            "--unsigned",
            "--channel",
            "test",
            "--capture",
            spec,
            "--out",
            img,
        )
        panels.append((label, img))
        imgs.append(np.asarray(Image.open(img).convert("RGB"), float))
    grass, dirt, blend = imgs
    dg = abs(blend - grass).mean(axis=2)
    dd = abs(blend - dirt).mean(axis=2)
    # The projected cell covers the viewport. Require both opaque endpoints and an interpolated interior.
    weight = np.sum((blend - grass) * (dirt - grass), axis=2) / np.maximum(
        1, np.sum((dirt - grass) ** 2, axis=2)
    )
    print(
        "endpoint mean RGB errors (lower is better)",
        dg[:55].mean(),
        dd[-55:].mean(),
        dg[-55:].mean(),
        dd[:55].mean(),
    )
    print(
        "endpoint weights and intermediate coverage",
        np.median(weight[:55]),
        np.median(weight[-55:]),
        np.mean((weight > 0.2) & (weight < 0.8)),
    )
    sheet(
        dest / "layer-2-test.png",
        "Grass and dirt  /  TER-020 viewer controls",
        panels,
        3,
        (345, 345),
    )
    assert dg[:55].mean() < 1 and np.median(weight[:55]) < 0.08
    assert dd[-55:].mean() < 1 and np.median(weight[-55:]) > 0.88
    assert np.mean((weight > 0.2) & (weight < 0.8)) > 0.07


def review(dest):
    with tempfile.TemporaryDirectory() as directory:
        capture_controls(Path(directory), dest)
