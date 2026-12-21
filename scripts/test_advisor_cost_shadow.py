"""#93 offline sensitivity analysis. Run with --csv for all scenarios.

Use #417's eligible decisions under its original 1+3 budget, then reprice
the same events with sufficient funds. No cap effects or shared worker costs.
Weights are synthetic frequencies, not independent empirical observations.
"""
import csv
import sys
import unittest
from itertools import product

from test_advisor_shadow import ARMS, CASES, Case, replay, summarize

HARD = ("design", "first_failure", "stall", "wrong", "refusal")
# In each stress scenario 10% of hard tasks lack an observable trigger.
STRESS = {
    "reference": None,
    "missed_help": Case(0, 1),
    "avoided_harm": Case(1, 0),
}


def workload(easy, scenario):
    # Equal hard subtype weights. Use 1000 tasks for exact integer counts.
    hard = 1000 - easy * 10
    hidden = STRESS[scenario]
    silent = hard // 10 if hidden else 0
    yield from [CASES["simple"]] * (easy * 10)
    for name in HARD:
        yield from [CASES[name]] * ((hard - silent) // len(HARD))
    if hidden:
        yield from [hidden] * silent


def counts(easy, scenario):
    cases = list(workload(easy, scenario))
    blocks = [[(arm, replay(case, arm)) for arm in ARMS] for case in cases]
    excluded, totals = summarize(blocks)
    if excluded or len(cases) != 1000 or totals["always"][2] != len(cases):
        raise ValueError("expected 1000 complete, funded blocks")
    return totals


def sweep():
    for scenario, easy in product(STRESS, (0, 20, 50, 80, 100)):
        totals = counts(easy, scenario)
        n = totals["always"][2]
        saved = n - totals["conditional"][2]
        for gate, advice in product((0, 1, 2, 3), (2, 3, 5, 10)):
            for arm, (wins, losses, calls, _) in totals.items():
                decisions = n if arm == "conditional" else 0
                cost = decisions * gate + calls * advice
                yield dict(scenario=scenario, easy_pct=easy, gate=gate, advice=advice,
                           arm=arm, tasks=n, success_pct=100 * wins / n,
                           regression_pct=100 * losses / n, calls=calls, cost=cost,
                           delta_vs_always=cost - n * advice,
                           conditional_break_even_gate=saved * advice / n)


class AdvisorCostTests(unittest.TestCase):
    def test_reference(self):
        for easy in (0, 20, 50, 80, 100):
            totals = counts(easy, "reference")
            hard = 1000 - easy * 10
            self.assertEqual(totals["none"], [1000 - 4 * hard // 5, 0, 0, 0])
            self.assertEqual(totals["always"], [1000 - 3 * hard // 5, hard // 5, 1000, 3000])
            self.assertEqual(totals["conditional"], [*totals["always"][:2], hard, 1000 + 3 * hard])

    def test_quality_risks(self):
        missed = counts(50, "missed_help")
        avoided = counts(50, "avoided_harm")
        self.assertEqual(missed["always"][:2], [730, 90])
        self.assertEqual(missed["conditional"][:2], [680, 90])
        self.assertEqual(avoided["always"][:2], [680, 140])
        self.assertEqual(avoided["conditional"][:2], [730, 90])

    def test_break_even(self):
        rows = list(sweep())
        self.assertEqual(len(rows), 3 * 5 * 4 * 4 * 3)
        for row in rows:
            if row["arm"] != "conditional":
                continue
            delta = row["delta_vs_always"]
            threshold = row["conditional_break_even_gate"]
            self.assertEqual(delta < 0, row["gate"] < threshold)
            self.assertEqual(delta == 0, row["gate"] == threshold)
            if row["gate"] == 1 and row["advice"] == 3:
                self.assertEqual(row["cost"], counts(row["easy_pct"], row["scenario"])["conditional"][3])


if __name__ == "__main__":
    if sys.argv[1:] == ["--csv"]:
        rows = list(sweep())
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    else:
        unittest.main()
