"""Offline sensitivity analysis. Synthetic labels generate clues only."""
import json
import random
import sys
import unittest

from test_retry_budget_shadow import trial


def policy(bits, fallback):
    # If the two heavy features disagree, lock the original two-retry cap.
    margin = 0
    for count, (index, weight, left) in enumerate(
            [(1, 2, 5), (3, 2, 3), (0, 1, 2), (2, 1, 1), (4, 1, 0)], 1):
        margin += weight if bits[index] else -weight
        if fallback and count == 2 and not margin:
            return None, count
        if abs(margin) > left:
            return margin > 0, count


def simulate(scores, clues, method):
    if method == "fixed":
        return (*trial(scores, 2), 0)
    reads = 0
    for cap in (1, 2, 3):
        result = trial(scores[:cap+1] + (None,) * (3-cap), cap)
        if cap == 3 or result[0] != "exhausted" or scores[cap] != 0:
            break
        proceed, count = policy(clues[cap-1], method == "fallback")
        reads += count
        if proceed is None:
            return (*trial(scores, 2), reads)
        if not proceed:
            break
    return (*result, reads)


def cases(accuracy, noise):
    rng = random.Random(93)
    for second, third in [(3, 0), (0, 3), (0, -1), (-1, 0), (0, 0)]:
        for _ in range(100):
            clues = []
            for target in (3 in (second, third), third == 3):
                # Shared polarity flip per checkpoint, independent bit errors.
                label = target ^ (rng.random() < noise)
                clues.append([label == (rng.random() < accuracy) for _ in range(5)])
            yield (0, 0, second, third), clues


def report():
    data = {}
    for accuracy in (.5, .7, .9, 1.0):
        for noise in (0, .1, .3):
            rows = list(cases(accuracy, noise))
            block = {}
            for method in ("fixed", "early", "fallback"):
                outcomes, _, probes, reads = zip(*(simulate(s, b, method) for s, b in rows))
                cost, count = sum(probes), sum(reads)
                block[method] = dict(success=outcomes.count("success"),
                                     regression=outcomes.count("regression"),
                                     probes=cost, reads=count,
                                     totals=[cost + count*p for p in (0, .5, 1, 2, 4)],
                                     parity=(block["fixed"]["probes"]-cost)/count if count else None)
            data[f"{accuracy}/{noise}"] = block
    return data


class ConfidenceTests(unittest.TestCase):
    def test_rules(self):
        for n in range(32):
            b = [int(c) for c in format(n, "05b")]
            self.assertEqual(policy(b, False)[0], sum(b)+b[1]+b[3] >= 4)
            self.assertEqual(policy(b, True), (None if b[1] != b[3] else bool(b[1]), 2))

    def test_lock(self):
        for bits, reads in [([[0, 1, 0, 0, 0]], 2), ([[1]*5, [0, 1, 0, 0, 0]], 4)]:
            scores = (0, 0, 0, 3)
            self.assertEqual(simulate(scores, bits, "fallback"), (*trial(scores, 2), reads))

    def test_perfect(self):
        self.assertEqual(sum(simulate(s, b, "early")[0] == "success"
                             for s, b in cases(1, 0)), 200)


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
