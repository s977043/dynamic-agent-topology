"""Synthetic regression cases for DAT #370."""
import unittest

from review_pairs import compare_reviews


class ReviewPairs(unittest.TestCase):
    def setUp(self):
        self.a = [["a"], ["a", "b"], ["b"]]
        self.b = [["a"], ["b"], ["c"]]

    def compare(self):
        return compare_reviews(self.a, self.b, {"a", "b", "c"}, {"b"})

    def test_prefix_and_route(self):
        repeat, route = self.compare()
        self.assertEqual(repeat["gained"], ["b"])
        self.assertEqual(route["gained"], ["c"])
        self.assertEqual(route["lost"], [])

    def test_swap(self):
        self.b[1] = ["a"]
        route = self.compare()[1]
        self.assertEqual(route["lost_critical"], ["b"])
        self.assertEqual(route["recall_delta"], 0)

    def test_missing_route(self):
        self.b[1] = None
        repeat, route = self.compare()
        self.assertEqual(repeat["gained"], ["b"])
        self.assertEqual(route["status"], "INCONCLUSIVE")

    def test_failed_baseline(self):
        self.a[2] = None
        for pair in self.compare():
            self.assertEqual(pair["status"], "INCONCLUSIVE")

    def test_clean(self):
        passes = [[], [], []]
        for pair in compare_reviews(passes, passes, set(), set()):
            self.assertIsNone(pair["recall_delta"])

    def test_unmatched(self):
        self.a[0] = ["unknown"]
        with self.assertRaises(ValueError):
            self.compare()

    def test_duplicates(self):
        self.b = [["a", "a"]] * 3
        self.assertEqual(self.compare()[1]["gained"], [])


if __name__ == "__main__":
    unittest.main()
