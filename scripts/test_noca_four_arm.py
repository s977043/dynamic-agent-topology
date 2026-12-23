#!/usr/bin/env python3
"""Synthetic checks for the #428 four-arm design (docs/NOCA_NEMOTRON_PREREGISTRATION.md).

All records are made up. A pass shows only that the preregistered counting rules
are computable with compare_paired_blocks.compare; it is not evidence of effect.
"""
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from compare_paired_blocks import EVALUATION_SCHEMA, compare, schema_validator  # noqa: E402

ARMS = ("A", "B", "C", "D")
SCHEDULE = {"boundary-bug": "ABCD", "regression-test": "BCDA", "cli-error": "CDAB", "web-form-e2e": "DABC"}
PLANNED_ORDER = [(task, arm) for task, order in SCHEDULE.items() for arm in order]
COMPARISONS = (("A", "B"), ("B", "C"), ("B", "D"), ("C", "D"))  # (baseline, candidate)
FAILED_AFTER_START = {"timeout", "oom", "error"}
STATUSES = FAILED_AFTER_START | {"completed", "not_started", "violation"}
# (runtime, model) each arm must record. Real runs replace these with the frozen identifiers.
CONTEXT = {"A": ("current", "base"), "B": ("noca", "base"), "C": ("noca", "nemotron"), "D": ("noca", "base+nemotron")}
VALIDATOR = schema_validator(EVALUATION_SCHEMA)


def check_attempts(attempts):
    keys = Counter((a["task"], a["arm"]) for a in attempts)
    if keys != Counter(PLANNED_ORDER):
        raise ValueError("every planned task/arm needs exactly one attempt row")
    for a in attempts:
        status, evaluation = a["status"], a.get("evaluation")
        if status not in STATUSES:
            raise ValueError(f"unknown status {status!r}")
        if status == "not_started" and (evaluation or not a.get("reason")):
            raise ValueError("not_started needs a reason and no evaluation")
        if status == "violation" and not a.get("reason"):
            raise ValueError("violation needs a reason")
        if status in FAILED_AFTER_START and (not evaluation or evaluation["outcome"]["taskSuccess"]):
            raise ValueError(f"{status} after start must be recorded as a failure")
        if status == "completed" and not evaluation and not a.get("reason"):
            raise ValueError("a completed run without an evaluation needs a reason")
        if len(a.get("preflightFailures", [])) > (2 if status == "not_started" else 1):
            raise ValueError("only one preflight retry is allowed")
        if evaluation:
            if list(VALIDATOR.iter_errors(evaluation)):
                raise ValueError("evaluation does not match the schema")
            metadata, context = evaluation["metadata"], evaluation["executionContext"]
            if (metadata["scenario"], metadata["blockId"], metadata["condition"]) != (a["task"], a["task"], a["arm"]):
                raise ValueError("evaluation does not belong to this attempt")
            if status != "violation" and (context["runtime"], context["model"]) != CONTEXT[a["arm"]]:
                raise ValueError("unrecorded runtime or model must be a violation")
    by_key = {(a["task"], a["arm"]): a for a in attempts}
    stopped = False
    for key in PLANNED_ORDER:
        if stopped and by_key[key]["status"] != "not_started":
            raise ValueError("no attempt may start after a violation")
        stopped = stopped or by_key[key]["status"] == "violation"


def outcomes(result):
    counts = dict.fromkeys(("win", "loss", "tie", "bothFail"), 0)
    for block in result["pairedBlocks"]:
        base, cand = block["baseline"]["taskSuccess"], block["candidate"]["taskSuccess"]
        counts["tie" if base and cand else "bothFail" if not base and not cand else "win" if cand else "loss"] += 1
    return counts


def usable(attempt):
    return attempt.get("evaluation") if attempt["status"] != "violation" else None


def cost_per_success(rows):
    successes = sum(bool(usable(a) and usable(a)["outcome"]["taskSuccess"]) for a in rows)
    costs = [a.get("cost") for a in rows if a["status"] != "not_started"]
    if not successes or any(cost is None for cost in costs):
        return None
    return sum(costs) / successes


