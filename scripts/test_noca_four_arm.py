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
# (baseline, candidate): control that must match within the pair.
COMPARISONS = {("A", "B"): "sameModel", ("B", "C"): "sameRuntime",
               ("B", "D"): "sameRuntime", ("C", "D"): "sameRuntime"}
FAILED_AFTER_START = {"timeout", "oom", "error"}
CONTEXT = {"A": ("current", "base"), "B": ("noca", "base"), "C": ("noca", "nemotron"), "D": ("noca", "base+nemotron")}
VALIDATOR = schema_validator(EVALUATION_SCHEMA)


def spec(arms, control=None):
    return {"metadata": {"name": "SYNTHETIC-428"},
            "spec": {"conditions": [{"id": arm} for arm in arms],
                     "controls": {control: True} if control else {}}}


def check_attempts(attempts):
    keys = Counter((a["task"], a["arm"]) for a in attempts)
    if keys != Counter((task, arm) for task in SCHEDULE for arm in ARMS):
        raise ValueError("every planned task/arm needs exactly one attempt row")
    for a in attempts:
        status, evaluation = a["status"], a.get("evaluation")
        if status not in FAILED_AFTER_START | {"completed", "not_started"}:
            raise ValueError(f"unknown status {status!r}")
        if status == "not_started" and (evaluation or not a.get("reason")):
            raise ValueError("not_started needs a reason and no evaluation")
        if status in FAILED_AFTER_START and (not evaluation or evaluation["outcome"]["taskSuccess"]):
            raise ValueError(f"{status} after start must be recorded as a failure")
        if status == "completed" and not evaluation and not a.get("reason"):
            raise ValueError("a completed run without an evaluation needs a reason")
        if evaluation:
            VALIDATOR.validate(evaluation)
            if (evaluation["metadata"]["blockId"], evaluation["metadata"]["condition"]) != (a["task"], a["arm"]):
                raise ValueError("evaluation does not belong to this attempt")


def outcomes(result):
    counts = dict.fromkeys(("win", "loss", "tie", "bothFail"), 0)
    for block in result["pairedBlocks"]:
        base, cand = block["baseline"]["taskSuccess"], block["candidate"]["taskSuccess"]
        counts["tie" if base and cand else "bothFail" if not base and not cand else "win" if cand else "loss"] += 1
    return counts


def cost_per_success(rows):
    successes = sum(bool(a.get("evaluation") and a["evaluation"]["outcome"]["taskSuccess"]) for a in rows)
    costs = [a.get("cost") for a in rows if a["status"] != "not_started"]
    if not successes or any(cost is None for cost in costs):
        return None
    return sum(costs) / successes


def summarize(attempts):
    check_attempts(attempts)
    evaluations = [a["evaluation"] for a in attempts if a.get("evaluation")]
    complete = {task for task in SCHEDULE
                if sum(e["metadata"]["blockId"] == task for e in evaluations) == len(ARMS)}
    pairs = {}
    for (base, cand), control in COMPARISONS.items():
        rows = [e for e in evaluations if e["metadata"]["condition"] in (base, cand)]
        results = {}
        for name, subset in (("complete", [e for e in rows if e["metadata"]["blockId"] in complete]),
                             ("reference", [e for e in rows if e["metadata"]["blockId"] not in complete])):
            results[name] = compare(subset, spec((base, cand), control), base, cand, {})
        pairs[base + cand] = results
    return {
        "planned": len(attempts),
        "started": sum(a["status"] != "not_started" for a in attempts),
        "completed": sum(a["status"] == "completed" for a in attempts),
        "evaluable": len(evaluations),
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
    for task, order in SCHEDULE.items():
        for arm in order:
            row = {"task": task, "arm": arm, "status": "completed", "cost": 2,
                   "evaluation": evaluation(task, arm, (task, arm) not in failing)}
            row.update((overrides or {}).get((task, arm), {}))
            rows.append(row)
    return rows


def check(condition, reason):
    if not condition:
        raise AssertionError(reason)


def rejected(attempts):
    try:
        summarize(attempts)
    except ValueError:
        return True
    return False


# Cyclic order: each arm takes each position once.
check(all(sorted(order[i] for order in SCHEDULE.values()) == list(ARMS) for i in range(4)), "positions unbalanced")

# All 16 planned runs, with one win, one loss, one tie and one both-fail block for A->B.
result = summarize(attempts_with(failing={("boundary-bug", "A"), ("regression-test", "B"),
                                          ("web-form-e2e", "A"), ("web-form-e2e", "B")}))
check((result["planned"], result["started"], result["completed"], result["evaluable"]) == (16, 16, 16, 16), "counts")
check(outcomes(result["pairs"]["AB"]["complete"]) == {"win": 1, "loss": 1, "tie": 1, "bothFail": 1}, "A->B outcomes")
check(all(p["complete"]["pairedBlockCount"] == 4 and p["reference"]["pairedBlockCount"] == 0
          for p in result["pairs"].values()), "complete blocks")
check(result["costPerSuccess"]["A"] == 4, "failed attempts stay in the numerator")

# D cannot start on one task; C times out on another; one completed run is never judged.
timeout = {"status": "timeout", "evaluation": evaluation("cli-error", "C", False)}
result = summarize(attempts_with({
    ("boundary-bug", "D"): {"status": "not_started", "reason": "D route unsupported", "evaluation": None},
    ("cli-error", "C"): timeout,
    ("regression-test", "A"): {"evaluation": None, "reason": "QA evidence lost"},
}))
check((result["planned"], result["started"], result["completed"], result["evaluable"]) == (16, 15, 14, 14), "counts")
check(result["completeBlocks"] == ["cli-error", "web-form-e2e"], "incomplete blocks leave the main tally")
check(outcomes(result["pairs"]["BC"]["complete"]) == {"win": 0, "loss": 1, "tie": 1, "bothFail": 0},
      "timeout counts as a failure")
check(result["pairs"]["AB"]["reference"]["pairedBlockCount"] == 1, "A->B reference from boundary-bug only")
check(result["pairs"]["BC"]["reference"]["pairedBlockCount"] == 2, "B->C reference from two incomplete blocks")
check(result["pairs"]["BD"]["reference"]["pairedBlockCount"] == 1, "no B->D pair without D")
check(len(result["failuresAndMissing"]) == 3, "every failure and gap is listed")

# Cost: unknown cost or zero success is not computable.
result = summarize(attempts_with({("cli-error", "A"): {"cost": None}}, failing={(t, "B") for t in SCHEDULE}))
check(result["costPerSuccess"]["A"] is None and result["costPerSuccess"]["B"] is None, "cost must not be filled")

# A timeout recorded as success, a silent gap, or a dropped row is rejected.
check(rejected(attempts_with({("cli-error", "C"): {"status": "timeout"}})), "successful timeout accepted")
check(rejected(attempts_with({("cli-error", "C"): {"status": "not_started", "evaluation": None}})), "no reason accepted")
check(rejected(attempts_with()[:-1]), "dropped attempt accepted")

# A hidden model swap between A and B is not paired.
swapped = evaluation("cli-error", "B", True)
swapped["executionContext"]["model"] = "other"
result = summarize(attempts_with({("cli-error", "B"): {"evaluation": swapped}}))
check(result["pairs"]["AB"]["complete"]["invalidBlocks"][0]["reasons"] == ["mixes models"], "model swap paired")

print("noca four-arm synthetic checks passed")
