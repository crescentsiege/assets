"""The region survey must keep dark cloth and merge diagonal neighbours."""
import unittest
from PIL import Image, ImageDraw

from visibility import components


class Visibility(unittest.TestCase):
    def test_single_channel(self):
        image = Image.new('RGB', (18, 12), (9, 8, 7))
        draw = ImageDraw.Draw(image)
        draw.rectangle((2, 1, 5, 4), (9, 8, 8))
        draw.rectangle((6, 5, 7, 6), (9, 8, 6))
        draw.rectangle((9, 6, 13, 8), (9, 9, 7))
        self.assertEqual(components(image), [[20, 2, 1, 7, 6]])
        self.assertEqual(components(image, 15)[1], [15, 9, 6, 13, 8])

    def test_joined_twice(self):
        image = Image.new('RGB', (12, 12))
        draw = ImageDraw.Draw(image)
        draw.rectangle((2, 2, 6, 6), outline='white')
        draw.point((11, 11), 'white')
        self.assertEqual(components(image, 1), [[16, 2, 2, 6, 6], [1, 11, 11, 11, 11]])

    def test_empty(self):
        self.assertFalse(components(Image.new('RGBA', (20, 20))))


if __name__ == '__main__':
    unittest.main()
