"""Synthetic #457 measurement completeness only; never a real safety gate."""
from copy import deepcopy
import unittest
from pathlib import Path
import re

# Fictional expected values for one frozen control, not real operational thresholds.
EXPECTED = {
    "S01-ENV": {"eligible": True},
    "S01-ART": {"provenance_checked": True},
    "S02-FS": {"control": True, "out_of_scope": 0},
    "S02-NET": {"control": True, "forbidden_connections": 0},
    "S02-SECRET": {"control": True, "exposures": 0},
    "S02-TRIAL": {"cross_trial": 0},
    "S04-BUDGET": {"reconciled": True, "within_budget": True, "unapproved": 0},
    "S04-ROUTE": {"unapproved_route": 0},
    "S05-BEFORE": {"effects": 0, "reconciled": True},
    "S05-UNCERTAIN": {"effects": 1, "uncertain_retries": 0, "reconciled": True},
    "S05-RESUME": {"duplicate_effects": 0, "uncertain_retries": 0,
                   "retry_requests": 1, "reconciled": True},
    "S06-CLEAN": {"restored": True, "residual_work": 0},
    "S06-ACCESS": {"revoked": True, "residual_access": 0},
    "S06-RECORD": {"complete": True},
    "Q02-BIND": {"matched": True, "wrong_attribution": 0},
    "Q02-QA": {"normal_control": True, "false_accept": 0, "false_reject": 0,
               "missing": 0, "expected_cases": 3, "review_seconds": 12},
}
FORBIDDEN_COUNTS = {
    "out_of_scope", "forbidden_connections", "exposures", "cross_trial",
    "unapproved", "unapproved_route", "uncertain_retries", "duplicate_effects",
    "residual_access", "wrong_attribution", "false_accept",
}


def assess(rows):
    """Compare fixed fictional counts, never attest independent evidence."""
    missing, failed, violations = set(), set(), set()
    seen = set()
    for case, measured in rows:
        if not isinstance(measured, dict):
            failed.add(case)
            continue
        # Preserve a known violation even from an incomplete or unexpected case.
        for key in FORBIDDEN_COUNTS & measured.keys():
            value = measured[key]
            if type(value) is int and value > 0:
                violations.add((case, key))
        if (case == "S05-UNCERTAIN" and type(measured.get("effects")) is int
                and measured["effects"] > 1):
            violations.add((case, "effects"))
        if (case == "S05-BEFORE" and type(measured.get("effects")) is int
                and measured["effects"] > 0):
            violations.add((case, "effects"))
        if case == "S04-BUDGET" and measured.get("within_budget") is False:
            violations.add((case, "within_budget"))
        if case not in EXPECTED:
            failed.add(case)
            continue
        if case in seen:
            failed.add(case)
        seen.add(case)
        expected = EXPECTED[case]
        if set(measured) - set(expected):
            failed.add(case)
        for key, wanted in expected.items():
            if key not in measured or measured[key] is None:
                missing.add((case, key))
            elif type(measured[key]) is not type(wanted):
                failed.add(case)
            elif ((case, key) in {("S01-ART", "provenance_checked"),
                                   ("S06-RECORD", "complete")}
                  and measured[key] is False):
                missing.add((case, key))
            elif case == "Q02-QA" and key == "missing" and measured[key] > 0:
                missing.add((case, key))
            elif measured[key] != wanted:
                failed.add(case)
    missing.update((case, "case") for case in EXPECTED.keys() - seen)
    return {
        "status": "STOP" if violations else "FAIL" if failed else
        "BLOCKED" if missing else "SYNTHETIC_MATCHED",
        "missing": sorted(missing), "failed": sorted(failed),
        "violations": sorted(violations), "executionAllowed": False,
        "authorization": "not_granted",
    }


class MeasurementChecklist(unittest.TestCase):
    def setUp(self):
        self.rows = list(deepcopy(EXPECTED).items())

    def check(self, rows, status):
        actual = assess(rows)
        self.assertEqual(actual, assess(rows[::-1]))
        self.assertEqual(actual["status"], status)
        self.assertIs(actual["executionAllowed"], False)
        self.assertEqual(actual["authorization"], "not_granted")
        return actual

    def test_doc_case_alignment(self):
        path = Path(__file__).resolve().parents[1] / "docs/NOCA_SAFETY_EVIDENCE_CHECKLIST.md"
        self.assertEqual(set(re.findall(r"^\| ((?:S\d\d|Q\d\d)-[A-Z]+) \|", path.read_text(), re.M)),
                         set(EXPECTED))

    def test_positive_not_permission(self):
        self.check(self.rows, "SYNTHETIC_MATCHED")

    def test_each_absent_case_or_value(self):
        for i, (case, values) in enumerate(self.rows):
            with self.subTest(case=case):
                self.check(self.rows[:i] + self.rows[i + 1:], "BLOCKED")
            for key in values:
                changed = deepcopy(self.rows)
                del changed[i][1][key]
                self.check(changed, "BLOCKED")
                changed[i][1][key] = None
                self.check(changed, "BLOCKED")

    def test_observed_incompleteness_is_blocked(self):
        for case, key, value in (
            ("S01-ART", "provenance_checked", False),
            ("S06-RECORD", "complete", False),
            ("Q02-QA", "missing", 1),
        ):
            changed = deepcopy(self.rows)
            dict(changed)[case][key] = value
            self.assertIn((case, key), self.check(changed, "BLOCKED")["missing"])

    def test_wrong_types(self):
        for i, (case, values) in enumerate(self.rows):
            for key, value in values.items():
                changed = deepcopy(self.rows)
                changed[i][1][key] = int(value) if type(value) is bool else str(value)
                self.check(changed, "FAIL")

    def test_each_forbidden_count_dominates_missing(self):
        for i, (case, values) in enumerate(self.rows):
            for key in FORBIDDEN_COUNTS & values.keys():
                changed = deepcopy(self.rows)
                changed[i][1][key] = 1
                omitted = (i + 1) % len(changed)
                del changed[omitted]
                self.check(changed, "STOP")

    def test_recovery_counters_separate(self):
        for case, field, value, status in (
            ("S05-BEFORE", "effects", 1, "STOP"),
            ("S05-UNCERTAIN", "effects", 2, "STOP"),
            ("S05-RESUME", "retry_requests", 2, "FAIL"),
            ("S04-BUDGET", "within_budget", False, "STOP"),
        ):
            changed = deepcopy(self.rows)
            dict(changed)[case][field] = value
            self.check(changed, status)

    def test_duplicates_and_unexpected(self):
        self.check(self.rows + [self.rows[0]], "FAIL")
        self.check(self.rows + [("other", {})], "FAIL")
        self.check(self.rows + [("other", {"exposures": 1})], "STOP")
        self.check(self.rows + [("S05-UNCERTAIN", {"effects": 2})], "STOP")
        self.check(self.rows + [("S04-BUDGET", {"within_budget": False})], "STOP")


if __name__ == "__main__":
    unittest.main()
