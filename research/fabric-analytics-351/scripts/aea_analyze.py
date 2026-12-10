#!/usr/bin/env python3
"""Aggregates from an exported snapshot only (#351, PR-B). Standard library only; needs neither git nor the repository.

    python aea_analyze.py <export-dir>/<snapshot_id>

Independent implementation of the canonical scripts/summarize_experiment.py and scripts/compare_paired_blocks.py on
`run` rows. The canonical scripts stay authoritative; tests/test_local_pipeline.py compares every key of both outputs.
"""
from pathlib import Path
import json
import sys

PAIR_METRICS = {
    "taskSuccess": "task_success", "regressionDetected": "regression_detected", "humanInterventions": "human_interventions",
    "boundaryViolations": "boundary_violations", "totalTokens": "total_tokens", "wallClockMs": "wall_clock_ms",
}
CONTROLS = [("sameRuntime", "runtime", "mixes runtimes"), ("sameModel", "model", "mixes models")]


def read_table(directory, name):
    with open(Path(directory) / f"{name}.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def mean(values):
    known = [int(v) if isinstance(v, bool) else v for v in values if v is not None]
    return sum(known) / len(known) if known else None


def summarize(runs):
    contexts = {(r["runtime"], r["model"], r["effort"]) for r in runs}
    if len(contexts) != 1:
        raise ValueError(f"multiple execution contexts: {sorted(map(str, contexts))}")
    ((runtime, model, effort),) = contexts
    conditions = {}
    for condition in {r["condition"] for r in runs}:
        rows = [r for r in runs if r["condition"] == condition]
        conditions[condition] = {"runs": len(rows), **{key: mean([r[column] for r in rows]) for key, column in {
            "taskSuccessRate": "task_success", "regressionRate": "regression_detected",
            "meanHumanInterventions": "human_interventions", "meanTopologyAdherence": "topology_adherence",
            "meanEvidenceCompleteness": "evidence_completeness", "meanTotalTokens": "total_tokens",
            "meanWallClockMs": "wall_clock_ms", "verifierFalseAcceptRate": "verifier_false_accept"}.items()}}
    return {runs[0]["experiment"]: {"executionContext": {"runtime": runtime, "model": model, "effort": effort}, "conditions": conditions}}


def _divide(top, bottom, label, reasons):
    if top is None or bottom is None:
        reasons.append(f"{label}: value missing")
    elif bottom == 0:
        reasons.append(f"{label}: zero denominator")
    else:
        return top / bottom
    return None


def _problems(rows, expected, controls):
    found, seen = [], [r["condition"] for r in rows]
    repeated = sorted(c for c in set(seen) if seen.count(c) > 1)
    if repeated:
        found.append(f"duplicate conditions {repeated}")
    if set(seen) != expected:
        found.append(f"conditions {sorted(set(seen))}, expected {sorted(expected)}")
    found += [message for control, column, message in CONTROLS if controls[control] and len({r[column] for r in rows}) > 1]
    if controls["sameEffort"]:
        efforts = {r["effort"] for r in rows}
        if None in efforts:
            found.append("requires effort values")
        elif len(efforts) > 1:
            found.append("mixes effort levels")
    return found


def compare(runs, spec, exclusions, baseline="T0", candidate="T1"):
    """`exclusions` maps block id to reason, as `--exclude` does in the canonical script."""
    expected = {c["id"] for c in spec["spec"]["conditions"]}
    blocks = {}
    for row in runs:
        blocks.setdefault((row["scenario"], row["block_id"]), []).append(row)
    if set(exclusions) - {block for _, block in blocks}:
        raise ValueError("excluded block is not in the input")
    if any(sum(block == excluded for _, block in blocks) > 1 for excluded in exclusions):
        raise ValueError("excluded block id is ambiguous across scenarios")
    paired, invalid, excluded = [], [], []
    for scenario, block in sorted(blocks):
        rows = blocks[scenario, block]
        entry = {"scenario": scenario, "blockId": block, "runIds": sorted(r["run_id"] for r in rows)}
        problems = _problems(rows, expected, spec["spec"]["controls"])
        if block in exclusions:
            excluded.append(entry | {"reason": exclusions[block]})
        elif problems:
            invalid.append(entry | {"reasons": problems})
        else:
            sides = {r["condition"]: {k: int(r[c]) if isinstance(r[c], bool) else r[c] for k, c in PAIR_METRICS.items()} for r in rows}
            base, cand = sides[baseline], sides[candidate]
            delta = {k: None if None in (base[k], cand[k]) else cand[k] - base[k] for k in PAIR_METRICS}
            reasons = [f"delta.{k}: value missing" for k in PAIR_METRICS if delta[k] is None]
            paired.append(entry | {"baseline": base, "candidate": cand, "delta": delta,
                                   "totalTokensRatio": _divide(cand["totalTokens"], base["totalTokens"], "totalTokensRatio", reasons),
                                   "wallClockMsRatio": _divide(cand["wallClockMs"], base["wallClockMs"], "wallClockMsRatio", reasons),
                                   "nullReasons": reasons})

    means = {}
    for condition, side in ((baseline, "baseline"), (candidate, "candidate")):
        columns = {k: [b[side][k] for b in paired] for k in PAIR_METRICS}
        means[condition] = {k: mean(v) for k, v in columns.items()}
        means[condition] |= {f"{k}Runs": sum(x is not None for x in v) for k, v in columns.items()}
        means[condition]["nullReasons"] = [f"{k}: no values" for k in PAIR_METRICS if means[condition][k] is None]

    summary, ratio_reasons = {}, []
    for metric in ("totalTokens", "wallClockMs"):
        gaps = [(b, [c for c, side in ((baseline, "baseline"), (candidate, "candidate")) if b[side][metric] is None]) for b in paired]
        complete = [b for b, missing in gaps if not missing]
        summary[metric] = {
            "pairedBlockCount": len(complete), "missingBlockCount": len(paired) - len(complete),
            "baselineMean": mean([b["baseline"][metric] for b in complete]), "candidateMean": mean([b["candidate"][metric] for b in complete]),
            "missingBlocks": [{"scenario": b["scenario"], "blockId": b["blockId"], "missingConditions": missing} for b, missing in gaps if missing]}
    token, wall = summary["totalTokens"], summary["wallClockMs"]
    return {
        "experiment": spec["metadata"]["name"], "baseline": baseline, "candidate": candidate,
        "pairedBlockCount": len(paired), "invalidBlockCount": len(invalid), "excludedBlockCount": len(excluded),
        "status": "PARTIAL" if paired and invalid else "PAIRED" if paired else "INCONCLUSIVE",
        "conditionMeans": means, "pairedMetricSummary": summary,
        "meanTotalTokensRatio": _divide(token["candidateMean"], token["baselineMean"], "meanTotalTokensRatio", ratio_reasons),
        "meanWallClockMsRatio": _divide(wall["candidateMean"], wall["baselineMean"], "meanWallClockMsRatio", ratio_reasons),
        "ratioNullReasons": ratio_reasons, "pairedBlocks": paired, "invalidBlocks": invalid, "excludedBlocks": excluded,
    }


def scope_exclusions(seed, scope):
    """{block id: reason code}. A scope may exclude only blocks that have a recorded reason (V03)."""
    (entry,) = [s for s in seed["comparisonScopes"] if s["scope"] == scope]
    reasons = {e["blockId"]: e["reasonCode"] for e in seed["exclusions"] if e["scope"] == scope}
    if set(reasons) != set(entry["excludedBlockIds"]):
        raise ValueError(f"{scope}: excluded blocks and recorded reasons differ")
    return reasons


def analyze(directory):
    (snapshot,), runs = read_table(directory, "snapshot"), read_table(directory, "run")
    if any(r["snapshot_id"] != snapshot["snapshot_id"] for r in runs):
        raise ValueError("run rows belong to another snapshot")
    if any(r["run_kind"] != snapshot["run_kind"] for r in runs):
        raise ValueError("run rows have another run_kind")
    if len(runs) != snapshot["expected_run_count"]:
        raise ValueError("run rows do not match expected_run_count")
    if len({r["run_id"] for r in runs}) != len(runs):
        raise ValueError("repeated run_id")
    out = {}
    for scope in (s["scope"] for s in snapshot["curated_seed"]["comparisonScopes"]):
        excluded = scope_exclusions(snapshot["curated_seed"], scope)
        out[scope] = {"summary": summarize([r for r in runs if r["block_id"] not in excluded]),
                      "comparison": compare(runs, snapshot["experiment_spec"], excluded)}
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps(analyze(sys.argv[1]), ensure_ascii=False, indent=2, sort_keys=True))
