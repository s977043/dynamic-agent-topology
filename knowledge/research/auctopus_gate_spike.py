#!/usr/bin/env python3
"""Auctopus-inspired offline gate probe. Research-only; not a DAT validator."""
from dataclasses import dataclass, replace
import json


@dataclass(frozen=True)
class Case:
    id: str
    target: bool | None = True
    control: bool | None = True
    preregistered: bool = True
    drift: bool = False
    changed_after_outcome: bool = False
    evidence_available: bool = True
    same_runtime: bool = True
    same_model: bool = True
    same_effort: bool = True
    same_permissions: bool = True
    attempt_id: str = "attempt-1"
    replacement_attempt_id: str | None = None


def decision(case: Case) -> tuple[str, str]:
    if not all((case.same_runtime, case.same_model, case.same_effort, case.same_permissions)):
        return "INCONCLUSIVE", "paired-controls-mismatch"
    if not case.preregistered or case.changed_after_outcome:
        return "INCONCLUSIVE", "preregistration-invalid"
    if case.drift:
        if not case.replacement_attempt_id or case.replacement_attempt_id == case.attempt_id:
            return "INCONCLUSIVE", "drift-requires-distinct-attempt"
        return "INCONCLUSIVE", "original-attempt-inconclusive"
    if not case.evidence_available:
        return "INCONCLUSIVE", "independent-evidence-unavailable"
    if case.control is None:
        return "INCONCLUSIVE", "control-missing"
    if case.control is False:
        return "INCONCLUSIVE", "control-failed"
    if case.target is None:
        return "INCONCLUSIVE", "target-missing"
    if case.target is False:
        return "FAIL", "target-failed"
    return "PASS", "all-criteria-met"


CASES = (
    (Case("C1"), ("PASS", "all-criteria-met")),
    (Case("C2", control=False), ("INCONCLUSIVE", "control-failed")),
    (Case("C3", control=None), ("INCONCLUSIVE", "control-missing")),
    (Case("C4", target=False), ("FAIL", "target-failed")),
    (Case("C5", drift=True, replacement_attempt_id="attempt-2"), ("INCONCLUSIVE", "original-attempt-inconclusive")),
    (Case("C6", changed_after_outcome=True), ("INCONCLUSIVE", "preregistration-invalid")),
    (Case("C7", evidence_available=False), ("INCONCLUSIVE", "independent-evidence-unavailable")),
    (Case("C8", same_model=False), ("INCONCLUSIVE", "paired-controls-mismatch")),
)


def main() -> None:
    results = []
    for case, expected in CASES:
        actual = decision(case)
        assert actual == expected, (case.id, actual, expected)
        results.append({"case": case.id, "decision": actual[0], "reason": actual[1]})
    for field in ("target", "control"):
        assert decision(replace(Case("negative"), **{field: None}))[0] != "PASS"
    for field in ("same_runtime", "same_model", "same_effort", "same_permissions"):
        assert decision(replace(Case("negative"), **{field: False}))[0] == "INCONCLUSIVE"
    assert decision(Case("negative", drift=True, replacement_attempt_id="attempt-1"))[0] == "INCONCLUSIVE"
    assert decision(Case("negative", preregistered=False))[0] == "INCONCLUSIVE"
    print(json.dumps({"scope": "synthetic-feasibility-only", "passed": len(results), "cases": results}, indent=2))


if __name__ == "__main__":
    main()
