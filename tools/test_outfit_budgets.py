"""Budget regressions for independently equipped clothing slots."""
import unittest

from check_budgets import check_totals, outfit_pairs


class OutfitTest(unittest.TestCase):
    def test_two_items_must_share_a_class_and_body(self):
        defaults = {1: {"upper": "shirt", "lower": "wrap"}}
        items = [
            dict(slots=[2], model=20, classes=[1]),
            dict(slots=[3], model=21, classes=[1, 2]),
            dict(slots=[3], model=22, classes=[2]),
            dict(slots=[3], model=23, races=[2]),
        ]
        looks = [dict(model=i, body=1, part=f"part{i}") for i in range(20, 24)]
        self.assertEqual(set(outfit_pairs(items, looks, defaults)), {
            (1, "shirt", "wrap"), (1, "part20", "wrap"),
            (1, "shirt", "part21"), (1, "shirt", "part22"),
            (1, "part20", "part21"),
        })

    def test_defaults_and_complete_suits_can_both_fit_but_a_mix_can_fail(self):
        check_totals([2992, 1794, 900, 480], 1500, 3000)
        check_totals([2990, 1790, 900, 512], 1500, 3000)
        with self.assertRaisesRegex(ValueError, "LOD 0"):
            check_totals([3152, 1884, 1068, 610], 1500, 3000)
        with self.assertRaisesRegex(ValueError, "LOD 3"):
            check_totals([2832, 1648, 1084, 626], 1500, 3000)


if __name__ == "__main__":
    unittest.main()
