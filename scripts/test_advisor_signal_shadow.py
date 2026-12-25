"""#93 offline paired replay. --csv prints synthetic counts per 100 tasks.

F = observed failed check, U = reported uncertainty, S = two flat progress
observations (possible without failed checks). These signals can overlap.
Only the scorer sees the scripted outcomes. No model or runtime policy.
"""
import csv
import sys
import unittest
from itertools import product

from test_advisor_shadow import Case, replay

# Signal frequencies are assumptions, not independent observations.
# Shift only helpful cases to isolate sensitivity to missed opportunities.
HELP = {
    "failure_visible": {"FUS": 10, "FU": 6, "F": 4},
    "uncertainty_visible": {"FUS": 10, "FU": 6, "U": 4},
    "stall_visible": {"FUS": 10, "FS": 6, "S": 4},
    "blind_spot": {"FUS": 10, "FU": 6, "": 4},
}
COMMON = (
    (Case(1, 0), {"FUS": 1, "FU": 1, "F": 4, "": 4}),
    (Case(1, 1), {"F": 10, "U": 6, "S": 2, "": 32}),
    (Case(0, 0), {"FU": 4, "F": 4, "": 2}),
    (Case(0, None), {"F": 6, "U": 2, "S": 2}),
)
ARMS = ("none", "always", "F", "U", "S")


def counts(mix, arm):
    if arm not in ARMS:
        raise ValueError(arm)
    tp = fp = fn = tn = wins = regressions = 0
    for case, weights in ((Case(0, 1), HELP[mix]), *COMMON):
        without = replay(case, "none").score
        with_advice = replay(case, "always").score
        for signals, n in weights.items():
            call = arm == "always" or arm in signals
            helpful = with_advice > without
            tp += n * (call and helpful)
            fp += n * (call and not helpful)
            fn += n * (not call and helpful)
            tn += n * (not call and not helpful)
            score = with_advice if call else without
            wins += n * score
            regressions += n * (score < without)
    return tp, fp, fn, tn, wins, regressions


def sweep():
    for mix in HELP:
        reference = counts(mix, "always")
        for arm in ARMS:
            tp, fp, fn, tn, wins, losses = counts(mix, arm)
            n = tp + fp + fn + tn
            calls = tp + fp
            for gate, advice in product((0, 1, 2, 3), (2, 3, 5, 10)):
                decision_cost = n * gate if arm in ("F", "U", "S") else 0
                cost = decision_cost + calls * advice
                quality = wins >= reference[4] and losses <= reference[5]
                yield dict(mix=mix, arm=arm, gate=gate, advice=advice, tasks=n,
                           tp=tp, fp=fp, fn=fn, tn=tn, accuracy=(tp + tn) / n,
                           precision=tp / calls if calls else None, recall=tp / (tp + fn),
                           success=wins / n, regression=losses / n, calls=calls,
                           decision_cost=decision_cost, total=cost, savings=n * advice - cost,
                           aggregate_ok=quality, paired_ok=quality and fn == 0,
                           paired_saving=quality and fn == 0 and cost < n * advice)


class SignalTests(unittest.TestCase):
    def test_controls(self):
        for mix in HELP:
            self.assertEqual(counts(mix, "none"), (0, 0, 20, 80, 60, 0))
            self.assertEqual(counts(mix, "always"), (20, 80, 0, 0, 70, 10))

    def test_reference(self):
        self.assertEqual(counts("failure_visible", "F"), (20, 30, 0, 50, 74, 6))
        self.assertEqual(counts("failure_visible", "U"), (16, 14, 4, 66, 74, 2))
        self.assertEqual(counts("failure_visible", "S"), (10, 5, 10, 75, 69, 1))

    def test_paired_savings(self):
        rows = list(sweep())
        self.assertEqual(len(rows), 320)
        expected = {"F": ("failure_visible", 50), "U": ("uncertainty_visible", 66),
                    "S": ("stall_visible", 75)}
        for row in rows:
            if row["arm"] not in expected:
                self.assertFalse(row["paired_saving"])
                continue
            mix, skipped = expected[row["arm"]]
            self.assertEqual(row["paired_saving"], row["mix"] == mix and
                             100 * row["gate"] < skipped * row["advice"])

    def test_offsetting_losses(self):
        row = next(r for r in sweep() if r["mix"] == "blind_spot" and r["arm"] == "U"
                   and r["gate"] == 1 and r["advice"] == 3)
        self.assertTrue(row["aggregate_ok"])
        self.assertFalse(row["paired_ok"])
        self.assertEqual((row["fn"], row["total"]), (4, 190))


if __name__ == "__main__":
    if sys.argv[1:] == ["--csv"]:
        rows = list(sweep())
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    else:
        unittest.main()
