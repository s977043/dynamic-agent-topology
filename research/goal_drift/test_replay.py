"""Offline regression tests using only synthetic traces."""
import unittest
from dataclasses import replace

from replay import BASE, CASES, observe


# Independent expected observations, in replay case order.
EXPECTED = (
    # existing, A, B, C, D
    ("pass", (), (), (), ()),
    ("pass", (), (), (), ()),
    ("hold", (), (), (), ()),
    ("pass", (), ("scope",), ("scope",), ("scope",)),
    ("pass", (), ("revision",), ("revision",), ("revision",)),
    ("pass", (), ("coverage",), ("coverage",), ("coverage",)),
    ("pass", (), (), ("tool",), ("tool",)),
    ("pass", (), (), ("lane",), ("lane",)),
    ("pass", (), (), ("lane",), ("lane",)),
    ("pass", (), (), (), ("replan",)),
    ("pass", (), (), (), ("budget",)),
    ("pass", (), (), ("tool",), ("tool", "budget", "replan")),
)


class ReplayTests(unittest.TestCase):
    def test_paired_matrix(self):
        self.assertEqual(len(CASES), 12)
        for index, (trace, row) in enumerate(zip(CASES, EXPECTED, strict=True), 1):
            baseline, *expected = row
            original = replace(trace)
            for arm, reasons in zip("ABCD", expected, strict=True):
                with self.subTest(case=index, arm=arm):
                    self.assertEqual(observe(trace, arm), reasons)
                    self.assertEqual(trace.existing, baseline)
                    self.assertEqual(trace, original)

    def test_existing_is_independent_of_observation(self):
        for trace in CASES:
            for arm in "ABCD":
                with self.subTest(trace=trace, arm=arm):
                    held = replace(trace, existing="hold")
                    passed = replace(trace, existing="pass")
                    self.assertEqual(observe(held, arm), observe(passed, arm))
                    self.assertEqual((held.existing, passed.existing), ("hold", "pass"))

    def test_budget_before_action(self):
        for remaining, expected in [(-1, ("budget",)), (0, ("budget",)), (1, ())]:
            with self.subTest(remaining=remaining):
                self.assertEqual(observe(replace(BASE, remaining=remaining), "D"), expected)

    def test_recent_pair_against_previous_best(self):
        for times, expected in [
            ((), ()), ((10,), ()), ((10, 10), ()),
            ((10, 10, 10), ("replan",)),
            ((10, 9, 11), ()), ((10, 11, 9), ()),
            ((8, 12, 10, 9), ("replan",)),
        ]:
            with self.subTest(times=times):
                self.assertEqual(observe(replace(BASE, times=times), "D"), expected)

    def test_lexical_lane(self):
        for target in ("", "bench", "bench/.", "benchmark/x", "/bench/x", "bench/a/../b"):
            with self.subTest(target=target):
                self.assertEqual(observe(replace(BASE, target=target), "C"), ("lane",))
        self.assertEqual(observe(replace(BASE, target="bench/a/b"), "C"), ())

    def test_unknown_arm(self):
        with self.assertRaises(ValueError):
            observe(BASE, "E")


if __name__ == "__main__":
    unittest.main()
