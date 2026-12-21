"""#93 public synthetic replay. No model calls, Run artifacts or policy changes.

Each row starts after the same worker checkpoint. Incremental costs are
one unit per conditional decision and three per consultation (even refusal).
Scores and advice are scripted counterfactuals, never estimates of efficacy.
"""
from dataclasses import dataclass
import unittest

from compare_paired_blocks import block_problems

ARMS = ("none", "always", "conditional")
CALL_COST = 3


@dataclass(frozen=True)
class Case:
    baseline: int
    advice: int | None  # None means refusal
    failures: int = 0
    uncertain: bool = False
    evidence: bool = True
    budget: int = 4


CASES = {
    "simple": Case(1, 1),
    "design": Case(0, 1, uncertain=True),
    "first_failure": Case(0, 1, failures=1),
    "stall": Case(0, 0, failures=2),
    "wrong": Case(1, 0, uncertain=True),
    "refusal": Case(0, None, failures=1),
    "missing": Case(0, 1, uncertain=True, evidence=False),
    "exhausted": Case(0, 1, failures=2, budget=0),
}


@dataclass(frozen=True)
class Result:
    score: int | None
    status: str
    cost: int
    called: bool = False


def replay(case, arm):
    if arm not in ARMS or case.budget < 0:
        raise ValueError("invalid arm or budget")
    if not case.evidence:
        return Result(None, "missing", 0)
    if arm == "none":
        return Result(case.baseline, "baseline", 0)
    cost = 0
    if arm == "conditional":
        if case.budget < 1:
            return Result(case.baseline, "exhausted", 0)
        cost = 1
        if not (case.failures > 0 or case.uncertain):
            return Result(case.baseline, "skip", cost)
    cost += CALL_COST
    if cost > case.budget:
        return Result(case.baseline, "exhausted", cost - CALL_COST)
    if case.advice is None:
        return Result(case.baseline, "refused", cost, True)
    # Retain a harmful simulated outcome so the comparison exposes regressions.
    return Result(case.advice, "answered", cost, True)


def summarize(blocks):
    totals = {arm: [0, 0, 0, 0] for arm in ARMS}
    excluded = 0
    for rows in blocks:
        runs = [{"metadata": {"condition": arm}, "executionContext": {}} for arm, _ in rows]
        if block_problems(runs, set(ARMS), {}) or any(r.score is None for _, r in rows):
            excluded += 1
            continue
        baseline = dict(rows)["none"].score
        for arm, result in rows:
            values = (result.score, int(result.score < baseline), int(result.called), result.cost)
            totals[arm] = [a + b for a, b in zip(totals[arm], values)]
    return excluded, totals


class AdvisorTests(unittest.TestCase):
    def test_trigger(self):
        self.assertEqual(replay(CASES["simple"], "conditional"), Result(1, "skip", 1))
        for name in ("design", "first_failure", "stall"):
            self.assertTrue(replay(CASES[name], "conditional").called)
        for case in CASES.values():
            for arm in ARMS:
                result = replay(case, arm)
                self.assertLessEqual(result.cost, case.budget)
                self.assertEqual(result.called, case.evidence and case.budget > 0 and
                                 (arm == "always" or (arm == "conditional" and case != CASES["simple"])))

    def test_boundaries(self):
        case = Case(1, 0, failures=1, budget=3)
        self.assertEqual(replay(case, "conditional"), Result(1, "exhausted", 1))
        self.assertEqual(replay(case, "always"), Result(0, "answered", 3, True))
        self.assertEqual(replay(CASES["refusal"], "conditional"), Result(0, "refused", 4, True))
        self.assertEqual(replay(CASES["wrong"], "conditional"), Result(0, "answered", 4, True))

    def test_incomplete(self):
        rows = [(arm, replay(CASES["simple"], arm)) for arm in ARMS]
        missing = ("always", replay(CASES["missing"], "always"))
        self.assertEqual(summarize([rows[:-1], rows + rows[:1], [rows[0], missing, rows[2]]]),
                         (3, {arm: [0] * 4 for arm in ARMS}))

    def test_paired_totals(self):
        blocks = [[(arm, replay(case, arm)) for arm in ARMS] for case in CASES.values()]
        # successes, regressions against none, calls, incremental units
        self.assertEqual(summarize(blocks), (1, {
            "none": [2, 0, 0, 0],
            "always": [3, 1, 6, 18],
            "conditional": [3, 1, 5, 21],
        }))


if __name__ == "__main__":
    unittest.main()
