#!/usr/bin/env python3
"""Local extraction through the approved allowlist (#351, PR-B). Writes local files only; sends nothing.

    python research/fabric-analytics-351/scripts/aea_extract.py --out <dir outside experiments/>

Reads the pinned commit with `git cat-file`, never the working tree. Writes <out>/<snapshot_id>/{snapshot,run,attempt,pair,decision}.jsonl.
An existing snapshot is compared and left untouched. Exit 0 = written or unchanged, 2 = rejected.
"""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

import aea_analyze as a
import aea_contract as c

TRANSFORM_VERSION = "1.0.0"
SOURCE_REPO = "s977043/dynamic-agent-topology"
TABLES = ("snapshot", "run", "attempt", "pair", "decision")


class StrictLoader(yaml.SafeLoader):
    """SafeLoader that refuses repeated and merge keys, which would hide a field from the allowlist check."""

    def construct_mapping(self, node, deep=False):
        keys = [key.value for key, _ in node.value]
        if any(key.tag == "tag:yaml.org,2002:merge" for key, _ in node.value):
            raise ValueError(f"merge key at line {node.start_mark.line + 1}")
        if len({str(key) for key in keys}) != len(keys):
            raise ValueError(f"duplicate key in the mapping at line {node.start_mark.line + 1}")
        return super().construct_mapping(node, deep)


def read_blob(sha):
    return subprocess.run(["git", "-C", str(c.REPO_ROOT), "cat-file", "blob", sha], capture_output=True, check=True).stdout


def allowed_record(source_id, record, allowlist):
    """The record without its explicitly denied fields. Any other violation rejects it."""
    source = next(s for s in allowlist["sources"] if s["id"] == source_id)
    denied = source["explicitlyDeniedFields"]

    def prune(node, path):
        if isinstance(node, dict):
            named = [(key, f"{path}.{key}" if path else key, value) for key, value in node.items()]
            return {key: prune(value, sub) for key, sub, value in named
                    if sub not in denied and not (isinstance(value, list) and f"{sub}[]" in denied)}
        return [prune(item, f"{path}[]") for item in node] if isinstance(node, list) else node

    bad_keys = [("INVALID_KEY", p) for p in c.invalid_keys(record)]
    kept = None if bad_keys else prune(record, "")
    violations = bad_keys or c.check_record(source_id, kept, allowlist)
    if violations:
        raise ValueError(f"{source_id}: {violations}")
    return kept


def run_row(evaluation, meta, source):
    """`source` = (evaluation path, evaluation blob sha, run-meta blob sha); all None for synthetic input."""
    m, x, o = evaluation["metadata"], evaluation["executionContext"], evaluation["outcome"]
    col, ev, eff = evaluation["collaboration"], evaluation["evidence"], evaluation["efficiency"]
    if meta and any(meta["metadata"][k] != m[k] for k in ("runId", "blockId", "scenario", "condition")):
        raise ValueError(f"{m['runId']}: run-meta and evaluation disagree")
    tokens = (eff.get("inputTokens"), eff.get("outputTokens"))
    return {
        "run_id": m["runId"], "experiment": m["experiment"], "scenario": m["scenario"], "block_id": m["blockId"], "condition": m["condition"],
        "runtime": x["runtime"], "model": x["model"], "effort": x.get("effort"),
        "repetition": meta["spec"]["repetition"] if meta else None, "execution_order": meta["spec"]["executionOrder"] if meta else None,
        "task_success": o["taskSuccess"], "regression_detected": o["regressionDetected"],
        "acceptance_passed": o["acceptanceCriteriaPassed"], "acceptance_total": o["acceptanceCriteriaTotal"],
        "topology_adherence": col["topologyAdherence"],
        "topology_adherence_state": c.value_state(evaluation, "collaboration.topologyAdherence"),
        "boundary_violations": col["boundaryViolations"], "handoff_failures": col["handoffFailures"], "human_interventions": col["humanInterventions"],
        "required_gates": ev["requiredGates"], "passed_gates": ev["passedGates"], "evidence_completeness": ev["completeness"],
        "verifier_false_accept": ev.get("verifierFalseAccept"),
        "verifier_false_accept_state": c.value_state(evaluation, "evidence.verifierFalseAccept", m["condition"]),
        "agent_invocations": eff["agentInvocations"], "coordination_transitions": eff["coordinationTransitions"], "wall_clock_ms": eff["wallClockMs"],
        "input_tokens": tokens[0], "output_tokens": tokens[1], "total_tokens": None if None in tokens else sum(tokens),
        "total_tokens_state": "missing" if None in tokens else "observed",
        "verdict": evaluation["verdict"], "source_path": source[0], "source_blob_sha": source[1], "run_meta_blob_sha": source[2],
    }


def gate_state(rows):
    if len(rows) != 2:
        return "not_recorded"
    passed = all(r["passed_gates"] == r["required_gates"] and r["evidence_completeness"] == 1 for r in rows)
    return "all_gates_passed" if passed else "gates_not_passed"


