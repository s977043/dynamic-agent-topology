import unittest
from compare import measure


class Comparison(unittest.TestCase):
    def test_pairs(self):
        row = dict(id="a", reference=["x"], shadow=["y"])
        result = measure([row], {"a": ["x", "y"], "b": []})
        self.assertEqual(result["lost"], ["a:x"])
        self.assertEqual(result["added"], ["a:y"])
        self.assertEqual(result["missing"], ["b"])
        self.assertIsNone(result["shadow"]["false_alarm_rate"])
        self.assertEqual(result["shadow"]["recall"], 0.5)

    def test_zero(self):
        row = dict(id="a", reference=[], shadow=[])
        self.assertIsNone(measure([row], {"a": []})["shadow"]["recall"])
        with self.assertRaises(ValueError):
            measure([row, row], {"a": []})
        row["shadow"] = None
        self.assertEqual(measure([row], {"a": []})["pairs"], 0)

    def test_false_alarm_and_duplicate_label(self):
        row = dict(id="a", reference=[], shadow=["review"])
        result = measure([row], {"a": []})
        self.assertEqual(result["shadow"]["false_alarm_rate"], 1)
        self.assertEqual(result["shadow"]["unexpected"], ["a:review"])
        row["shadow"].append("review")
        with self.assertRaises(ValueError):
            measure([row], {"a": []})
