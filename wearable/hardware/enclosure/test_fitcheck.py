import unittest

from fitcheck import parse, separation, subtract


class FitcheckHelpersTest(unittest.TestCase):
    def test_openscad_echo_parsing(self):
        boxes, dimensions = parse(
            'ECHO: "BOX", "base", "add", "ledge", [1, 2, 3], [4, 5, 6]\n'
            'ECHO: "DERIVED", "L", 50.9, "W", 56.6\n'
        )
        self.assertEqual(boxes[("base", "add", "ledge")], ((1, 2, 3), (4, 5, 6)))
        self.assertEqual(dimensions, {"L": 50.9, "W": 56.6})

    def test_subtraction_preserves_remaining_volume(self):
        outer = ((0, 0, 0), (3, 3, 3))
        cut = ((1, 1, 1), (2, 2, 2))
        pieces = subtract(outer, cut)
        volume = sum((b[0] - a[0]) * (b[1] - a[1]) * (b[2] - a[2]) for a, b in pieces)
        self.assertEqual(volume, 26)
        self.assertTrue(all(separation(piece, cut)[1] >= 0 for piece in pieces))
        self.assertEqual(subtract(outer, outer), [])

    def test_contact_gap_and_overlap(self):
        box = ((0, 0, 0), (1, 1, 1))
        self.assertEqual(separation(box, ((1, 0, 0), (2, 1, 1)))[1], 0)
        self.assertEqual(separation(box, ((3, 0, 0), (4, 1, 1)))[1], 2)
        self.assertEqual(separation(box, box)[1], -1)


if __name__ == "__main__":
    unittest.main()
