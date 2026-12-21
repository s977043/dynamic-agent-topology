"""#93/#347. Synthetic prefix replay. No actual model or runtime changes."""
import json
import sys
import unittest

from test_retry_budget_shadow import trial

# Each row has R/BC/B/C scores and separate mock diagnostics observed
# after BC and B. A new clue permits one further probe. No task ID input.
GROUPS = {
    "early": [((3, 0, 0, 0), "00"), ((0, 3, 0, 0), "00"),
              ((0, 0, 3, 0), "10"), ((0, 0, 0, 0), "00"),
              ((0, 0, -1, 0), "00"), ((0, 0, 0, -1), "00")],
    "late": [((0, 0, 3, 0), "10"), ((0, 0, 0, 3), "11"),
             ((0, 0, 0, 4), "10"), ((0, 0, 0, 0), "11"),
             ((0, 3, 0, 0), "00"), ((0, 0, 4, 0), "00")],
    "noisy": [((0, 0, -1, 0), "10"), ((0, 0, 0, -1), "11"),
              ((0, 0, 3, 0), "00"), ((0, 0, 0, 3), "01"),
              ((0, 0, 0, 0), "10"), ((0, 3, 0, 0), "00")],
}


def adaptive(scores, signals):
    # trial evaluates a deterministic prefix from scratch for accounting.
    # Common probes in nested prefixes are charged once, as in fixed arms.
    checks = 0
    for cap in (1, 2, 3):
        known = scores[:cap + 1] + (None,) * (3 - cap)
        status, trace, cost = trial(known, cap)
        if (cap == 3 or status != "exhausted" or len(trace) != cap + 2
                or known[cap] != 0):
            break
        checks += 1
        if len(signals) < cap or signals[cap - 1] != "1":
            break
    return status, trace, cost + checks, checks


def report():
    return {name: [[(*trial(scores, n), 0) for n in (1, 2, 3)]
                   + [adaptive(scores, signals)] for scores, signals in cases]
            for name, cases in GROUPS.items()}


class AdaptiveTests(unittest.TestCase):
    def test_no_lookahead(self):
        self.assertEqual(adaptive((0, 0, 3, 3), "")[2:], (32, 1))
        for future in (3, -1, None, 0):
            self.assertEqual(adaptive((0, 0, future, future), "0"),
                             ("exhausted", ["A", "R", "BC"], 32, 1))
        self.assertEqual(adaptive((0, 0, 0, 3), "11"),
                         ("success", ["A", "R", "BC", "B", "C"], 55, 2))

    def test_signal_rotation(self):
        # Keep outcomes and the distribution of signals within each group fixed.
        totals = []
        for shift in range(6):
            runs = [adaptive(scores, rows[(i + shift) % len(rows)][1])
                    for rows in GROUPS.values() for i, (scores, _) in enumerate(rows)]
            totals.append((sum(r[0] == "success" for r in runs),
                           sum(r[0] == "regression" for r in runs), sum(r[2] for r in runs)))
        self.assertEqual(totals, [(7, 2, 687), (7, 1, 641), (8, 0, 629),
                                  (6, 0, 654), (7, 2, 663), (6, 0, 643)])

    def test_stop(self):
        for score in (3, -1, 1, None):
            scores = (0, score, 3, 3)
            self.assertEqual(adaptive(scores, ""), (*trial(scores, 1), 0))

    def test_accounting(self):
        for rows in report().values():
            for row in rows:
                for _, trace, total, checks in row:
                    self.assertEqual(total, 20 + 11 * (len(trace) - 2) + checks)
                    self.assertEqual(trace, row[2][1][:len(trace)])


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
