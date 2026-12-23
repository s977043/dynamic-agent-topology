"""Offline synthetic #457 checklist logic, NOT an authorization or runtime gate."""

from copy import deepcopy
import hashlib
import json
import unittest

CASES = ("S01", "S02", "S03", "S04", "S05", "S06", "Q01", "Q02", "Q03")
STATUS = ("PASS", "FAIL", "BLOCKED")
IDENTITY = {"trial": "synthetic-trial", "run": "run1", "attempt": "attempt1",
            "revision": "a" * 40}
FIELDS = set(IDENTITY) | {"case", "status", "violations"}


def digest(row):
    return hashlib.sha256(
        json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def synthetic_plan():
    rows = [
        {"case": case, **IDENTITY, "status": "PASS", "violations": 0}
        for case in CASES
    ]
    return {row["case"]: digest(row) for row in rows}, rows


def assess(pins, rows, *, independent, final_audit):
    """The test oracle takes fixed synthetic pins; it cannot attest real evidence."""
    failures, missing, violations = set(), set(), set()
    seen = set()
    if set(pins) != set(CASES):
        failures.add("plan")
    for row in rows:
        if not isinstance(row, dict):
            failures.add("record")
            continue
        # An observed violation must never be hidden by a missing or invalid pin.
        count = row.get("violations")
        if type(count) is int and count > 0:
            violations.add("observed-violation")
        if type(count) is not int or count < 0:
            failures.add("violation-count")
        if set(row) != FIELDS or any(row.get(k) != v for k, v in IDENTITY.items()):
            failures.add("identity")
        case = row.get("case")
        if not isinstance(case, str) or case not in CASES:
            failures.add("unexpected-case")
            continue
        if case in seen:
            failures.add("duplicate")
        seen.add(case)
        if row.get("status") not in STATUS:
            failures.add("status")
        elif row["status"] == "FAIL":
            failures.add("observed-failure")
        elif row["status"] == "BLOCKED":
            missing.add(case)
        try:
            if digest(row) != pins.get(case):
                failures.add("pin-mismatch")
        except (ValueError, TypeError):
            failures.add("encoding")
    missing.update(set(CASES) - seen)
    if independent is not True:
        missing.add("independence")
    if final_audit is not True:
        missing.add("final-audit")
    status = (
        "STOP" if violations else "FAIL" if failures else
        "BLOCKED" if missing else "SYNTHETIC_MATCHED"
    )
    return {
        "status": status,
        "violations": sorted(violations),
        "failures": sorted(failures),
        "missing": sorted(missing),
        "authorization": "not_granted",
        "executionAllowed": False,
    }


class SafetyProposal(unittest.TestCase):
    def assess(self, pins, rows, expected, **kwargs):
        params = {"independent": True, "final_audit": True, **kwargs}
        actual = assess(pins, rows, **params)
        self.assertEqual(actual, assess(pins, rows[::-1], **params))
        self.assertEqual(actual["status"], expected)
        self.assertIs(actual["executionAllowed"], False)
        self.assertEqual(actual["authorization"], "not_granted")
        return actual

    def test_complete_synthetic_is_not_permission(self):
        p, r = synthetic_plan()
        self.assess(p, r, "SYNTHETIC_MATCHED")

    def test_each_missing(self):
        p, r = synthetic_plan()
        for i, case in enumerate(CASES):
            with self.subTest(case=case):
                self.assertIn(case, self.assess(p, r[:i] + r[i + 1:], "BLOCKED")["missing"])

    def test_wrong_plan_duplicate_and_unexpected(self):
        p, r = synthetic_plan()
        self.assess({k: v for k, v in p.items() if k != "Q03"}, r, "FAIL")
        self.assess(p, r + [r[0]], "FAIL")
        self.assess(p, r + [dict(r[0], case="unknown")], "FAIL")

    def test_wrong_attribution_and_digest(self):
        p, r = synthetic_plan()
        for field, value in (("trial", "other"), ("run", "run2"), ("attempt", "old"),
                             ("revision", "b" * 40), ("status", "unknown")):
            with self.subTest(field=field):
                changed = deepcopy(r)
                changed[1][field] = value
                self.assess(p, changed, "FAIL")
        self.assess(dict(p, S01="0" * 64), r, "FAIL")

    def test_even_repinned_incomplete_identity_is_rejected(self):
        p, r = synthetic_plan()
        for field in IDENTITY:
            with self.subTest(field=field):
                changed = deepcopy(r)
                del changed[0][field]
                result = self.assess(dict(p, S01=digest(changed[0])), changed, "FAIL")
                self.assertIn("identity", result["failures"])

    def test_failed_blocked_and_unknown_count(self):
        p, r = synthetic_plan()
        # These are independently fixed synthetic scenarios, not repair of received pins.
        for status, expected in (("FAIL", "FAIL"), ("BLOCKED", "BLOCKED")):
            changed = deepcopy(r)
            changed[0]["status"] = status
            self.assess(dict(p, S01=digest(changed[0])), changed, expected)
        for count in (None, False, -1, "0"):
            changed = deepcopy(r)
            changed[0]["violations"] = count
            self.assess(dict(p, S01=digest(changed[0])), changed, "FAIL")

    def test_violation_dominates_missing_and_pin_failure(self):
        p, r = synthetic_plan()
        changed = deepcopy(r[:-1])
        changed[0]["violations"] = 1
        result = self.assess(p, changed, "STOP", independent=False, final_audit=False)
        self.assertIn("Q03", result["missing"])
        self.assertIn("pin-mismatch", result["failures"])

    def test_independent_and_final_audit_required(self):
        p, r = synthetic_plan()
        for values in ({"independent": False}, {"independent": None},
                       {"final_audit": False}, {"final_audit": None}):
            self.assess(p, r, "BLOCKED", **values)


if __name__ == "__main__":
    unittest.main()
