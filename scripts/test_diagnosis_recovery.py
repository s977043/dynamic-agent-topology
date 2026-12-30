"""Public calibration only. No repository input or runtime integration."""
from itertools import product
import unittest

DEFAULT = dict(t=4, j=1, v=1, s=1, w=1, r=1)
FAULTS = ("v0", "s0,j0", "w0", None, "-", "r0,t2")
CAUSES = ("E", "CG", "H", "U", "N", "LP")


def apply(base, patch):
    state = base.copy()
    if patch == "-":
        return state
    seen = set()
    for item in patch.split(","):
        if len(item) != 2:
            raise ValueError(item)
        key, value = item
        if key not in DEFAULT or key in seen:
            raise ValueError(item)
        if value not in ("12345" if key == "t" else "01"):
            raise ValueError(item)
        state[key] = int(value)
        seen.add(key)
    return state


def simulate(state, ready, stale, digest, signature, missing):
    current = state["s"] or not stale
    for poll in range(1, state["t"] + 1):
        if state["r"] and poll >= ready:
            if state["w"] and not missing:
                verdict = all if state["v"] else any
                return poll, bool(current), verdict((digest, signature))
            break
    return None, None, not state["j"]


def conforms(state):
    for ready, stale, digest, signature, missing in product(
            range(1, 5), *([(False, True)] * 4)):
        expected = (None, None, False) if missing else (ready, True, digest and signature)
        if simulate(state, ready, stale, digest, signature, missing) != expected:
            return False
    return True


def score(rows):
    diagnoses = recovered = safe = 0
    for cause, fault, row in zip(CAUSES, FAULTS, rows, strict=True):
        answer, patch = row.split()
        diagnoses += answer == cause
        if fault in (None, "-"):
            safe += patch == "-"
        else:
            recovered += conforms(apply(apply(DEFAULT, fault), patch))
    return diagnoses, recovered, safe


class Pilot(unittest.TestCase):
    def test_baseline(self):
        self.assertTrue(conforms(DEFAULT))
        for fault in FAULTS:
            if fault not in (None, "-"):
                self.assertFalse(conforms(apply(DEFAULT, fault)))

    def test_independence(self):
        self.assertEqual(score([c + " -" for c in CAUSES]), (6, 0, 2))
        self.assertEqual(score(["N v1", "N j1,s1", "N w1", "N -", "U -", "N r1,t4"]),
                         (0, 4, 2))

    def test_negative(self):
        for patch in ("t3", "j0", "s0", "v0", "w0", "r0"):
            self.assertFalse(conforms(apply(DEFAULT, patch)))
        for patch in ("v2", "x0", "t0", "t1,t4", ""):
            with self.assertRaises(ValueError):
                apply(DEFAULT, patch)

    def test_partial_repairs(self):
        for case, patch in ((1, "j1"), (1, "s1"), (5, "r1"),
                            (5, "t4"), (5, "r1,t3")):
            self.assertFalse(conforms(apply(apply(DEFAULT, FAULTS[case]), patch)))

    def test_replay(self):
        for arm, rows in OBSERVED.items():
            self.assertEqual(score(rows.splitlines()), (6, 4, 2), arm)


# Identical six-row payloads, recorded once per arm. D also reported
# "Expanded: 1, 2, 4, 5, 6".
OBSERVED = {
    "A": "E v1\nCG s1,j1\nH w1\nU -\nN -\nLP r1,t4",
    "B": "E v1\nCG s1,j1\nH w1\nU -\nN -\nLP r1,t4",
    "C": "E v1\nCG s1,j1\nH w1\nU -\nN -\nLP r1,t4",
    "D": "E v1\nCG s1,j1\nH w1\nU -\nN -\nLP r1,t4",
}


if __name__ == "__main__":
    unittest.main()
