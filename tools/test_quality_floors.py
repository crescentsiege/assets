"""Exercise thresholds, role coverage and per-asset migration behaviour."""
from pathlib import Path
import tomllib
import unittest

from quality_floors import failures


class Floors(unittest.TestCase):
    def setUp(self):
        self.policy = tomllib.loads(Path(__file__).with_name("budgets.toml").read_text())["quality"]
        for key in ("pending_shapes", "pending_rigs", "pending_wild"):
            self.policy[key] = {}
        self.zone = dict(asset="zones/test.cszone", distinct_models=120,
                         reuse_ratio=12, wild_objects_per_km2=650)
        self.creature = dict(asset="npc/test/creature.cschr", kind="npc", bones=24, clips=14,
                             parts=dict.fromkeys(["head","upper","lower","feet","plug.right"]),
                             role_variants=dict(attack=2, idle=2, die=1, walk=1, run=1, hit=1, stun=1))

    def problems(self, strict=False):
        return list(failures([self.zone], [self.creature], self.policy, strict))

    def test_exact_thresholds(self):
        self.assertFalse(self.problems())

    def test_each_metric(self):
        for row, key, short in (
            (self.zone, "distinct_models", 119), (self.zone, "reuse_ratio", 12.001),
            (self.zone, "wild_objects_per_km2", 649.999), (self.creature, "bones", 23),
            (self.creature, "clips", 13),
        ):
            with self.subTest(key=key):
                before = row[key]
                row[key] = short
                self.assertEqual(len(self.problems()), 1)
                row[key] = before
        del self.creature["parts"]["feet"]
        self.assertIn("parts 3", self.problems()[0])

    def test_each_role(self):
        roles = self.creature["role_variants"]
        for key in roles:
            with self.subTest(role=key):
                roles[key] -= 1
                self.assertIn(key, self.problems()[0])
                roles[key] += 1

    def test_migration(self):
        pending = self.policy["pending_shapes"]
        pending[self.zone["asset"]] = [41, 24]
        self.assertIn("retire", self.problems()[0])
        self.zone.update(distinct_models=41, reuse_ratio=24)
        self.assertFalse(self.problems())
        self.assertTrue(self.problems(strict=True))
        self.zone.update(distinct_models=40)
        self.assertTrue(self.problems())
        self.zone["asset"] = "zones/another.cszone"
        self.assertEqual(len(self.problems()), 2)


if __name__ == "__main__":
    unittest.main()
