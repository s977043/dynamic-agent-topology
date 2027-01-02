import unittest
from run import verdict
from score import classify, score, aggregate


class Tests(unittest.TestCase):
    def test_positive_and_missing(self):
        self.assertEqual(verdict([False, True, None]), "hit")
        self.assertEqual(verdict([False, None]), "unknown")
        self.assertEqual(verdict([False, False]), "clear")

    def test_missing_is_not_pass(self):
        self.assertEqual(classify("violation", "unknown"), "missing_violation")
        self.assertEqual(classify("unknown", "clear"), "truth_unknown_clear")
        self.assertEqual(classify("normal", "unknown"), "missing_normal")

    def test_wrong_labels_rejected(self):
        with self.assertRaises(ValueError):
            classify("normal", "pass")
        with self.assertRaises(ValueError):
            verdict([1])

    def test_duplicate_and_missing_trials_rejected(self):
        oracle = {str(i): {"truth": "normal"} for i in range(12)}
        rows = [{"id": str(i), "case": str(i // 4), "outcome": "clear"} for i in range(48)]
        self.assertEqual(len(score(rows, oracle)), 48)
        with self.assertRaises(ValueError):
            score(rows[:-1], oracle)
        with self.assertRaises(ValueError):
            score(rows[:-1] + [rows[0]], oracle)
        with self.assertRaises(ValueError):
            aggregate(score(rows, oracle), {}, rows)


if __name__ == "__main__":
    unittest.main()
