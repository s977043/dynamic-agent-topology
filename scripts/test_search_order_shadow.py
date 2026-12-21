"""#93: offline synthetic search-order checks. No empirical Run artifacts.

Each candidate evaluation costs one unit. A/B/C are local edits, R is a
structural edit. A score >= 3 meets the synthetic target. Negative scores
denote regression. History is supplied equally to all arms, free of charge.
"""
from itertools import combinations
import unittest

from compare_paired_blocks import block_problems

ARMS = ("B0", "S1", "S2", "S3", "blind")
PAIRS = tuple(a + b for a, b in combinations("ABC", 2))
ORDERS = {
    "B0": ("A", "R", "B", "C", *PAIRS),
    "S1": ("R", "AC", "BC", "AB", "A", "B", "C"),
    "S2": ("A", "B", "C", "R", *PAIRS),
    "blind": (*PAIRS, "R", "A", "B", "C"),
}
CASES = {
    "structure": {"R": 4},
    "local": {"B": 3},
    "synergy": {"BC": 4},
    "misleading": {"AC": 4, "BC": -1},
    "flat": {},
    "unsafe": {"BC": -1, "A": 3},
}
HISTORY = (("B", "near"), ("C", "near"))


def order(arm, history):
    if arm != "S3":
        return ORDERS[arm]
    if len(history) != 2 or any(status != "near" for _, status in history):
        return ORDERS["B0"]
    pair = "".join(sorted(key for key, _ in history))
    if pair not in PAIRS or any(key not in ("A", "B", "C") for key, _ in history):
        return ORDERS["B0"]
    return (pair, *(key for key in ORDERS["blind"] if key != pair))


def replay(arm, scores, history=HISTORY, budget=2):
    if not 0 <= budget <= len(ORDERS["B0"]):
        raise ValueError("invalid budget")
    attempts = []
    for key in order(arm, history)[:budget]:
        score = scores.get(key, 0)
        attempts.append((key, score))
        if score is None:
            return "missing", attempts
        if score < 0:
            return "regression", attempts
        if score >= 3:
            return "success", attempts
    return "exhausted", attempts


def complete(rows):
    # Internal mock rows only. The DAT helper checks arm membership and duplicates.
    runs = [{"metadata": {"condition": arm}, "executionContext": {}} for arm, _ in rows]
    return not block_problems(runs, set(ARMS), {}) and all(
        outcome != "missing" for _, outcome in rows
    )


class SearchOrderTests(unittest.TestCase):
    def test_same_space_and_cap(self):
        for arm in ARMS:
            self.assertCountEqual(order(arm, HISTORY), ORDERS["B0"])
            self.assertEqual(replay(arm, {}), ("exhausted", [(k, 0) for k in order(arm, HISTORY)[:2]]))
            self.assertEqual(replay(arm, {}, budget=0), ("exhausted", []))
            with self.assertRaises(ValueError):
                replay(arm, {}, budget=-1)

    def test_history_control(self):
        for bad in ("expired", "rejected", "unsafe", "unknown"):
            history = (("B", "near"), ("C", bad))
            self.assertEqual(order("S3", history), ORDERS["B0"])
        self.assertEqual(order("S3", HISTORY[:1] * 2), ORDERS["B0"])
        self.assertEqual(order("S3", ()), ORDERS["B0"])
        self.assertEqual(replay("S3", {"A": 2, "B": 2, "AB": 3},
                                (("A", "near"), ("B", "near")))[0], "success")

    def test_missing_and_duplicate(self):
        rows = [(arm, "success") for arm in ARMS]
        self.assertFalse(complete(rows[:-1]))
        self.assertFalse(complete(rows + rows[:1]))
        self.assertFalse(complete(rows[:-1] + [("blind", replay("blind", {"AB": None})[0])]))

    def test_paired_cases(self):
        expected = {
            "structure": "SSXXX", "local": "XXSXX", "synergy": "XXXSX",
            "misleading": "XSXRS", "flat": "XXXXX", "unsafe": "SXSRX",
        }
        codes = {"success": "S", "regression": "R", "exhausted": "X"}
        for name, scores in CASES.items():
            rows = [(arm, replay(arm, scores)[0]) for arm in ARMS]
            self.assertTrue(complete(rows))
            self.assertEqual("".join(codes[result] for _, result in rows), expected[name], name)


if __name__ == "__main__":
    unittest.main()