def summarize(attempts):
    check_attempts(attempts)
    evaluations = [usable(a) for a in attempts if usable(a)]
    complete = {task for task in SCHEDULE
                if sum(e["metadata"]["blockId"] == task for e in evaluations) == len(ARMS)}
    pairs = {}
    for base, cand in COMPARISONS:
        spec = {"metadata": {"name": "SYNTHETIC-428"},
                "spec": {"conditions": [{"id": base}, {"id": cand}], "controls": {}}}
        rows = [e for e in evaluations if e["metadata"]["condition"] in (base, cand)]
        pairs[base + cand] = {
            name: compare([e for e in rows if (e["metadata"]["blockId"] in complete) == in_complete],
                          spec, base, cand, {})
            for name, in_complete in (("complete", True), ("reference", False))}
    return {
        "planned": len(attempts),
        "started": sum(a["status"] != "not_started" for a in attempts),
        "completed": sum(a["status"] == "completed" for a in attempts),
        "evaluable": len(evaluations),
        "violations": sum(a["status"] == "violation" for a in attempts),
        "completeBlocks": sorted(complete),
        "failuresAndMissing": [(a["task"], a["arm"], a["status"], a.get("reason"))
                               for a in attempts if a["status"] != "completed" or not a.get("evaluation")],
        "pairs": pairs,
        "costPerSuccess": {arm: cost_per_success([a for a in attempts if a["arm"] == arm]) for arm in ARMS},
    }


def evaluation(task, arm, success):
    runtime, model = CONTEXT[arm]
    return {
        "apiVersion": "dat/v1alpha1", "kind": "RunEvaluation",
        "metadata": {"runId": f"synthetic-{task}-{arm}", "experiment": "SYNTHETIC-428", "scenario": task,
                     "condition": arm, "blockId": task},
        "executionContext": {"runtime": runtime, "model": model},
        "outcome": {"taskSuccess": success, "regressionDetected": False,
                    "acceptanceCriteriaPassed": int(success), "acceptanceCriteriaTotal": 1},
        "collaboration": {"topologyAdherence": None, "boundaryViolations": 0, "handoffFailures": 0,
                          "humanInterventions": 0},
        "evidence": {"requiredGates": 1, "passedGates": int(success), "completeness": 1},
        "efficiency": {"agentInvocations": 1, "coordinationTransitions": 0, "wallClockMs": 1},
        "verdict": "pass" if success else "fail",
    }


def attempts_with(overrides=None, failing=()):
    rows = []
    for task, arm in PLANNED_ORDER:
        row = {"task": task, "arm": arm, "status": "completed", "cost": 2,
               "evaluation": evaluation(task, arm, (task, arm) not in failing)}
        row.update((overrides or {}).get((task, arm), {}))
        rows.append(row)
    return rows


def check(condition, reason):
    if not condition:
        raise AssertionError(reason)


def check_rejected(attempts, message):
    try:
        summarize(attempts)
    except ValueError as error:
        check(message in str(error), f"rejected for another reason than {message!r}: {error}")
    else:
        raise AssertionError(f"accepted although expected: {message}")


# The order fixed in #428; each arm takes each position once.
check(list(SCHEDULE.values()) == ["ABCD", "BCDA", "CDAB", "DABC"], "order differs from #428")
check(all(sorted(order[i] for order in SCHEDULE.values()) == list(ARMS) for i in range(4)), "positions unbalanced")

# All 16 planned runs, with one win, one loss, one tie and one both-fail block for A->B.
result = summarize(attempts_with(failing={("boundary-bug", "A"), ("regression-test", "B"),
                                          ("web-form-e2e", "A"), ("web-form-e2e", "B")}))
check((result["planned"], result["started"], result["completed"], result["evaluable"]) == (16, 16, 16, 16), "counts")
check(outcomes(result["pairs"]["AB"]["complete"]) == {"win": 1, "loss": 1, "tie": 1, "bothFail": 1}, "A->B outcomes")
check(all(p["complete"]["pairedBlockCount"] == 4 and p["reference"]["pairedBlockCount"] == 0
          for p in result["pairs"].values()), "complete blocks")
check(result["costPerSuccess"]["A"] == 4, "failed attempts stay in the numerator")

# Unequal counts, so reversing win/loss, tie/bothFail or baseline/candidate fails.
result = summarize(attempts_with(failing={("boundary-bug", "A"), ("regression-test", "A")}))
check(outcomes(result["pairs"]["AB"]["complete"]) == {"win": 2, "loss": 0, "tie": 2, "bothFail": 0}, "direction")

