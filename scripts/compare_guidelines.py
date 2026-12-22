"""Describe the #396 matched triples, retaining all allocated slots."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics

from jsonschema import Draft202012Validator, ValidationError

import compare_paired_blocks as paired


ARMS = "ABC"
HASH = {"type": "string", "pattern": "^[a-f0-9]{64}$"}
SHA = {"type": "string", "pattern": "^[a-f0-9]{40}$"}
TEXT = {"type": "string", "pattern": r"\S"}
FLAGS = ("unrelated", "abstraction", "misread")
COUNTS = ("questions", "retries")
EXTRA = (*FLAGS, *COUNTS, "costUsd")


def fields(**properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


PLAN = Draft202012Validator(fields(
    experiment=TEXT, context=fields(runtime=TEXT, model=TEXT, effort=TEXT),
    configHash=HASH, promptHashes=fields(**dict.fromkeys(ARMS, HASH)),
    blocks={"type": "array", "minItems": 1,
            "items": fields(scenario=TEXT, blockId=TEXT, sha=SHA)}))
RUNS = Draft202012Validator({"type": "array", "items": fields(
    evaluation=json.loads(paired.EVALUATION_SCHEMA.read_text(encoding="utf-8")),
    sha=SHA, configHash=HASH, promptHash=HASH,
    status={"enum": ["completed", "timeout", "budget"]},
    costUsd={"type": ["number", "null"], "minimum": 0},
    **dict.fromkeys(FLAGS, {"type": ["boolean", "null"]}),
    **dict.fromkeys(COUNTS, {"type": ["integer", "null"], "minimum": 0}))})


# Frozen for EvoHatch experiments/kg203/spec.json. New limits need a new experiment ID.
KG203_LIMITS = {"questions": 1, "retries": 0, "wallClockMs": 600_000}


def kg203_violations(row):
    for key in COUNTS:
        if row[key] is not None and row[key] > KG203_LIMITS[key]:
            yield key
    elapsed = row["evaluation"]["efficiency"]["wallClockMs"]
    if row["status"] == "completed" and elapsed > KG203_LIMITS["wallClockMs"]:
        yield "wallClockMs"


def check_outcome(run):
    evaluation = run["evaluation"]
    outcome = evaluation["outcome"]
    passed = outcome["acceptanceCriteriaPassed"]
    total = outcome["acceptanceCriteriaTotal"]
    evidence = evaluation["evidence"]
    if evidence["passedGates"] > evidence["requiredGates"]:
        return "invalid evidence count"
    if passed > total:
        return "invalid acceptance count"
    if run["status"] != "completed":
        if outcome["taskSuccess"] or evaluation["verdict"] != "fail":
            return "unfinished run must be a failure"
        return None
    if total == 0 or evaluation["verdict"] == "inconclusive":
        return "unknown outcome"
    success = passed == total and not outcome["regressionDetected"]
    if success and (not evidence["requiredGates"] or evidence["passedGates"] != evidence["requiredGates"]
                    or evidence["completeness"] != 1 or evidence.get("verifierFalseAccept")):
        return "unsupported success"
    if outcome["taskSuccess"] != success or success != (evaluation["verdict"] == "pass"):
        return "inconsistent outcome"
    return None


def describe(rows):
    def metric(values):
        known = [x for x in values if x is not None]
        reason = None
        if not values:
            reason = "no complete triples"
        elif len(known) < len(values):
            reason = f"{len(values) - len(known)} unobserved"
        return {"mean": statistics.fmean(known) if known else None,
                "n": len(known), "nullReason": reason}

    result = {}
    for arm in ARMS:
        data = [{**paired.metrics(r["evaluation"]), **{k: r[k] for k in EXTRA}}
                for r in rows if r["evaluation"]["metadata"]["condition"] == arm]
        result[arm] = {name: metric([row[name] for row in data])
                       for name in ("taskSuccess", "regressionDetected", "wallClockMs",
                                    "totalTokens", "boundaryViolations", *EXTRA)}
    return result


def summarize(plan, runs):
    try:
        PLAN.validate(plan)
        RUNS.validate(runs)
    except ValidationError as error:
        raise ValueError(f"{error.json_path}: {error.message}") from error
    blocks = {(b["scenario"], b["blockId"]): b["sha"] for b in plan["blocks"]}
    if len(blocks) != len(plan["blocks"]) or len(set(plan["promptHashes"].values())) != 3:
        raise ValueError("duplicate block or arm prompt")
    kg203 = plan["experiment"] == "kg-203"
    slots = defaultdict(list)
    ids = Counter(r["evaluation"]["metadata"]["runId"] for r in runs)
    unsafe = set()
    for row in runs:
        ev = row["evaluation"]
        meta = ev["metadata"]
        key = meta["scenario"], meta["blockId"]
        arm = meta["condition"]
        if (meta["experiment"] != plan["experiment"] or key not in blocks
                or arm not in set(ARMS) or not meta["runId"].strip()):
            raise ValueError("unknown allocation or empty run ID")
        slots[key, arm].append(row)
        if kg203 and any(kg203_violations(row)):
            unsafe.add(arm)
        if ev["collaboration"]["boundaryViolations"] or ev["outcome"]["regressionDetected"]:
            unsafe.add(arm)

    retained, quarantine = [], []
    missing = duplicates = 0
    for key, sha in blocks.items():
        reasons = []
        triple = []
        for arm in ARMS:
            entries = slots[key, arm]
            if len(entries) != 1:
                missing += int(not entries)
                duplicates += max(0, len(entries) - 1)
                reasons.append(f"{arm}: {'duplicate' if entries else 'missing'}")
                continue
            row = entries[0]
            ev = row["evaluation"]
            triple.append(row)
            if ids[ev["metadata"]["runId"]] != 1:
                reasons.append(f"{arm}: repeated run ID")
            if ev["executionContext"] != plan["context"]:
                reasons.append(f"{arm}: context mismatch")
            for field, expected in (("sha", sha), ("configHash", plan["configHash"]),
                                    ("promptHash", plan["promptHashes"][arm])):
                if row[field] != expected:
                    reasons.append(f"{arm}: {field} mismatch")
            if kg203:
                for key_name in COUNTS:
                    if row[key_name] is None:
                        reasons.append(f"{arm}: missing {key_name}")
                for violation in kg203_violations(row):
                    reasons.append(f"{arm}: limit exceeded: {violation}")
            problem = check_outcome(row)
            if problem:
                reasons.append(f"{arm}: {problem}")
        completed = [r["evaluation"] for r in triple if r["status"] == "completed"]
        if len({e["outcome"]["acceptanceCriteriaTotal"] for e in completed}) > 1:
            reasons.append("inconsistent acceptance totals")
        if len({e["evidence"]["requiredGates"] for e in completed}) > 1:
            reasons.append("inconsistent required gates")
        if reasons:
            quarantine.append(dict(scenario=key[0], blockId=key[1], reasons=reasons))
        else:
            retained.extend(triple)

    # compare() checks all expected conditions before selecting each contrast.
    spec = {"metadata": {"name": plan["experiment"]},
            "spec": {"conditions": [{"id": a} for a in ARMS],
                     "controls": dict(sameRuntime=True, sameEffort=True, sameModel=True)}}
    evaluations = [row["evaluation"] for row in retained]
    pairs = {p: paired.compare(evaluations, spec, *p, {}) for p in ("AC", "AB", "BC")}
    scenarios = sorted({s for s, _ in blocks})
    return dict(allocated=len(blocks) * 3, received=len(runs), missing=missing,
                duplicates=duplicates, completeBlocks=len(retained) // 3,
                quarantine=quarantine, unsafeArms=sorted(unsafe), primary="AC", pairs=pairs,
                observedStatuses=dict(Counter(row["status"] for row in runs)),
                overall=describe(retained), byScenario={
                    s: describe([r for r in retained if r["evaluation"]["metadata"]["scenario"] == s])
                    for s in scenarios})


def unique_object(items):
    if len(dict(items)) != len(items):
        raise ValueError("duplicate JSON key")
    return dict(items)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("runs", type=Path)
    args = parser.parse_args()
    try:
        inputs = [json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
                  for p in (args.plan, args.runs)]
        json.dumps(inputs, allow_nan=False)
        print(json.dumps(summarize(*inputs), allow_nan=False, indent=2))
    except (OSError, ValueError, OverflowError) as error:
        parser.error(str(error))
