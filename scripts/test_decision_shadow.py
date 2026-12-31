"""DAT #93. Synthetic strategy replay only, no production policy."""
import json
import sys
import unittest

from test_signal_ablation_shadow import EXTRA, GROUPS, run, trial


def decide(bits, method):
    if method == "weighted":
        return sum(int(b) * w for b, w in zip(bits, (1, 2, 1, 2, 1), strict=True)) >= 4, 5
    if method != "staged":
        raise ValueError(method)
    if bits[4] != "1":  # forecast
        return False, 1
    if bits[3] != "1":  # repeated failure
        return False, 2
    if bits[1] == "1":  # progress
        return True, 3
    if bits[0] != "1":  # no new fact
        return False, 4
    return bits[2] == "1", 5  # alternative method


def simulate(scores, observations, method):
    if method == "fixed":
        return (*trial(scores, 2), 0)
    if method == "majority":
        return run(scores, observations)
    reads = 0
    for cap in (1, 2, 3):
        prefix = scores[:cap+1] + (None,) * (3-cap)
        status, path, cost = trial(prefix, cap)
        if cap == 3 or status != "exhausted" or len(path) != cap+2 or prefix[cap] != 0:
            break
        proceed, count = decide(observations[cap-1], method)
        reads += count
        if not proceed:
            break
    return status, path, cost, reads


def report():
    data = {}
    for group, cases in GROUPS.items():
        rows = []
        for (scores, clues), extra in zip(cases, EXTRA[group], strict=True):
            bits = [a+b for a, b in zip(clues, extra.split("/"), strict=True)]
            rows.append({m: simulate(scores, bits, m)
                         for m in ("fixed", "majority", "weighted", "staged")})
        data[group] = rows
    return data


class Tests(unittest.TestCase):
    def test_activation(self):
        self.assertEqual(simulate((0, 0, 0, 3), ["11111", "10111"], "staged"),
                         ("success", ["A", "R", "BC", "B", "C"], 53, 8))
        for group, rows in report().items():
            for (scores, _), row in zip(GROUPS[group], rows, strict=True):
                self.assertEqual(row["staged"][:3], trial(scores, 1))

    def test_rules(self):
        for n in range(32):
            bits = format(n, "05b")
            new, progress, diverse, safe, cheap = map(int, bits)
            self.assertEqual(decide(bits, "weighted"), (bits.count("1")+progress+safe >= 4, 5))
            self.assertEqual(decide(bits, "staged")[0],
                             bool(cheap and safe and (progress or (new and diverse))))
        self.assertEqual([decide(b, "staged")[1] for b in
                          ("11110", "11101", "11111", "00011", "10111")], [1, 2, 3, 4, 5])

    def test_stop(self):
        for method in ("weighted", "staged"):
            for value in (None, -1, 1, 3):
                self.assertEqual(simulate((0, value, 3, 3), [], method)[3], 0)
                self.assertEqual(simulate((0, 0, value, 3), ["11111"], method)[1],
                                 ["A", "R", "BC", "B"])
                self.assertEqual(simulate((0, 0, value, value), ["00000"], method)[2], 31)


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
