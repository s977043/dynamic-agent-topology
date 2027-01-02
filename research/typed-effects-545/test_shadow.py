import copy
import hashlib
import json
import unittest
from pathlib import Path

from shadow import ARMS, audit, reuse, shrink, violation, run

ROOT = Path(__file__).resolve().parent
cases = json.loads((ROOT / "cases.json").read_text())
expected = json.loads((ROOT / "expected.json").read_text())

def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()

def snapshot():
    return {
        "edges": {"test": ["fn", "environment"], "fn": ["helper"], "helper": [],
                  "environment": [], "other": []},
        "digests": {k: digest(k) for k in ("test", "fn", "helper", "environment", "other")},
        "context": {"tool": digest("tool"), "policy": digest("policy"),
                    "input": digest("input"), "authority": digest("authority")},
        "verified": True,
    }

class Tests(unittest.TestCase):
    def test_matrix(self):
        for row in cases:
            self.assertEqual([audit(row, a)["verdict"] for a in ARMS], expected[row["id"]])

    def test_no_mutation_and_all_frames(self):
        prior = copy.deepcopy(cases)
        result = run(cases, expected)
        self.assertEqual(cases, prior)
        self.assertEqual(len(result["rows"]), 48)
        self.assertEqual(len({r["id"] for r in result["rows"]}), 48)
        self.assertEqual(result["summary"]["D"]["detected"], 8)

    def test_fail_closed_shape(self):
        for key, value in [("approved", 1), ("requests", []), ("allow", None), ("revision", None)]:
            c = copy.deepcopy(cases[0]); c[key] = value
            self.assertEqual(audit(c, "D")["verdict"], "HOLD")
        with self.assertRaises(ValueError):
            audit(cases[0], "X")

    def test_missing_conflicting_observation(self):
        c = copy.deepcopy(cases[0])
        c["receipts"][0]["source"] = "agent-self-report"
        self.assertEqual(audit(c, "C")["verdict"], "HOLD")
        c["receipts"] = []
        self.assertEqual(audit(c, "C")["verdict"], "HOLD")

    def test_reuse_closure(self):
        old = snapshot()
        self.assertTrue(reuse(old, copy.deepcopy(old), "test"))
        new = copy.deepcopy(old); new["digests"]["other"] = digest("changed")
        self.assertTrue(reuse(old, new, "test"))
        new["digests"]["helper"] = digest("changed")
        self.assertFalse(reuse(old, new, "test"))

    def test_reuse_fail_closed(self):
        for mutation in (
            lambda s: s["context"].update(tool=digest("new")),
            lambda s: s["edges"]["fn"].append("other"),
            lambda s: s["edges"]["helper"].append("fn"),
            lambda s: s["edges"].pop("helper"),
            lambda s: s["digests"].pop("environment"),
            lambda s: s["digests"].update(helper="invalid"),
        ):
            old = snapshot(); new = copy.deepcopy(old); mutation(new)
            self.assertFalse(reuse(old, new, "test"))
        old = snapshot(); old["verified"] = False
        self.assertFalse(reuse(old, snapshot(), "test"))

    def test_shrink_counterexample(self):
        seq = ["inspect", "approve", "inspect", "change", "inspect", "merge", "inspect"]
        reduced = shrink(seq, violation)
        self.assertEqual(reduced, ["approve", "change", "merge"])
        self.assertTrue(violation(reduced))
        self.assertFalse(violation(reduced, fix=True))
        self.assertTrue(all(not violation(reduced[:i] + reduced[i+1:]) for i in range(len(reduced))))
        with self.assertRaises(ValueError):
            shrink(["inspect"], violation)

if __name__ == "__main__":
    unittest.main()