def pair_rows(runs, spec, scope, exclusions, registry, decisions, exclusion_refs):
    result = a.compare(runs, spec, exclusions)
    status = {(b["scenario"], b["blockId"]): (kind, b) for kind, key in
              (("paired", "pairedBlocks"), ("invalid", "invalidBlocks"), ("excluded", "excludedBlocks")) for b in result[key]}
    decision_ref, scope_match = c.decision_link(scope, decisions) if decisions else (None, "none")
    out = []
    for (scenario, block), (kind, entry) in sorted(status.items()):
        rows = [r for r in runs if (r["scenario"], r["block_id"]) == (scenario, block)]
        reasons = {"EXCLUDED_BY_SCOPE"} if kind == "excluded" else {c.map_problem(r) for r in entry.get("reasons", [])}
        if any((r["runtime"], r["model"], r["effort"]) not in registry for r in rows):
            reasons.add("UNKNOWN_ENVIRONMENT")
        sides = {}
        for side, condition in (("baseline", "T0"), ("candidate", "T1")):
            matches = [r for r in rows if r["condition"] == condition]
            row = matches[0] if len(matches) == 1 else {}
            sides |= {f"{side}_run_id": row.get("run_id"), f"{side}_source_path": row.get("source_path"), f"{side}_source_blob_sha": row.get("source_blob_sha")}
        delta = entry.get("delta", {})
        out.append({
            "experiment": spec["metadata"]["name"], "scenario": scenario, "block_id": block, "comparison_scope": scope, **sides,
            "structural_status": kind, "comparable": kind == "paired" and not reasons, "reject_reasons": sorted(reasons),
            "exclusion_reason_code": exclusions.get(block), "exclusion_ref": exclusion_refs.get(block),
            "evidence_gate_state": gate_state(rows), "decision_ref": decision_ref, "decision_scope_match": scope_match,
            **{f"delta_{column}": delta.get(metric) for metric, column in a.PAIR_METRICS.items()},
            "total_tokens_ratio": entry.get("totalTokensRatio"), "wall_clock_ms_ratio": entry.get("wallClockMsRatio"),
            "null_reasons": entry.get("nullReasons", []),
        })
    return out


def build_real(allowlist, seed_file, commit=c.PINNED_COMMIT, read=read_blob):
    """Tables of the real snapshot. Raises ValueError when anything is not allowed or incomplete."""
    if commit != allowlist["pinnedCommit"] or commit != seed_file["pinnedCommit"]:
        raise ValueError("source commit is not the pinned commit of the allowlist and the curated seed")
    seed, violations = c.project_seed(seed_file, allowlist)
    if violations:
        raise ValueError(f"curated seed: {violations}")
    sources, records = [], {}
    for path, sha, _size, mode in c.tree_files(commit, "experiments/EXP-001-t0-vs-t1") + c.tree_files(commit, "docs"):
        source_class, source_id = c.classify_path(path, allowlist, mode)
        if source_class not in ("ALLOW_FIELDS", "CURATED_REF"):
            continue
        sources.append({"path": path, "blob_sha": sha, "source_class": source_class})
        if source_class == "ALLOW_FIELDS":
            data = read(sha)
            if c.blob_sha(data) != sha:
                raise ValueError(f"{path}: content does not match its blob SHA")
            record = allowed_record(source_id, yaml.load(data.decode("utf-8"), Loader=StrictLoader), allowlist)
            records.setdefault(source_id, {})[path] = (record, sha)
    blob = {s["path"]: s["blob_sha"] for s in sources}

    evaluations = records["run-evaluation"]
    problems = c.check_run_set([record for record, _ in evaluations.values()], seed)
    if problems:
        raise ValueError(f"run set: {problems}")
    runs = []
    for path, (evaluation, sha) in sorted(evaluations.items()):
        if path.split("/")[-2] != evaluation["metadata"]["runId"]:
            raise ValueError(f"{path}: runId does not match its directory")
        meta, meta_sha = records["run-meta"][path.replace("evaluation.yaml", "run-meta.yaml")]
        runs.append(run_row(evaluation, meta, (path, sha, meta_sha)))
    ((experiment, _sha),) = records["experiment-spec"].values()
    spec = {key: experiment[key] for key in ("metadata", "spec")}

    def ref(row):
        return {"source_path": row["sourceRef"]["path"], "source_anchor": row["sourceRef"]["anchor"], "source_blob_sha": blob[row["sourceRef"]["path"]]}

    attempts = [{"attempt_id": x["attemptId"], "run_id": x["runId"], "record_level": x["recordLevel"], "failure_class": x["failureClass"],
                 "excluded_from_complete_denominator": x["excludedFromCompleteDenominator"],
                 "counts_as_attempt": x.get("countsAsAttempt"), **ref(x)} for x in seed["attempts"]]
    decisions = [{"decision_ref": x["decisionRef"], "kind": x["kind"], "target": x.get("target"), "criterion": x.get("criterion"), "value": x["value"],
                  "scope": x["scope"], "sensitivity_scopes": x.get("sensitivityScopes", []), **ref(x)} for x in seed["decisions"]]
    pairs = []
    for scope in (s["scope"] for s in seed["comparisonScopes"]):
        refs = {e["blockId"]: f"{e['sourceRef']['path']}#{e['sourceRef']['anchor']}" for e in seed["exclusions"] if e["scope"] == scope}
        pairs += pair_rows(runs, spec, scope, a.scope_exclusions(seed, scope), {tuple(e) for e in seed["environmentRegistry"]["entries"]}, seed["decisions"], refs)
    digest = c.stable_digest([(s["path"], s["blob_sha"]) for s in sources], commit, allowlist["allowlistVersion"], TRANSFORM_VERSION, seed)
    expected = next(s for s in seed["comparisonScopes"] if s["scope"] == "all_18")["expected"]
    snapshot = {"run_kind": "real", "source_repo": SOURCE_REPO, "source_commit": commit, "sources": sorted(sources, key=lambda s: s["path"]),
                "allowlist_version": allowlist["allowlistVersion"], "transform_version": TRANSFORM_VERSION, "stable_input_digest": digest,
                "expected_run_count": expected["runs"], "expected_pair_count": expected["pairedBlocks"],
                "experiment_spec": spec, "curated_seed": seed}
    return stamp(f"snap-{digest[:16]}", "real", {"snapshot": [snapshot], "run": runs, "attempt": attempts, "pair": pairs, "decision": decisions})


