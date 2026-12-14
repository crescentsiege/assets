"""Check that changes to area and colour are measured independently."""
import unittest

import numpy as np

from review_uniforms import difference


class Uniforms(unittest.TestCase):
    def test_outline(self):
        a = np.zeros((2, 3, 3), dtype=np.uint8)
        a[1, :2] = 194
        b = a.copy()
        b[1, 0] = 0
        self.assertEqual(difference(a, b), {"outline_pct": 50., "colour_pct": 0.})

    def test_colour(self):
        a = np.zeros((2, 3, 3), dtype=np.uint8)
        a[1, :2] = 9
        b = a.copy()
        b[1, 0, 0] = 33
        b[1, 1, 2] = 251
        self.assertEqual(difference(a, b), {"outline_pct": 0., "colour_pct": 50.})
        self.assertEqual(difference(a, b), difference(b, a))

    def test_missing_or_mismatched(self):
        a = np.zeros((2, 3, 3), dtype=np.uint8)
        for b in (a, a+1, a[:, :2]):
            with self.assertRaises(ValueError):
                difference(a, b)


if __name__ == "__main__":
    unittest.main()
