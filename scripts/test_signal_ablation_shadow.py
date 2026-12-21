"""#93. Artificial diagnostics on #418 cases, no model or production decisions."""
import json
import sys
import unittest

from test_adaptive_shadow import GROUPS
from test_retry_budget_shadow import trial

NAMES = ("novelty", "progress", "diversity", "repeat_free", "affordable")
# Paired mock observations after BC and B: new fact (#418), fewer unresolved
# checks, different method, no repeated failure, forecast within soft allowance.
# Last four bits are invented diagnostics, not measurements or task outcomes.
EXTRA = {
    "early": ["0000/0000", "1000/0000", "1101/0101", "0110/1000", "1010/0001", "0011/1001"],
    "late": ["1010/0100", "0110/1100", "1100/1011", "0101/0111", "0000/0000", "1110/1000"],
    "noisy": ["0011/1111", "1001/0101", "0101/1011", "1010/0010", "1101/0100", "0000/0000"],
}


def allow(bits, omit, ties=False):
    # Fixed majority margin. Removed feature contributes zero, ties stop.
    if len(bits) != 5 or set(bits) - set("01"):
        return False
    margin = sum(1 if bit == "1" else -1 for name, bit in zip(NAMES, bits)
               if name != omit)
    return margin > 0 or (ties and margin == 0)


def run(scores, observations, omit="full", ties=False):
    if omit not in ("full", *NAMES):
        raise ValueError(omit)
    checks = 0
    for cap in (1, 2, 3):
        prefix = scores[:cap + 1] + (None,) * (3 - cap)
        status, trace, probes = trial(prefix, cap)
        if cap == 3 or status != "exhausted" or len(trace) != cap + 2 or prefix[cap] != 0:
            break
        checks += 1
        if not allow(observations[cap - 1], omit, ties):
            break
    # Probe costs include switches. Each active diagnostic costs one.
    return status, trace, probes, checks * (5 if omit == "full" else 4)


def report(ties=False):
    groups = {}
    for group, cases in GROUPS.items():
        rows = []
        for (scores, clues), extra in zip(cases, EXTRA[group], strict=True):
            bits = [a + b for a, b in zip(clues, extra.split("/"), strict=True)]
            rows.append({name: run(scores, bits, name, ties) for name in ("full", *NAMES)})
        groups[group] = rows
    return groups



def rotate(name, shift):
    """Rotate one diagnostic within each group, retaining five votes and fees."""
    index = NAMES.index(name)
    runs = []
    for group, cases in GROUPS.items():
        inputs = [[a + b for a, b in zip(clues, extra.split("/"), strict=True)]
                  for (_, clues), extra in zip(cases, EXTRA[group], strict=True)]
        for i, (scores, _) in enumerate(cases):
            donor = inputs[(i + shift) % len(inputs)]
            signals = [bits[:index] + other[index] + bits[index+1:]
                       for bits, other in zip(inputs[i], donor, strict=True)]
            runs.append(run(scores, signals))
    return (sum(r[0] == "success" for r in runs), sum(r[0] == "regression" for r in runs),
            sum(r[2] + r[3] for r in runs))


class Tests(unittest.TestCase):
    def test_rotation(self):
        for name in NAMES:
            self.assertEqual(rotate(name, 0), (9, 2, 785))
        self.assertEqual([sum(rotate(name, i)[0] for i in range(1, 6))
                          for name in NAMES], [40, 35, 38, 34, 44])

    def test_neutral(self):
        for i, name in enumerate(NAMES):
            for n in range(32):
                bits = format(n, "05b")
                rest = bits[:i] + bits[i+1:]
                self.assertEqual(allow(bits, name), rest.count("1") >= 3)
                self.assertEqual(allow(bits, name, True), rest.count("1") >= 2)
        self.assertFalse(allow("1111?", "full"))

    def test_stop(self):
        for v in (-1, None, 1, 3):
            self.assertEqual(run((0, v, 3, 3), [])[-1], 0)
            self.assertEqual(run((0, 0, v, 3), ["11111"])[-1], 5)
        for v in (None, -1, 0, 3):
            self.assertEqual(run((0, 0, v, v), ["00000"]), ("exhausted", ["A", "R", "BC"], 31, 5))

    def test_charges(self):
        for rows in report().values():
            for row in rows:
                for name, (_, path, cost, diagnostics) in row.items():
                    self.assertEqual(cost, 20 + 11 * (len(path) - 2))
                    self.assertIn(diagnostics, (0, 5, 10) if name == "full" else (0, 4, 8))


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
