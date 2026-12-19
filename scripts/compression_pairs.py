"""Offline input compression experiment (#385). No model or real billing."""
import json
from dataclasses import dataclass

from review_pairs import compare_reviews

PROTOCOL = dict(version="lines-v1", model="marker-v1", permissions="none",
                limit=32, repeats=3, unit="syntheticMicros", tokens="whitespace-estimate")
MODES = ("full", "summary", "related")


@dataclass(frozen=True)
class Case:
    lines: tuple[str, ...]
    critical_new: frozenset[str]
    critical_known: frozenset[str]
    other: frozenset[str] = frozenset()
    fault: str = ""


EMPTY = frozenset()
CASES = {
    "recover": Case(("summary !minor", "related !new", "detail more information"),
                    frozenset({"new"}), EMPTY, frozenset({"minor"})),
    "known": Case(("summary !new", "detail !old"), frozenset({"new"}), frozenset({"old"})),
    "clean": Case(("summary !noise", "detail safe"), EMPTY, EMPTY),
    "timeout": Case(("summary !new", "detail more"), frozenset({"new"}), EMPTY, fault="timeout"),
    "unknown_cost": Case(("summary !new", "detail more"), frozenset({"new"}), EMPTY, fault="cost"),
}


def observe(case, mode, repeat):
    lines = [line for line in case.lines if mode == "full" or line.startswith("summary ")
             or (mode == "related" and line.startswith("related "))]
    words = " ".join(lines).split()
    if len(words) > PROTOCOL["limit"]:
        raise ValueError("input exceeds fixed limit")
    # First summary trial times out twice, including its one retry.
    timeout = case.fault == "timeout" and mode == "summary" and repeat == 0
    attempts = 2 if timeout else 1
    tokens = len(words) * attempts
    cost = tokens * 2 + int(mode != "full")
    if case.fault == "cost" and mode == "summary" and repeat == 0:
        cost = None
    findings = None if timeout else {word[1:] for word in words if word.startswith("!")}
    return findings, tokens, cost


def evaluate(case):
    critical = case.critical_new | case.critical_known
    oracle = critical | case.other
    if case.critical_new & case.critical_known or critical & case.other:
        raise ValueError("ambiguous oracle")
    results = {}
    for mode in MODES:
        rows = [observe(case, mode, i) for i in range(PROTOCOL["repeats"])]
        passes = [None if ids is None else sorted(ids & oracle) for ids, _, _ in rows]
        if mode == "full":
            baseline = passes
        _, delta = compare_reviews(baseline, passes, oracle, critical)
        complete = delta["status"] == "COMPLETE"
        found = set().union(*passes) if complete else None
        costs = [cost for _, _, cost in rows]
        lost_new = sorted(set(delta["lost"]) & case.critical_new) if complete else None
        results[mode] = dict(
            detected=len(found) if complete else None, total=len(oracle),
            recall=len(found) / len(oracle) if complete and oracle else None,
            lost=delta.get("lost"), missedCritical=delta.get("missed_critical"),
            lostNewCritical=lost_new,
            falsePositives=len(set().union(*(ids - oracle for ids, _, _ in rows))) if complete else None,
            inputTokens=sum(row[1] for row in rows),
            totalCost=None if None in costs else sum(costs),
            status=("INCONCLUSIVE" if not complete else "REGRESSION" if lost_new
                    else "INCONCLUSIVE" if None in costs else "OBSERVED"))
    return results


if __name__ == "__main__":
    print(json.dumps({"protocol": PROTOCOL, "development": {
        name: evaluate(case) for name, case in CASES.items()}, "final": "NOT_RUN"}, indent=2))