# D cannot start on one task; C times out; B hits OOM; D crashes; one completed run is never judged.
result = summarize(attempts_with({
    ("boundary-bug", "D"): {"status": "not_started", "reason": "D route unsupported", "evaluation": None,
                            "preflightFailures": ["route", "route"]},
    ("regression-test", "A"): {"evaluation": None, "reason": "QA evidence lost"},
    ("cli-error", "C"): {"status": "timeout", "evaluation": evaluation("cli-error", "C", False)},
    ("web-form-e2e", "B"): {"status": "oom", "evaluation": evaluation("web-form-e2e", "B", False),
                            "preflightFailures": ["endpoint"]},
    ("web-form-e2e", "D"): {"status": "error", "evaluation": evaluation("web-form-e2e", "D", False)},
}))
check((result["planned"], result["started"], result["completed"], result["evaluable"]) == (16, 15, 12, 14), "counts")
check(result["completeBlocks"] == ["cli-error", "web-form-e2e"], "incomplete blocks leave the main tally")
check(outcomes(result["pairs"]["BC"]["complete"]) == {"win": 1, "loss": 1, "tie": 0, "bothFail": 0},
      "timeout and OOM count as failures")
check([result["pairs"][p]["reference"]["pairedBlockCount"] for p in ("AB", "BC", "BD", "CD")] == [1, 2, 1, 1],
      "reference pairs come only from incomplete blocks")
check(result["failuresAndMissing"] == [
    ("boundary-bug", "D", "not_started", "D route unsupported"),
    ("regression-test", "A", "completed", "QA evidence lost"),
    ("cli-error", "C", "timeout", None),
    ("web-form-e2e", "D", "error", None),
    ("web-form-e2e", "B", "oom", None),
], "every failure and gap is listed with its reason")
check(result["costPerSuccess"]["A"] == 8 / 3, "a started run without an evaluation still costs")

# A violating run is never a win or a loss, and everything planned after it stays unstarted.
swapped = evaluation("web-form-e2e", "B", True)
swapped["executionContext"]["model"] = "unrecorded"
violation = {"status": "violation", "reason": "unrecorded model", "evaluation": swapped}
skipped = {"status": "not_started", "reason": "stopped", "evaluation": None}
stop = {("web-form-e2e", "B"): violation, ("web-form-e2e", "C"): skipped}
result = summarize(attempts_with(stop))
check((result["started"], result["evaluable"], result["violations"]) == (15, 14, 1), "violation counts")
check(result["completeBlocks"] == ["boundary-bug", "cli-error", "regression-test"], "violating block is incomplete")
check(result["pairs"]["AB"]["reference"]["pairedBlockCount"] == 0, "violating run was paired")
check(result["costPerSuccess"]["B"] == 8 / 3, "violating run costs but is not a success")

# Cost: unknown cost or zero success is not computable.
result = summarize(attempts_with({("cli-error", "A"): {"cost": None}}, failing={(t, "B") for t in SCHEDULE}))
check(result["costPerSuccess"]["A"] is None and result["costPerSuccess"]["B"] is None, "cost must not be filled")

# Negative cases.
rows = attempts_with()
check_rejected(rows[:-1], "exactly one attempt row")
check_rejected(rows + rows[:1], "exactly one attempt row")
key = ("cli-error", "C")
check_rejected(attempts_with({key: {"status": "skipped"}}), "unknown status")
check_rejected(attempts_with({key: {"status": "not_started", "reason": "r"}}), "not_started needs a reason")
check_rejected(attempts_with({key: {"status": "not_started", "evaluation": None}}), "not_started needs a reason")
for status in ("timeout", "oom", "error"):
    check_rejected(attempts_with({key: {"status": status}}), "recorded as a failure")
    check_rejected(attempts_with({key: {"status": status, "evaluation": None}}), "recorded as a failure")
check_rejected(attempts_with({key: {"evaluation": None}}), "without an evaluation needs a reason")
check_rejected(attempts_with({key: {"preflightFailures": ["a", "b"]}}), "one preflight retry")
check_rejected(attempts_with({key: {"status": "not_started", "reason": "r", "evaluation": None,
                                    "preflightFailures": ["a", "b", "c"]}}), "one preflight retry")
check_rejected(attempts_with({key: {"evaluation": {**evaluation(*key, True), "verdict": "maybe"}}}), "schema")
check_rejected(attempts_with({key: {"evaluation": evaluation("cli-error", "D", True)}}), "does not belong")
check_rejected(attempts_with({key: {"evaluation": evaluation("boundary-bug", "C", True)}}), "does not belong")
for arm in ARMS:
    for field in ("runtime", "model"):
        wrong = evaluation("cli-error", arm, True)
        wrong["executionContext"][field] = "unrecorded"
        check_rejected(attempts_with({("cli-error", arm): {"evaluation": wrong}}), "unrecorded runtime or model")
check_rejected(attempts_with({("web-form-e2e", "B"): violation}), "after a violation")
check_rejected(attempts_with({**stop, ("web-form-e2e", "B"): {**violation, "reason": None}}), "violation needs")

print("noca four-arm synthetic checks passed")
