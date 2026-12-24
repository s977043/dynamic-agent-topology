import unittest
from unittest.mock import patch

import replay as r


class Checks(unittest.TestCase):
    def test_sample(self):
        rows = (r.HERE / "answers.txt").read_text().splitlines()
        data = r.replay(rows)
        self.assertEqual(data, r.replay(reversed(rows)))
        self.assertEqual(len(data), 48)
        for bad in (rows[1:], rows + rows[:1], [rows[0].replace(" C ", " D ")] + rows[1:],
                    [rows[0].replace("P1P2P3", "-")] + rows[1:]):
            with self.assertRaises(ValueError):
                r.replay(bad)

    def test_controls(self):
        self.assertEqual(r.score(0, "T3P0P1"), ([False, True], True))
        self.assertEqual(r.score(0, "P3P0P1"), ([False, True], False))
        with self.assertRaises(ValueError):
            r.score(0, "P1T1P2")
        with patch.object(r, "NORMAL", [lambda i: True]), self.assertRaises(ValueError):
            r.score(0, "P0P1P2")
        with patch.object(r, "CASES", [("", "000111", "", (2, 7), 3)]), self.assertRaises(ValueError):
            r.score(0, "P0P1P2")


if __name__ == "__main__":
    unittest.main()
