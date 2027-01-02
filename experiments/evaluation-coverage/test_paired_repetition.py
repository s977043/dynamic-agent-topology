import unittest

from paired_repetition import compare


class PairedRepetitionTests(unittest.TestCase):
    def test_pairing_excludes_partial_case_and_resamples_case_differences(self):
        cases = [
            {"case": "gain", "baseline": [False] * 3, "candidate": [True] * 3},
            {"case": "loss", "baseline": [True] * 3, "candidate": [False] * 3},
            {"case": "missing", "baseline": [False] * 3, "candidate": [True, True, None]},
        ]
        result = compare(cases)
        self.assertEqual(result, compare(list(reversed(cases))))
        self.assertEqual(result["excluded_missing_arms"], {"missing": ["candidate"]})
        self.assertEqual(result["complete_pairs"], 2)
        self.assertEqual(result["mean_difference"], 0)
        self.assertEqual(result["bootstrap_95_percent_interval"], [-1, 1])

    def test_zero_or_one_complete_pair_has_no_interval(self):
        self.assertIsNone(compare([])["mean_difference"])
        result = compare([{"case": "one", "baseline": [False] * 3, "candidate": [True] * 3}])
        self.assertEqual(result["mean_difference"], 1)
        self.assertIsNone(result["bootstrap_95_percent_interval"])
        self.assertTrue(result["interval_unavailable_reason"])

    def test_rejects_duplicates_and_invalid_outcomes(self):
        case = {"case": "dup", "baseline": [False] * 3, "candidate": [True] * 3}
        with self.assertRaisesRegex(ValueError, "duplicate"):
            compare([case, case])
        with self.assertRaisesRegex(ValueError, "boolean"):
            compare([{**case, "candidate": [1, True, False]}])


if __name__ == "__main__":
    unittest.main()
