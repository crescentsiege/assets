"""Small, self-contained folder package with no project asset names."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_quality as quality


def glb(document, buffer=b""):
    meta = json.dumps(document).encode()
    meta += b" " * (-len(meta) % 4)
    buffer += bytes(-len(buffer) % 4)
    return (struct.pack("<4sIIII", b"glTF", 2, 28+len(meta)+len(buffer), len(meta), 0x4e4f534a)
            + meta + struct.pack("<I4s", len(buffer), b"BIN\0") + buffer)


def png(n, cell):
    def chunk(tag, data):
        return struct.pack(">I", len(data))+tag+data+struct.pack(">I", zlib.crc32(tag+data))
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0"+cell*n)*n))+chunk(b"IEND", b""))


def fixture(root):
    def write(key, data):
        path = root/key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())

    write("package.toml", 'name="fixture.survey"\nversion="1.0.0"')
    write("any/sheet.png", png(32, b"\xff"*4))
    write("any/cells.png", png(32, bytes([0, 1, 0, 0])))
    # One right triangle with 2 m legs and a 32 px texture. Ignore the second LOD.
    primitive = dict(attributes=dict(POSITION=0, TEXCOORD_0=1), indices=2, material=0)
    binary = struct.pack("<15f3H", 0, 0, 0, 0, 0, 2, 0, 0, 1, 0, 0, 2, 0, 0, 1, 0, 1, 2)
    write("any/cloth.glb", glb(dict(
        asset={"version": "2.0"}, buffers=[dict(byteLength=len(binary))],
        nodes=[dict(name="lod0", mesh=0), dict(name="lod1", mesh=0)],
        meshes=[dict(primitives=[primitive])],
        materials=[dict(extensions=dict(CS_material=dict(texture="any/sheet.ktx2")))],
        bufferViews=[dict(buffer=0, byteLength=60, byteStride=20),
                     dict(buffer=0, byteOffset=60, byteLength=6)],
        accessors=[dict(bufferView=0, componentType=5126, count=3, type="VEC3"),
                   dict(bufferView=0, byteOffset=12, componentType=5126, count=3, type="VEC2"),
                   dict(bufferView=1, componentType=5123, count=3, type="SCALAR")]), binary))
    write("any/rig.glb", glb(dict(skins=[dict(joints=[0, 1])])))
    write("any/pose.glb", glb(dict(animations=[dict(samplers=[dict(input=0)])],
                                   bufferViews=[dict(buffer=0, byteLength=12)],
                                   accessors=[dict(bufferView=0, componentType=5126, count=3, type="SCALAR")]),
                              struct.pack("<3f", 0, .5, 1)))
    write("any/steps.csclips", """
[[clip]]
name="slow"
start=0
end=30
rate=15
[[clip]]
name="quick"
start=0
end=30
rate=30
""")
    write("any/cast.cschr", """
skeleton="any/rig.glb"
timeline="any/pose.glb"
clips="any/steps.csclips"
[parts]
shell="any/cloth.glb"
""")
    write("profile/entities/bindings.toml", '[[binding]]\nkind=["monster"]\naction="run"\nclips=["slow","quick"]')
    write("tables/looks.toml", '[[row]]\nid=9\ncharacter="any/cast.cschr"\neffect_plug="any/light.csfxplug"')
    write("any/light.csfxplug", '[[entry]]\neffect="any/spark.cseffect"\njoint=1')
    write("tables/npc_templates.csv", 'id,kind,look,level\n14,monster,9,7\n')
    write("tables/items.toml", """
[[row]]
id=3
category="armour"
grade=5
model=7
icon="any/sheet.ktx2"
slots=[2]
[[row]]
id=4
category="armour"
grade=5
model=7
icon="any/sheet.ktx2"
slots=[2]
""")
    write("profile/items.toml", '[ground]\nmodel="any/cloth.glb"\nmodel_scale=0.5')
    write("tables/item_looks.toml", '[[row]]\nid=1\nmodel=7\npart="any/cloth.glb"')
    write("tables/zones.toml", """
