"""Small geometric cases for the split robe diagnostic."""
import unittest

import numpy as np

from measure_robe_fit import intersections, split_panels, measure, outfits, read, PACKAGE


class RobeFit(unittest.TestCase):
    def test_separate_frames(self):
        face = np.array([[0, 0, 0], [2, 0, 0], [0, 2, 0]], dtype=float)
        pierce = np.array([[.3, .3, -1], [.3, .3, 1], [.8, .3, 0]])
        # The shifted face still overlaps the triangle's bounding box.
        miss = pierce+[1.2, 1.2, 0]
        trousers = np.array([[face], [face], [face]])
        panels = np.array([[pierce], [miss], [pierce[::-1]]])
        for a, b in ((trousers, panels), (panels, trousers)):
            self.assertEqual(intersections(a, b).tolist(), [1, 0, 1])

    def test_touch_does_not_count(self):
        face = np.array([[[[0., 0, 0], [2, 0, 0], [0, 2, 0]]]])
        touch = np.array([[[[.3, .3, 0], [.3, .3, 1], [.8, .3, 0]]]])
        self.assertEqual(intersections(face, touch).tolist(), [0])
        self.assertEqual(intersections(face, face).tolist(), [0])

    def test_hem_above_boot(self):
        # Exercise the actual panel ranges and both independent meshes.
        body = next(path for b, name, path in outfits()
                    if b.key == "human_f" and name == "leadsman")
        trousers, boots = measure(read(PACKAGE/body))
        self.assertEqual(trousers.shape, boots.shape)
        self.assertEqual(boots[0], 0)
        self.assertEqual(boots[-1], 0)

    def test_panel_order(self):
        pair = np.array([[0, 1, 3], [0, 3, 2]])
        faces = np.vstack([pair+4*i for i in range(7)])
        legs, panels = split_panels(faces)
        np.testing.assert_array_equal(legs, faces[:4])
        np.testing.assert_array_equal(panels, faces[6:10])


if __name__ == "__main__":
    unittest.main()
