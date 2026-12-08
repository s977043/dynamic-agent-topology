#!/usr/bin/env python3
"""Offline positive, negative, and malformed-policy checks for routing audit."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from audit_routing_states import ROOT, OTHER, audit, load_rules, main, select_first_match


BASE = [
    {"when": {"complexity": "low", "ambiguity": "low"}, "topology": "T0"},
    {"when": {"risk": "high"}, "topology": "T2"},
]


class RoutingAuditTests(unittest.TestCase):
    def test_first_match_is_preserved(self):
        self.assertEqual(
            select_first_match(BASE, {"complexity": "low", "ambiguity": "low", "risk": "high"}),
            (0, "T0"),
        )
        self.assertEqual(
            select_first_match(BASE, {"complexity": OTHER, "ambiguity": "low", "risk": "high"}),
            (1, "T2"),
        )

    def test_candidate_counterexample_is_detected(self):
        result = audit(BASE)
        self.assertEqual(result["states_checked"], 2 * 2 * 2)
        self.assertEqual(result["candidate_invariant"]["status"], "COUNTEREXAMPLE_FOUND")
        self.assertEqual(len(result["candidate_invariant"]["counterexamples"]), 1)

    def test_high_risk_first_has_no_counterexample_in_abstraction(self):
        result = audit([BASE[1], BASE[0]])
        self.assertEqual(result["candidate_invariant"]["status"], "NO_COUNTEREXAMPLE_IN_FINITE_ABSTRACTION")
        self.assertEqual(result["candidate_invariant"]["counterexamples"], [])

    def test_missing_explicit_candidate_is_undecidable_not_pass(self):
        result = audit(BASE[:1])
        self.assertEqual(result["candidate_invariant"]["status"], "NOT_EVALUATED")

    def test_repository_r0_policy_can_be_audited_without_fixing_outcome(self):
        result = audit(load_rules(ROOT / "policies/routing/R0_dynamic.yaml"))
        self.assertGreater(result["states_checked"], 0)
        self.assertEqual(sum(result["selection_counts"].values()), result["states_checked"])

    def run_main(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "policy.yaml"
            if content is not None:
                path.write_text(content, encoding="utf-8")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = main(["--policy", str(path)])
        return code, stdout.getvalue()

    def test_input_errors_exit_2(self):
        valid = {"apiVersion": "dat/v1alpha1", "kind": "RoutingPolicy", "metadata": {"name": "x"}, "rules": BASE}
        cases = {
            f"missing {key}": json.dumps({k: v for k, v in valid.items() if k != key})
            for key in ("apiVersion", "kind", "metadata")
        }
        cases["wrong kind"] = json.dumps({**valid, "kind": "EscalationPolicy"})
        cases["unknown rule key"] = json.dumps({**valid, "rules": [{**BASE[1], "unless": {"risk": "high"}}]})
        cases["empty when"] = json.dumps({**valid, "rules": [{"when": {}, "topology": "T0"}]})
        cases["deep nesting"] = "[" * 10000
        cases["missing file"] = None
        for name, content in cases.items():
            with self.subTest(name):
                self.assertEqual(self.run_main(content), (2, ""))

    def test_counterexample_exits_0(self):
        policy = {"apiVersion": "dat/v1alpha1", "kind": "RoutingPolicy", "metadata": {"name": "x"}, "rules": BASE}
        code, output = self.run_main(json.dumps(policy))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["candidate_invariant"]["status"], "COUNTEREXAMPLE_FOUND")

    def test_multiple_candidate_rules_are_not_evaluated(self):
        result = audit([BASE[1], {"when": {"risk": "high"}, "topology": "T3"}])
        self.assertEqual(result["candidate_invariant"]["status"], "NOT_EVALUATED")


if __name__ == "__main__":
    unittest.main()
