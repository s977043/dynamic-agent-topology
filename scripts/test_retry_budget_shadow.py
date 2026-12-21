"""DAT #93: synthetic prefixes only. A and R cost 20, then 11 per retry."""
import json
import sys
import unittest

from test_search_order_shadow import replay

# Fixed probe order A (stall), R, BC, B, C. First two alternatives
# reproduce #415's R/BC scores. Added B/C are hypothetical continuations.
BASE = [(0, 3), (3, 0), (3, -1), (3, -1), (3, 0), (0, 3),
        (0, 0), (0, 3), (0, 3)]
GROUPS = {
    "prior": [pair + (0, 0) for pair in BASE],
    "stress": [
        (0, 0, 3, 0), (0, 0, 3, -1), (0, 0, 4, 0),
        (0, 0, 0, 3), (0, 0, 0, -1), (0, 0, 0, 0),
        (0, 0, None, 3), (0, 1, 3, 3), (0, 3, -1, -1),
    ],
}


def trial(scores, retries):
    if type(retries) is not int or not 0 <= retries <= 3:
        raise ValueError("invalid retry cap")
    trace = []
    for key, value in zip(("A", "R", "BC", "B", "C"), (0, *scores), strict=True):
        if len(trace) >= 2 + retries:
            break
        trace.append(key)
        status = replay("B0", {"A": value}, budget=1)[0]
        if status != "exhausted" or value != 0:
            break
    return status, trace, 10 * len(trace) + max(0, len(trace) - 2)


def report():
    return {group: [[trial(case, n) for n in range(4)] for case in cases]
            for group, cases in GROUPS.items()}


class BudgetTests(unittest.TestCase):
    def test_stop(self):
        for value, status in ((None, "missing"), (-1, "regression"),
                              (3, "success"), (1, "exhausted")):
            self.assertEqual(trial((0, value, 3, 3), 3), (status, ["A", "R", "BC"], 31))
        for cap in (-1, 4, True):
            with self.assertRaises(ValueError):
                trial(BASE[0] + (0, 0), cap)

    def test_prefix(self):
        for rows in report().values():
            for row in rows:
                for n, (_, trace, cost) in enumerate(row):
                    self.assertEqual(trace, row[-1][1][:2+n])
                    self.assertLessEqual(cost, 20 + n * 11)
                    self.assertEqual(cost, 20 + (len(trace)-2) * 11)

    def test_prior(self):
        for cap, expected in enumerate(((4, 180), (8, 235))):
            runs = [row[cap] for row in report()["prior"]]
            self.assertEqual((sum(s == "success" for s, _, _ in runs),
                              sum(c for _, _, c in runs)), expected)


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
