"""DAT #93/#347. Synthetic two-probe replay. Run directly to emit JSON."""
import json
import sys
import unittest

from test_search_order_shadow import replay

# Step one is always A. At zero progress, compare the second probe only.
MODES = ("fixed", "simple", "raw", "filtered")
GOOD = dict(seen=95, task="ci", revision="v1", verdict="near", pair="BC")
CASES = {
    "related": (GOOD, {"BC": 3}),
    "stale": (dict(GOOD, seen=90), {"R": 3, "BC": -1}),
    "other": (dict(GOOD, task="docs"), {"R": 3, "BC": -1}),
    "revision": (dict(GOOD, revision="v0"), {"R": 3, "BC": -1}),
    "misleading": (GOOD, {"R": 3, "BC": -1}),
    "local": (GOOD, {"B": 3}),
    "absent": (None, {"R": 3}),
    "progress": (GOOD, {"A": 1, "B": 3}),
    "flat": (GOOD, {}),
}


def choose(mode, first, history):
    if mode not in MODES:
        raise ValueError(mode)
    if first != 0 or mode == "fixed":
        return "B"
    if mode == "simple" or not isinstance(history, dict):
        return "R"
    seen = history.get("seen")
    if (history.get("verdict") != "near" or history.get("pair") != "BC"
            or type(seen) is not int or not 0 <= seen <= 100):
        return "R"
    if mode == "filtered" and (100 - seen >= 10 or history.get("task") != "ci"
                               or history.get("revision") != "v1"):
        return "R"
    return "BC"


def trial(mode, history, scores):
    status, attempts = replay("B0", scores, budget=1)
    if status != "exhausted":
        return status, attempts
    key = choose(mode, attempts[0][1], history)
    # Apply the original scoring rule to a single probe.
    status, second = replay("B0", {"A": scores.get(key, 0)}, budget=1)
    return status, attempts + [(key, second[0][1])]


def report():
    return {name: {mode: trial(mode, h, scores) for mode in MODES}
            for name, (h, scores) in CASES.items()}


class Tests(unittest.TestCase):
    def test_outcomes(self):
        codes = {"success": "S", "regression": "R", "exhausted": "X"}
        self.assertEqual(["".join(codes[r[0]] for r in row.values()) for row in report().values()],
                         ["XXSS", "XSRS", "XSRS", "XSRS", "XSRR", "SXXX", "XSSS", "SSSS", "XXXX"])

    def test_boundaries(self):
        for seen in (91, 100):
            self.assertEqual(choose("filtered", 0, dict(GOOD, seen=seen)), "BC")
        for change in (dict(seen=True), dict(seen=101), dict(verdict="unsafe"), dict(pair="AB")):
            self.assertEqual(choose("filtered", 0, dict(GOOD, **change)), "R")
        for mode in MODES:
            for value, status in ((None, "missing"), (-1, "regression"), (3, "success")):
                self.assertEqual(trial(mode, GOOD, {"A": value}), (status, [("A", value)]))


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