[[row]]
id=8
zone="any/field.cszone"
environment="any/day.csenv"
server="any/play.cszsrv"
""")
    write("any/field.zone.toml", """
terrain="any/flat.csterrain"
objects=[{shape="any/cloth.glb"},{shape="any/cloth.glb"}]
sound_sets=[{loops=[{sound="any/wind.opus"},{}],music="any/tune.opus"}]
sound_areas=[{min=[0,0],max=[64,64],set=0}]
""")
    write("any/flat.terrain.toml", """
samples_per_side=33
cell_size=2
tile_image="any/cells.png"
tile_textures=["any/sheet.ktx2","any/sheet.ktx2"]
""")
    write("any/play.cszsrv", '[[spawn]]\ntemplate=14\ncount=3\nposition=[5,0,8]')
    write("any/day.csenv", 'change=[{kind="sky_colour",at="06:00"},{kind="fog_colour",at="06:00"}]')
    write("any/spark.effect.toml", '[[part]]\nkind="particle"\n[part.particle]\nmax_particles=18\nburst=2')
    write("tables/effects.toml", '[[row]]\nid=5\neffect="any/spark.cseffect"\nsound=3')
    write("tables/skills.toml", '[[row]]\nid=6\ncast_effect=5\ncast_action="run"\ntarget_effect=5')


def compress_fixture(root, mode):
    # Independent streams from the engine encoder for the exact fixture buffers.
    # Both parent views reference an empty fallback buffer, not the BIN chunk.
    encoded = bytes.fromhex(
        "a0000000013c000000807f000000010c00000080000000000000013c000000ffff"
        "013c0000007e7d0000010c000000ff010c0000007e") + bytes(32)
    indices = {"TRIANGLES": bytes.fromhex("e1fe00") + bytes(16),
               "INDICES": bytes.fromhex("d1000404") + bytes(4)}[mode]
    path = root/"any/cloth.glb"
    doc = quality.GLB(path).doc
    payload = bytearray()
    for view, data, codec, stride in zip(doc["bufferViews"], (encoded, indices),
                                         ("ATTRIBUTES", mode), (20, 2)):
        payload.extend(bytes(-len(payload) % 4))
        view["buffer"] = 1
        view["extensions"] = dict(EXT_meshopt_compression=dict(
            buffer=0, byteOffset=len(payload), byteLength=len(data), byteStride=stride, count=3, mode=codec))
        payload.extend(data)
    doc["buffers"].insert(0, dict(byteLength=len(payload)))
    doc["extensionsUsed"] = doc["extensionsRequired"] = ["EXT_meshopt_compression"]
    path.write_bytes(glb(doc, payload))


class CompressionTest(unittest.TestCase):
    def test_same_report_without_fallback(self):
        for mode in ("TRIANGLES", "INDICES"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                fixture(root)
                original = quality.measure(root)
                compress_fixture(root, mode)
                self.assertEqual(quality.measure(root), original)

    def test_filtered_accessors(self):
        samples = [
            ("EXPONENTIAL", 4, 5126, "SCALAR", [(0.,), (.5,), (1.,)],
             bytes.fromhex("a0012000000000000118000000") + bytes(32)),
            ("OCTAHEDRAL", 4, 5120, "VEC4", [(76, 102, 0, 9)],
             b"\xa0" + bytes(32) + bytes.fromhex("03040709")),
            ("QUATERNION", 8, 5122, "VEC4", [(0, 30516, 9930, -6620)],
             b"\xa0" + bytes(32) + bytes.fromhex("0300feff00000500")),
        ]
        for method, stride, kind, shape, expected, encoded in samples:
            with self.subTest(method=method), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"sample.glb"
                count = len(expected)
                ext = dict(buffer=0, byteLength=len(encoded), byteStride=stride, count=count,
                           mode="ATTRIBUTES", filter=method)
                view = dict(buffer=1, byteLength=stride*count, extensions=dict(EXT_meshopt_compression=ext))
                accessor = dict(bufferView=0, componentType=kind, count=count, type=shape)
                path.write_bytes(glb(dict(bufferViews=[view], accessors=[accessor]), encoded))
                self.assertEqual(quality.GLB(path).array(0), expected)

    def test_index_history(self):
        # Shared edges, explicit nonsequential vertices and both delta bases.
        for mode, sequence, stream in [
            ("TRIANGLES", [0, 1, 2, 0, 2, 3, 3, 2, 4, 155, 9, 6, 6, 9, 8],
             bytes.fromhex("e1fe0010ff1f00ffb602a3020504") + bytes(16)),
            ("INDICES", [0, 1, 2, 8232, 3, 8231, 3, 2], bytes.fromhex("d10004049881020d02010300000000")),
        ]:
            output = quality.meshopt_indices(stream, len(sequence), 4, mode)
            self.assertEqual(output, struct.pack(f"<{len(sequence)}I", *sequence))

    def test_bad_accessors_are_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            mesh = root/"any/cloth.glb"
            model = quality.GLB(mesh)
            data = bytearray(model.buffer)
            struct.pack_into("<H", data, 64, 65535)
            mesh.write_bytes(glb(model.doc, data))
            timeline = root/"any/pose.glb"
            animation = quality.GLB(timeline)
            animation.doc["accessors"][0]["count"] = 4
            timeline.write_bytes(glb(animation.doc, bytes(animation.buffer)))
            report = quality.measure(root)
            self.assertTrue(any("cloth.glb: accessor 2" in s and "65535" in s for s in report["unresolved"]))
            self.assertTrue(any("pose.glb: accessor 0" in s and "range" in s for s in report["unresolved"]))
            self.assertEqual(report["characters"][0]["triangles"], 1)
            self.assertIn("n/a", report["characters"][0]["texels_per_m"])
            self.assertEqual(report["zones"][0]["objects"], 2)
            self.assertIn("65535", quality.markdown(report))
            compress_fixture(root, "TRIANGLES")
            model = quality.GLB(mesh)
            mesh.write_bytes(glb(model.doc, b"\0" + bytes(model.buffer[1:])))
            report = quality.measure(root)
            self.assertTrue(any("accessor 0" in s and "header" in s for s in report["unresolved"]))


def csb(kind, **parts):
    blob = bytearray(struct.pack("<4sHHI", b"CSB"+kind, 1, 0, len(parts)) + bytes(12*len(parts)))
    for i, (tag, contents) in enumerate(parts.items()):
        blob.extend(bytes(-len(blob) % 8))
        struct.pack_into("<4sII", blob, 12+12*i, tag.encode(), len(blob), len(contents))
        blob.extend(contents)
    return blob


def string(text):
    return struct.pack("<H", len(text)) + text.encode()


def binary_fixture(root):
    fixture(root)
    for ref in ("any/flat.terrain.toml", "any/cells.png", "any/field.zone.toml"):
        (root/ref).unlink()
    # 128 m terrain, two layers and a road along the west edge.
    (root/"any/grass.png").write_bytes(png(32, b"\xff"*4))
    (root/"any/road.png").write_bytes(png(32, b"\xff"*4))
    tiles = struct.pack("<I", 3) + b"".join(string("any/"+n+".ktx2") for n in ("grass", "road", "sheet"))
    cells = b"".join(struct.pack("<HH4x", int(i == 0), 2) for i in range(32))*32
    (root/"any/flat.csterrain").write_bytes(csb(
        b"T", HEAD=struct.pack("<I3f4x", 33, 4, 0, 0), HGHT=bytes(33*33*4), CELL=cells, TILE=tiles))
    placements = b"".join(struct.pack("<I3f52x", index, x, 0, 64) for index, x in [(0, 5), (1, 25), (0, 119)])
    sounds = (struct.pack("<I", 1)+string("any/air.opus")+bytes(4+7*6)+string("any/tune.opus")
              +struct.pack("<I4fH2x", 1, 0, 0, 128, 128, 0))
    (root/"any/field.cszone").write_bytes(csb(
        b"Z", HEAD=struct.pack("<3fB3xHH5fI", 0, 0, 4, 1, 32, 32, 0, 0, 128, 128, 10, 0)
        + string("any/flat.csterrain"), GRID=b"\1"*1024+bytes(4096),
        SHAP=struct.pack("<I", 2)+string("any/a.glb")+string("any/b.glb"),
        OBJS=struct.pack("<I", 3)+placements, SOND=sounds))
    (root/"any/access.cswalk").write_bytes(csb(
        b"W", HEAD=struct.pack("<3f3I", 0, 0, 4, 32, 32, 0), CELL=b"\1"*1024))
    (root/"any/play.cszsrv").write_text('walk_grid="any/access.cswalk"\n[[spawn]]\ntemplate=14\ncount=3\nposition=[5,0,8]')
    (root/"tables/respawn_points.csv").write_text("id,zone,nation,area\n1,8,0,1;62;3;66\n")
    (root/"tables/sound.csv").write_text("id,kind,max_instances\n3,positional,2\n")
    (root/"tables/races.csv").write_text("id,nation\n1,1\n")
    (root/"tables/race_looks.csv").write_text("id,race,line,looks\n5,1,3,10\n")
    (root/"tables/creation.toml").write_text('[[row]]\nid=7\nrace=1\nclass=4\nlooks=11')
    for i in (10, 11):
        (root/f"any/{i}.cschr").write_bytes((root/"any/cast.cschr").read_bytes())
        with (root/"tables/looks.toml").open("a") as stream:
            stream.write(f'\n[[row]]\nid={i}\ncharacter="any/{i}.cschr"\n')
    (root/"tables/skills.toml").write_text('[[row]]\nid=6\nclasses=[1,2]\nicon="any/sheet.ktx2"')
    (root/"tables/items.toml").unlink()
    (root/"tables/items.csv").write_text("id,category,model,icon,slots,variant_set\n100,armour,7,any/sheet.ktx2,2,3\n")
    (root/"tables/item_variants.csv").write_text("id,grade,icon\n301,1,any/road.ktx2\n302,2,any/grass.ktx2\n")
    (root/"profile/items.toml").write_text("variant_divisor=100\n")


class BinaryPackageTest(unittest.TestCase):
    def test_zones_without_scene_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary_fixture(root)
            with (root / "tables/zones.toml").open("a") as table:
                table.write('\n[[row]]\nid=9\n[[row]]\nid=10\nzone=""\n')
            result = quality.measure(root)
            self.assertEqual(result["unresolved"], [])
            self.assertEqual([row["id"] for row in result["zones"]], [8])

    def test_without_authoring_recipes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary_fixture(root)
            result = quality.measure(root)
            self.assertEqual(result["unresolved"], [])
            zone, = result["zones"]
            self.assertEqual(zone["area_km2"], .128**2)
            self.assertEqual((zone["objects"], zone["distinct_models"], zone["reuse_ratio"]), (3, 2, 1.5))
            self.assertEqual((zone["spawn_points"], zone["monsters"], zone["monster_species"]), (1, 3, 1))
            self.assertEqual((zone["texture_layers"], zone["layers"]["detail_cells"]), (2, 1024))
            self.assertEqual((zone["ambient_emitters"], zone["track_count"]), (1, 1))
            self.assertEqual(zone["survey"]["walkable_cells"], 1024)
            regions = zone["survey"]["regions"]
            self.assertEqual(regions["roads"]["objects"], 2)
            self.assertEqual(regions["roads_towns_camps"]["objects"], 2)
            self.assertEqual(regions["wild"]["objects"], 1)
            self.assertAlmostEqual(regions["wild"]["area_km2"]+regions["roads_towns_camps"]["area_km2"],
                                   zone["area_km2"])
            self.assertEqual(result["summary"]["player"]["models"], 2)
            self.assertEqual(result["totals"]["worn_looks"], 1)
            self.assertEqual([i["id"] for i in result["items"]["catalog"]], [101, 102])
            self.assertEqual(result["interface"]["item_icons_by_category"], {"armour": 2})
            self.assertEqual(result["interface"]["skill_icons_by_class"], {"1": 1, "2": 1})

    def test_compiled_table_projection(self):
        # One u32 key, then a list of u8 slots. The reader does not need a schema file.
        schema = struct.pack("<8sHHII", b"CSSCHEMA", 1, 0, 2, 0)
        for name, shape, size, tag in [(b"id", 0, 0, 7), (b"slots", 2, 8, 5)]:
            schema += struct.pack("<I", len(name))+name+struct.pack("<BIBBB", shape, size, 0, tag, 0)
        payload = bytearray(232)
        struct.pack_into("<8sHHIII32x6I", payload, 0, b"CSTABLE", 1, 0, 1, 2, 0, 80, len(schema), 136, 184, 12, 232)
        payload[80:80+len(schema)] = schema
        struct.pack_into("<12I", payload, 136, 0, 0, 0, 0, 200, 4, 0, 0, 208, 8, 216, 2)
        struct.pack_into("<I", payload, 184, 1)
        struct.pack_into("<I4xII2B", payload, 200, 42, 0, 2, 4, 5)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"items.cstbl"
            path.write_bytes(payload)
            self.assertEqual(quality.compiled_table(path, ["id", "slots"]), [{"id":42, "slots":[4,5]}])


class QualityTest(unittest.TestCase):
    def test_folder(self):
        with tempfile.TemporaryDirectory() as work:
            out = Path(work)
            root = out/"input"
            fixture(root)
            subprocess.run([sys.executable, quality.__file__, str(root)], cwd=out, check=True)
            data = json.loads((out/"quality.json").read_text())
            self.assertIn("p90", (out/"quality.md").read_text())
            self.assertFalse((root/"quality.json").exists())
        model, = data["characters"]
        self.assertEqual(model["kind"], "monster")
        self.assertEqual(model["parts"]["shell"]["triangles"], 1)
        self.assertEqual((model["vertices"], model["materials"], model["bones"]), (3, 1, 2))
        self.assertEqual(model["texels_per_m"], 16)
        self.assertEqual(model["effect_count"], 1)
        self.assertEqual(model["role_variants"], {"run": 2})
        first, second = data["animations"][model["animation_library"]]["clips"]
        self.assertEqual((first["duration_s"], first["keys_per_s"], second["keys_per_s"]), (2, 1, 2))
        self.assertEqual(data["items"]["world"][0]["texels_per_m"], 32)
        self.assertEqual(data["items"]["variants"], [dict(tier=5, slot=2, visual_variants=1)])
        self.assertEqual(data["items"]["icons_by_class"], {"armour": 1})
        self.assertEqual(data["interface"]["icons"]["any/sheet.ktx2"], [32, 32])
        zone, = data["zones"]
        self.assertEqual(zone["objects_per_km2"], 2/.004096)
        self.assertEqual((zone["texture_layers"], zone["reuse_ratio"], zone["day_phases"]), (2, 2, 1))
        self.assertEqual((zone["spawn_points"], zone["monsters"], zone["monster_species"]), (1, 3, 1))
        self.assertEqual(zone["ambient_emitters"], 1)
        self.assertIn("n/a", zone["wild_objects_per_km2"])
        self.assertEqual(data["effects"][0]["particles"], 18)
        self.assertEqual(data["skills"][0]["effect_parts"], 2)
        self.assertEqual(data["skills"][0]["sound_count"], 1)

    def test_percentiles(self):
        self.assertEqual(quality.stats([0, 10, 20, "n/a — no data"]),
                         dict(n=3, unavailable=1, total=30, p10=2, p50=10, p90=18))

    def test_empty_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"package.toml").write_text('name="empty"\nversion="1.0.0"')
            result = quality.measure(root)
            self.assertEqual(result["totals"]["zones"], 0)
            self.assertIn("n/a — no observations", quality.markdown(result))


if __name__ == "__main__":
    unittest.main()
