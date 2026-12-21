"""Synthetic factorial stress replay. No model or scheduler calls."""
import json
import sys
import unittest

from test_retry_budget_shadow import trial


def vote(bits, method):
    if method == "batch":
        # Two heavy signals agree => remaining weight cannot flip the vote.
        if bits[1] == bits[3]:
            return bits[1] == "1", 2
        return sum(int(bits[i]) for i in (0, 2, 4)) >= 2, 5
    if method not in ("weighted", "early"):
        raise ValueError(method)
    margin = 0
    for reads, (index, weight, remaining) in enumerate(
            [(1, 2, 5), (3, 2, 3), (0, 1, 2), (2, 1, 1), (4, 1, 0)], 1):
        margin += weight if bits[index] == "1" else -weight
        if method == "early" and abs(margin) > remaining:
            return margin > 0, reads
    return margin > 0, 5


def replay(scores, signals, method):
    if method == "fixed":
        return (*trial(scores, 2), 0)
    reads = 0
    for cap in (1, 2, 3):
        result = trial(scores[:cap+1] + (None,) * (3-cap), cap)
        if cap == 3 or result[0] != "exhausted" or scores[cap] != 0:
            break
        proceed, count = vote(signals[cap-1], method)
        reads += count
        if not proceed:
            break
    return *result, reads


def report():
    # Cross each outcome with all signal patterns, independent of future scores.
    data = {}
    for group, scores in {"second": (0, 0, 3, 0), "third": (0, 0, 0, 3),
                          "risk": (0, 0, 0, -1), "missing": (0, 0, None, 0)}.items():
        rows = []
        for n in range(32):
            signals = (format(n, "05b"), format((13*n+7) % 32, "05b"))
            rows.append({m: replay(scores, signals, m)
                         for m in ("fixed", "weighted", "early", "batch")})
        data[group] = rows
    return data


class LazyTests(unittest.TestCase):
    def test_votes(self):
        for n in range(32):
            b = format(n, "05b")
            expected = b.count("1") + int(b[1]) + int(b[3]) >= 4
            for method in ("weighted", "early", "batch"):
                self.assertEqual(vote(b, method)[0], expected)

    def test_paths(self):
        for rows in report().values():
            for row in rows:
                for method in ("early", "batch"):
                    self.assertEqual(row[method][:3], row["weighted"][:3])
                self.assertLessEqual(row["early"][3], row["batch"][3])
                self.assertLessEqual(row["batch"][3], row["weighted"][3])


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