def stamp(snapshot_id, run_kind, tables):
    out = {name: [{"snapshot_id": snapshot_id, **row} for row in tables[name]] for name in TABLES}
    for row in out["run"]:
        row["run_kind"] = run_kind
    return out


def check_tables(tables, allowlist):
    """Last look at the serialized rows before they are written."""
    (snapshot,) = tables["snapshot"]
    patterns = {k: v for k, v in allowlist["denyAlways"]["valuePatterns"].items() if k in ("uuid", "absolutePath")}
    for name, rows in tables.items():
        if any(row["snapshot_id"] != snapshot["snapshot_id"] for row in rows):
            raise ValueError(f"{name}: mixed snapshots")
        for path, value in (leaf for row in rows for leaf in c.flatten(row)):
            hits = [k for k, pattern in patterns.items() if isinstance(value, str) and re.search(pattern, value)]
            if hits:
                raise ValueError(f"{name}.{path}: {hits}")
    if len({r["run_id"] for r in tables["run"]}) != len(tables["run"]) or len(tables["run"]) != snapshot["expected_run_count"]:
        raise ValueError("run rows do not match expected_run_count")
    if sum(p["comparison_scope"] == "all_18" and p["structural_status"] == "paired" for p in tables["pair"]) != snapshot["expected_pair_count"]:
        raise ValueError("pair rows do not match expected_pair_count")


def serialize(rows):
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n" for row in rows)


def write_snapshot(tables, out, now=None):
    """Return "written" or "unchanged". Never replaces an existing snapshot."""
    snapshot_id = tables["snapshot"][0]["snapshot_id"]
    target = Path(out) / snapshot_id
    if target.exists():
        existing = {name: a.read_table(target, name) for name in TABLES}
        for row in existing["snapshot"]:
            row.pop("ingested_at")
        if any(serialize(existing[name]) != serialize(tables[name]) for name in TABLES):
            raise ValueError(f"{snapshot_id}: existing rows differ; not replaced")
        return "unchanged"
    stamped = tables | {"snapshot": [row | {"ingested_at": now or datetime.now(timezone.utc).isoformat()} for row in tables["snapshot"]]}
    Path(out).mkdir(parents=True, exist_ok=True)
    partial = Path(tempfile.mkdtemp(prefix=".partial-", dir=out))
    try:
        for name in TABLES:
            (partial / f"{name}.jsonl").write_text(serialize(stamped[name]), encoding="utf-8")
        partial.rename(target)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    return "written"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.out.resolve().is_relative_to(c.REPO_ROOT / "experiments"):
            raise ValueError("--out must be outside experiments/")
        allowlist = c.load_json(c.ALLOWLIST_PATH)
        tables = build_real(allowlist, c.load_json(c.PLAN_ROOT / "contracts" / "curated-seed.json"))
        check_tables(tables, allowlist)
        state = write_snapshot(tables, args.out)
    except (ValueError, OSError, subprocess.CalledProcessError, yaml.YAMLError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps({"state": state, "snapshot_id": tables["snapshot"][0]["snapshot_id"], "stable_input_digest": tables["snapshot"][0]["stable_input_digest"],
                      "rows": {name: len(rows) for name, rows in tables.items()}}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
