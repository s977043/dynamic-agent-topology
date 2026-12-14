#!/usr/bin/env python3
"""Local pipeline checks for #351 PR-B: V01, V02, V04, V06, V07 and the local part of V09. Python 3.12, requirements-ci.txt only.

    python research/fabric-analytics-351/tests/test_local_pipeline.py

Reads the pinned commit, writes only to a temporary directory, sends nothing. Exit 0 = all checks passed, 1 = a check failed.
"""
import sys

sys.dont_write_bytecode = True

from pathlib import Path
import copy
import hashlib
import json
import re
import shutil
import subprocess
import tempfile

import yaml

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "scripts"))
import aea_analyze as a  # noqa: E402
import aea_contract as c  # noqa: E402
import aea_extract as x  # noqa: E402

REPO = c.REPO_ROOT
sys.path.insert(0, str(REPO / "scripts"))
import compare_paired_blocks as cpb  # noqa: E402

FAILS, TOTAL = [], 0


def check(name, ok, detail=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FAILS.append(name)
        print(f"FAIL {name}: {str(detail)[:400]}")


def rejected(name, action, needle):
    try:
        action()
    except ValueError as error:
        check(name, needle in str(error), error)
    else:
        check(name, False, "accepted")


def run(*args, **kwargs):
    return subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True, text=True, **kwargs)


def canonical(script, *args):
    result = run(REPO / "scripts" / script, *args, cwd=REPO)
    check(f"canonical {script} exit 0", result.returncode == 0, result.stderr)
    return json.loads(result.stdout)


allow = c.load_json(c.ALLOWLIST_PATH)
seed_file = c.load_json(PLAN / "contracts" / "curated-seed.json")
tables = x.build_real(allow, seed_file)
x.check_tables(tables, allow)
(snapshot,) = tables["snapshot"]
runs = tables["run"]
tmp = Path(tempfile.mkdtemp(prefix="aea-351-"))
raw = {e.parent.name: e for e in sorted((REPO / "experiments/EXP-001-t0-vs-t1/runs/pilot-codex").glob("*/evaluation.yaml"))}

# ---- V01 ingestion: canonical audits, 18 runs, 9 pairs, and the same anomalies injected into the extractor input
for script, *args in [
    ("validate_experiment_freeze.py",), ("audit_exp001_completed_snapshot.py",), ("validate_experiments.py",),
    ("validate_pilot.py", "--pilot", "experiments/EXP-001-t0-vs-t1/pilot/pilot.yaml", "--matrix", "experiments/EXP-001-t0-vs-t1/pilot/run-matrix.yaml", "--require-complete"),
]:
    result = run(REPO / "scripts" / script, *args, cwd=REPO)
    check(f"V01 {script} exit 0", result.returncode == 0, result.stderr)
check("V01 row counts", {k: len(v) for k, v in tables.items()} == {"snapshot": 1, "run": 18, "attempt": 3, "pair": 18, "decision": 9}, {k: len(v) for k, v in tables.items()})
check("V01 18 distinct runs equal the source directories", {r["run_id"] for r in runs} == set(raw))
for scope in seed_file["comparisonScopes"]:
    paired = [p for p in tables["pair"] if p["comparison_scope"] == scope["scope"] and p["comparable"]]
    check(f"V01 {scope['scope']} comparable pairs", len(paired) == scope["expected"]["pairedBlocks"], len(paired))

real_tree = c.tree_files
first = next(s["path"] for s in snapshot["sources"] if s["path"].endswith("/evaluation.yaml"))


def with_tree(change):
    """Run the extractor on a changed file listing."""
    def action():
        c.tree_files = lambda commit, prefix: change(real_tree(commit, prefix))
        try:
            x.build_real(allow, seed_file)
        finally:
            c.tree_files = real_tree
    return action


def with_content(old, new):
    """Run the extractor with one evaluation changed; its blob SHA is made consistent so that only the content is at fault."""
    def action():
        sha = next(s["blob_sha"] for s in snapshot["sources"] if s["path"] == first)
        data = x.read_blob(sha)
        assert data.count(old) >= 1, old
        data = data.replace(old, new, 1)
        c.tree_files = lambda commit, prefix: [(p, c.blob_sha(data) if p == first else s, n, m) for p, s, n, m in real_tree(commit, prefix)]
        try:
            return x.build_real(allow, seed_file, read=lambda s: data if s == c.blob_sha(data) else x.read_blob(s))
        finally:
            c.tree_files = real_tree
    return action


rejected("V01 one run missing", with_tree(lambda rows: [r for r in rows if r[0] != first]), "RUN_COUNT")
rejected("V01 symlinked source is not read", with_tree(lambda rows: [(*r[:3], "120000") if r[0] == first else r for r in rows]), "RUN_COUNT")
other = next(s for s in snapshot["sources"] if s["path"].endswith("/evaluation.yaml") and s["path"] != first)
rejected("V01 one run replaced by a copy of another", with_tree(lambda rows: [(r[0], other["blob_sha"], *r[2:]) if r[0] == first else r for r in rows]), "DUPLICATE_RUN_ID")
rejected("V01 unknown field", with_content(b"outcome:\n", b"outcome:\n  extra: 1\n"), "UNKNOWN_FIELD")
rejected("V01 unknown field hidden by a duplicate key", with_content(b"outcome:\n", b"outcome:\n  unknown_field: 1\noutcome:\n"), "duplicate key")
rejected("V01 unknown field hidden by a merge key", with_content(b"outcome:\n", b"outcome:\n  <<: {taskSuccess: false}\n"), "merge key")
rejected("V01 unknown field hidden by a tagged merge key", with_content(b"outcome:\n", b"outcome:\n  !!merge other: {unknown_field: 1, taskSuccess: false}\n"), "merge key")
rejected("V01 value outside the allowlist", with_content(b"runtime: codex", b"runtime: other"), "PATTERN")
rejected("V01 another commit", lambda: x.build_real(allow, seed_file, commit="f" * 40), "pinned commit")

# ---- allowlist: nothing denied reaches the output
text = json.dumps(tables, ensure_ascii=False)
check("no denied field name", not any(f'"{word}"' in text for word in ("notes", "workspaceId", "promptSha256", "reasonText", "note", "question", "hypothesis", "description")))
check("no uuid or absolute path", not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-|/(Users|home|private|tmp)/", text))
notes = [yaml.safe_load(p.read_text(encoding="utf-8"))["notes"] for p in raw.values()]
check("no notes text", not any(line.strip() in text for note in notes for line in note.splitlines() if len(line.strip()) > 20))
for value, needle in [("00000000-0000-4000-8000-000000000000", "uuid"), ("/Users/FAKE/x", "absolutePath")]:
    leaky = copy.deepcopy(tables)
    leaky["run"][0]["verdict"] = value
    rejected(f"output check rejects {needle}", lambda: x.check_tables(leaky, allow), needle)

# ---- V02 every key of both canonical outputs, 18 and 16 runs
# the canonical side is fixed here (block: DECISION.md Limitations 1 and 2, code: curated seed); it must not go through aea_analyze
EXCLUDED = {"all_18": {}, "excl_env_confounded_16": {"EXP-001-train-normalize-name-r01": "environment_confounded"}}
analysis = {}
for name, excluded in EXCLUDED.items():
    files = [p for run_id, p in raw.items() if run_id.rsplit("-", 1)[0] not in excluded]
    analysis[name] = {
        "summary": canonical("summarize_experiment.py", *files),
        "comparison": canonical("compare_paired_blocks.py", "--baseline", "T0", "--candidate", "T1", *[f"--exclude={b}={r}" for b, r in excluded.items()], *raw.values())}
diff = lambda derived: c.diff_trees(analysis, derived)


def derive(exclusions):
    return {scope: {"summary": a.summarize([r for r in runs if r["block_id"] not in excluded]), "comparison": a.compare(runs, snapshot["experiment_spec"], excluded)}
            for scope in analysis for excluded in [exclusions(snapshot["curated_seed"], scope)]}


derived = derive(a.scope_exclusions)
check("V02 all keys match", diff(derived) == [], diff(derived))
check("V02 detects another excluded block", diff(derive(lambda _seed, scope: {b.replace("r01", "r02"): r for b, r in EXCLUDED[scope].items()})) != [])
check("V02 detects another exclusion reason", diff(derive(lambda _seed, scope: dict.fromkeys(EXCLUDED[scope], "other"))) != [])
for name, change in [
    ("integer changed", lambda d: d["all_18"]["comparison"]["pairedBlocks"][0]["delta"].update(totalTokens=1)),
    ("integer became float", lambda d: d["all_18"]["comparison"].update(pairedBlockCount=9.0)),
    ("float shifted", lambda d: d["all_18"]["comparison"].update(meanTotalTokensRatio=d["all_18"]["comparison"]["meanTotalTokensRatio"] * (1 + 1e-8))),
    ("key added", lambda d: d["all_18"]["summary"].update(extra=1)),
    ("null became zero", lambda d: d["all_18"]["summary"]["EXP-001-t0-vs-t1"]["conditions"]["T0"].update(verifierFalseAcceptRate=0)),
]:
    broken = copy.deepcopy(derived)
    change(broken)
    check(f"V02 detects {name}", len(diff(broken)) == 1, diff(broken))
no_reason = copy.deepcopy(snapshot["curated_seed"])
no_reason["exclusions"] = []
rejected("V03 exclusion without reason", lambda: a.scope_exclusions(no_reason, "excl_env_confounded_16"), "reasons differ")
links = {(p["comparison_scope"], p["decision_ref"], p["decision_scope_match"]) for p in tables["pair"]}
check("V03 judgment is linked to the 18-run scope only",
      links == {("all_18", "EXP-001/DECISION#judgment", "basis"), ("excl_env_confounded_16", None, "sensitivity_only")}, links)

# the same block id in two scenarios: both implementations refuse to exclude it
real_items = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in raw.values()]
shared_items, shared_rows = copy.deepcopy(real_items), copy.deepcopy(runs)
for item in shared_items:
    item["metadata"]["blockId"] = item["metadata"]["blockId"][-3:]
for row in shared_rows:
    row["block_id"] = row["block_id"][-3:]
rejected("V02 canonical refuses an ambiguous exclusion", lambda: cpb.compare(shared_items, snapshot["experiment_spec"], "T0", "T1", {"r01": "x"}), "ambiguous")
rejected("V02 ambiguous exclusion", lambda: a.compare(shared_rows, snapshot["experiment_spec"], {"r01": "x"}), "ambiguous")
rejected("V02 exclusion of an absent block", lambda: a.compare(runs, snapshot["experiment_spec"], {"none": "x"}), "not in the input")

# ---- V04 synthetic anomalies through the same transform, against the canonical output and expect.json
validator = cpb.schema_validator(cpb.EVALUATION_SCHEMA)
synthetic = PLAN / "fixtures" / "synthetic"
syn_spec = yaml.safe_load((synthetic / "experiment.synthetic.yaml").read_text(encoding="utf-8"))
STATE_COLUMNS = {"evidence.verifierFalseAccept": "verifier_false_accept_state", "collaboration.topologyAdherence": "topology_adherence_state", "efficiency.inputTokens": "total_tokens_state"}
cases = sorted(d for d in (synthetic / "cases").iterdir() if d.is_dir())
check("V04 seven cases", len(cases) == 7)
syn_runs = []
for case in cases:
    expect = c.load_json(case / "expect.json")
    items = [cpb.load_validated(f, validator, "RunEvaluation") for f in sorted(case.glob("*-evaluation.yaml"))]
    rows = [x.run_row(item, None, (None, None, None)) for item in items]
    syn_runs += rows
    want, got = cpb.compare(items, syn_spec, "T0", "T1", {}), a.compare(rows, syn_spec, {})
    check(f"V04 {case.name}: all keys match the canonical output", c.diff_trees(want, got) == [], c.diff_trees(want, got))
    pairs = {p["block_id"]: p for p in x.pair_rows(rows, syn_spec, "synthetic", {}, {tuple(e) for e in expect["aea"]["registry"]}, [], {})}
    check(f"V04 {case.name}: comparable", {b: p["comparable"] for b, p in pairs.items()} == expect["aea"]["comparable"], pairs)
    reasons = {block: sorted(expect["aea"].get("reasons", {}).get(block, [])) for block in expect["aea"]["comparable"]}
    check(f"V04 {case.name}: reasons of every block", {b: p["reject_reasons"] for b, p in pairs.items()} == reasons, pairs)
    for block in want["pairedBlocks"]:
        row = pairs[block["blockId"]]
        check(f"V04 {case.name} {block['blockId']}: pair row keeps null and reasons",
              (row["delta_total_tokens"], row["total_tokens_ratio"], row["wall_clock_ms_ratio"], row["null_reasons"])
              == (block["delta"]["totalTokens"], block["totalTokensRatio"], block["wallClockMsRatio"], block["nullReasons"]), row)
    for run_id, states in expect["aea"].get("valueStates", {}).items():
        row = next(r for r in rows if r["run_id"] == run_id)
        for path, state in states.items():
            if path == "collaboration.humanInterventions":
                check(f"V04 {case.name} {run_id} {path}", state == "observed" and row["human_interventions"] == 0, row)
            else:
                check(f"V04 {case.name} {run_id} {path}", row[STATE_COLUMNS[path]] == state, row)
    check(f"V04 {case.name}: no decision is attached", all(p["decision_ref"] is None for p in pairs.values()))

# ---- V05 attempts stay out of the denominator
check("V05 attempts are not runs", all(t["excluded_from_complete_denominator"] for t in tables["attempt"]) and {name: {k: v["runs"] for k, v in s["summary"]["EXP-001-t0-vs-t1"]["conditions"].items()} for name, s in derived.items()}
      == {s["scope"]: dict.fromkeys(("T0", "T1"), s["expected"]["runsPerCondition"]) for s in seed_file["comparisonScopes"]})

# ---- V06 re-ingestion
out = tmp / "out"
first_state = x.write_snapshot(tables, out, now="2026-01-01T00:00:00+00:00")
target = out / snapshot["snapshot_id"]
before = {p.name: p.read_bytes() for p in target.iterdir()}
second_state = x.write_snapshot(x.build_real(allow, seed_file), out, now="2026-01-02T00:00:00+00:00")
check("V06 second run changes nothing", (first_state, second_state) == ("written", "unchanged") and before == {p.name: p.read_bytes() for p in target.iterdir()})
tables_from = lambda seed=seed_file, allowlist=allow: x.build_real(allowlist, seed)["snapshot"][0]["snapshot_id"]
reworded, corrected = copy.deepcopy(seed_file), copy.deepcopy(seed_file)
reworded["attempts"][0]["reasonText"] = "reworded"
corrected["attempts"][2]["countsAsAttempt"] = "false"
check("V06 unsent free text keeps the snapshot", tables_from(reworded) == snapshot["snapshot_id"])
check("V06 corrected seed is another snapshot", tables_from(corrected) != snapshot["snapshot_id"])
check("V06 another allowlist version is another snapshot", tables_from(allowlist=allow | {"allowlistVersion": "9.9.9"}) != snapshot["snapshot_id"])
changed = with_content(b"notes:", b"notes: ")()
check("V06 a source byte change is another snapshot", changed["snapshot"][0]["snapshot_id"] != snapshot["snapshot_id"])
syn_tables = x.stamp("snap-syn-fixtures", "synthetic", {"snapshot": [{"run_kind": "synthetic"}], "run": syn_runs, "attempt": [], "pair": [], "decision": []})
x.write_snapshot(syn_tables, out)
check("V06 a synthetic snapshot beside it leaves the real one unchanged", before == {p.name: p.read_bytes() for p in target.iterdir()} and all(r["run_kind"] == "synthetic" for r in syn_tables["run"]))
tampered = copy.deepcopy(tables)
tampered["run"][0]["wall_clock_ms"] += 1
rejected("V06 same id with other rows is not replaced", lambda: x.write_snapshot(tampered, out), "not replaced")
check("V06 rejected write leaves no partial output", before == {p.name: p.read_bytes() for p in target.iterdir()} and not list(out.glob(".partial-*")))

retry, real_serialize, calls = tmp / "retry", x.serialize, []


def failing_serialize(rows):
    calls.append(1)
    if len(calls) == 3:
        raise OSError("disk full")
    return real_serialize(rows)


x.serialize = failing_serialize
try:
    x.write_snapshot(tables, retry)
    check("V06 interrupted write raises", False)
except OSError:
    check("V06 interrupted write leaves nothing behind", list(retry.iterdir()) == [], list(retry.iterdir()))
finally:
    x.serialize = real_serialize
check("V06 the next attempt writes normally", x.write_snapshot(tables, retry) == "written" and len(list((retry / snapshot["snapshot_id"]).iterdir())) == 5)

# ---- V07 every column of every row, against expectations built here from the source records and the canonical output (not by aea_extract)
SOURCE_COMMIT = "d7586e399583fa822c7ba061731bc7715f0ef4b7"
tree = {p: s for p, s, _n, _m in real_tree(SOURCE_COMMIT) + real_tree(SOURCE_COMMIT, "docs")}
RUNS, DECISION = "experiments/EXP-001-t0-vs-t1/runs/pilot-codex", "experiments/EXP-001-t0-vs-t1/DECISION.md"
EVALUATION_COLUMNS = {
    "run_id": "metadata.runId", "experiment": "metadata.experiment", "scenario": "metadata.scenario", "block_id": "metadata.blockId", "condition": "metadata.condition",
    "runtime": "executionContext.runtime", "model": "executionContext.model", "effort": "executionContext.effort",
    "task_success": "outcome.taskSuccess", "regression_detected": "outcome.regressionDetected", "acceptance_passed": "outcome.acceptanceCriteriaPassed", "acceptance_total": "outcome.acceptanceCriteriaTotal",
    "topology_adherence": "collaboration.topologyAdherence", "boundary_violations": "collaboration.boundaryViolations", "handoff_failures": "collaboration.handoffFailures", "human_interventions": "collaboration.humanInterventions",
    "required_gates": "evidence.requiredGates", "passed_gates": "evidence.passedGates", "evidence_completeness": "evidence.completeness", "verifier_false_accept": "evidence.verifierFalseAccept",
    "agent_invocations": "efficiency.agentInvocations", "coordination_transitions": "efficiency.coordinationTransitions", "wall_clock_ms": "efficiency.wallClockMs",
    "input_tokens": "efficiency.inputTokens", "output_tokens": "efficiency.outputTokens", "verdict": "verdict"}


def source_text(path):
    return x.read_blob(tree[path]).decode("utf-8")


def expected_rows():
    out = {"run": {}, "pair": {}, "attempt": {}, "decision": {}}
    for run_id in raw:
        path, meta_path = f"{RUNS}/{run_id}/evaluation.yaml", f"{RUNS}/{run_id}/run-meta.yaml"
        leaves, meta = dict(c.flatten(yaml.safe_load(source_text(path)))), yaml.safe_load(source_text(meta_path))
        # every real run records tokens and adherence; only T0 has no Verifier
        out["run"][run_id] = {column: leaves[field] for column, field in EVALUATION_COLUMNS.items()} | {
            "repetition": meta["spec"]["repetition"], "execution_order": meta["spec"]["executionOrder"],
            "total_tokens": leaves["efficiency.inputTokens"] + leaves["efficiency.outputTokens"], "total_tokens_state": "observed", "topology_adherence_state": "observed",
            "verifier_false_accept_state": "not_applicable" if run_id.endswith("T0") else "observed",
            "source_path": path, "source_blob_sha": tree[path], "run_meta_blob_sha": tree[meta_path], "run_kind": "real"}
    for scope, result in analysis.items():
        for block in result["comparison"]["pairedBlocks"] + result["comparison"]["excludedBlocks"]:
            is_paired, delta = "delta" in block, block.get("delta", {})
            sides = {f"{side}_{column}": value for side, condition in (("baseline", "T0"), ("candidate", "T1")) for path in [f"{RUNS}/{block['blockId']}-{condition}/evaluation.yaml"]
                     for column, value in (("run_id", f"{block['blockId']}-{condition}"), ("source_path", path), ("source_blob_sha", tree[path]))}
            out["pair"][scope, block["blockId"]] = sides | {
                "experiment": "EXP-001-t0-vs-t1", "scenario": block["scenario"], "block_id": block["blockId"], "comparison_scope": scope,
                "structural_status": "paired" if is_paired else "excluded", "comparable": is_paired, "reject_reasons": [] if is_paired else ["EXCLUDED_BY_SCOPE"],
                "exclusion_reason_code": None if is_paired else "environment_confounded", "exclusion_ref": None if is_paired else f"{DECISION}#開示事項（Limitations）#1, #2",
                "evidence_gate_state": "all_gates_passed",
                "decision_ref": "EXP-001/DECISION#judgment" if scope == "all_18" else None, "decision_scope_match": "basis" if scope == "all_18" else "sensitivity_only",
                "delta_task_success": delta.get("taskSuccess"), "delta_regression_detected": delta.get("regressionDetected"), "delta_human_interventions": delta.get("humanInterventions"),
                "delta_boundary_violations": delta.get("boundaryViolations"), "delta_total_tokens": delta.get("totalTokens"), "delta_wall_clock_ms": delta.get("wallClockMs"),
                "total_tokens_ratio": block.get("totalTokensRatio"), "wall_clock_ms_ratio": block.get("wallClockMsRatio"), "null_reasons": block.get("nullReasons", [])}
    text = source_text(DECISION)
    (judgment,) = re.findall(r"^- \[x\] (.+)$", text.split("## Judgment")[1].split("\n## ")[0], re.M)
    base = {"kind": "existing_record", "source_path": DECISION, "source_blob_sha": tree[DECISION]}
    out["decision"]["EXP-001/DECISION#judgment"] = base | {
        "decision_ref": "EXP-001/DECISION#judgment", "target": "T0 vs T1 (EXP-001 pilot, codex / gpt-6.1-sol / high, 3 scenarios)", "criterion": None,
        "value": judgment, "scope": "all_18", "sensitivity_scopes": ["excl_env_confounded_16"], "source_anchor": "Judgment"}
    table = text.split("### 判断基準との照合")[1].split("\n### ")[0]
    for number, *values in re.findall(r"^\| ([1-4]) \|[^|]*\| (PASS|FAIL) \| (PASS|FAIL) \|", table, re.M):
        for scope, value in zip(("all_18", "excl_env_confounded_16"), values):
            ref = f"EXP-001/DECISION#criterion-{number}@{scope}"
            out["decision"][ref] = base | {"decision_ref": ref, "target": None, "criterion": int(number), "value": value, "scope": scope, "sensitivity_scopes": [], "source_anchor": "判断基準との照合"}
    # read from the three records by hand; `quote` must still be in the cited blob
    for run_id, level, failure, counts, path, anchor, quote in [
        ("EXP-001-train-normalize-name-r01-T0", "artifact_backed", "infrastructure_failure", None, "docs/EXP-001_RETRY_51_ATTEMPTS.md", "Original session paragraph", "remains one infrastructure failure"),
        ("EXP-001-train-normalize-name-r01-T1", "artifact_backed", "infrastructure_failure", None, "docs/EXP-001_RETRY_T1_R01.md", "Classification", "## Classification"),
        ("EXP-001-regression-safe-divide-r03-T0", "mention_only", "model_not_started", "UNDECIDED", DECISION, "開示事項（Limitations）#10", "### 開示事項（Limitations）"),
    ]:
        check(f"V07 attempt record cited for {run_id}", quote in source_text(path))
        out["attempt"][f"ATT-{run_id}-01"] = {"attempt_id": f"ATT-{run_id}-01", "run_id": run_id, "record_level": level, "failure_class": failure, "excluded_from_complete_denominator": True,
                                             "counts_as_attempt": counts, "source_path": path, "source_anchor": anchor, "source_blob_sha": tree[path]}
    return out


def expected_snapshot():
    """The whole snapshot row, following contracts/data-dictionary.md section 1."""
    sources = [{"path": path, "blob_sha": tree[path], "source_class": "CURATED_REF"} for path in ("docs/EXP-001_RETRY_51_ATTEMPTS.md", "docs/EXP-001_RETRY_T1_R01.md", DECISION)]
    sources += [{"path": path, "blob_sha": tree[path], "source_class": "ALLOW_FIELDS"}
                for path in ["experiments/EXP-001-t0-vs-t1/experiment.yaml", *(f"{RUNS}/{run_id}/{name}" for run_id in raw for name in ("evaluation.yaml", "run-meta.yaml"))]]
    sources.sort(key=lambda s: s["path"])
    free_text = {"status", "rule", "knownCaveat", "meaning", "reasonText", "localOnlyArtifactDir", "note", "attemptCountingRules", "decisionRules"}

    def without(node, names):
        if isinstance(node, dict):
            return {k: without(v, names) for k, v in node.items() if k not in names}
        return [without(v, names) for v in node] if isinstance(node, list) else node

    seed = without(seed_file, free_text)
    experiment = yaml.safe_load(source_text("experiments/EXP-001-t0-vs-t1/experiment.yaml"))
    spec = without({k: experiment[k] for k in ("metadata", "spec")}, {"description", "question", "hypothesis", "scenarioSets", "metrics", "criteria"})
    seed_sha = hashlib.sha256(json.dumps(seed, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    identity = f"commit={SOURCE_COMMIT}\nallowlist=0.2.0\ntransform=1.0.0\nseed={seed_sha}\n" + "".join(f"{s['path']}\0{s['blob_sha']}\n" for s in sources)
    digest = hashlib.sha256(identity.encode()).hexdigest()
    return {"snapshot_id": f"snap-{digest[:16]}", "run_kind": "real", "source_repo": "s977043/dynamic-agent-topology", "source_commit": SOURCE_COMMIT, "sources": sources,
            "allowlist_version": "0.2.0", "transform_version": "1.0.0", "stable_input_digest": digest, "expected_run_count": 18, "expected_pair_count": 9,
            "experiment_spec": spec, "curated_seed": seed}


KEYS = {"run": lambda r: r["run_id"], "pair": lambda r: (r["comparison_scope"], r["block_id"]), "attempt": lambda r: r["attempt_id"], "decision": lambda r: r["decision_ref"]}
expected, expected_head = expected_rows(), expected_snapshot()


def untraceable(t):
    (head,) = t["snapshot"]
    bad = [f"snapshot: {d}" for d in c.diff_trees(expected_head, head)]
    bad += [f"{name} {key(row)}: snapshot_id" for name, key in KEYS.items() for row in t[name] if row["snapshot_id"] != expected_head["snapshot_id"]]
    for name, key in KEYS.items():
        rows = [(key(row), {k: v for k, v in row.items() if k != "snapshot_id"}) for row in t[name]]
        if sorted(map(str, (k for k, _ in rows))) != sorted(map(str, expected[name])):
            bad.append(f"{name}: row set")
        bad += [f"{name} {k}: {d}" for k, row in rows if k in expected[name] for d in c.diff_trees(expected[name][k], row)]
    return bad


check("V07 every column of every row matches its source record", untraceable(tables) == [], untraceable(tables))
for name in ("snapshot", *KEYS):
    missed = []
    for column in tables[name][0]:
        broken = copy.deepcopy(tables)
        broken[name][0][column] = "WRONG"
        missed += [] if untraceable(broken) else [column]
    check(f"V07 detects a wrong value in any {name} column", not missed, missed)
for name, change in [
    ("a digest wrong after its first 16 digits", lambda s: s.update(stable_input_digest=s["stable_input_digest"][:16] + "0" * 48)),
    ("a wrong source_class", lambda s: s["sources"][0].update(source_class="WRONG")), ("a wrong source blob", lambda s: s["sources"][0].update(blob_sha="0" * 40)),
    ("a missing run-meta source", lambda s: s["sources"].remove(next(e for e in s["sources"] if e["path"].endswith("run-meta.yaml")))),
]:
    broken = copy.deepcopy(tables)
    change(broken["snapshot"][0])
    check(f"V07 detects {name} in the snapshot row", untraceable(broken) != [], "not detected")


def read_back(directory):
    """The five written files, without the only column that is added at write time."""
    out = {name: [json.loads(line) for line in (directory / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()] for name in ("snapshot", *KEYS)}
    for row in out["snapshot"]:
        del row["ingested_at"]
    return out


check("V07 the written files match the same expectations", untraceable(read_back(target)) == [], untraceable(read_back(target)))
x.serialize = lambda rows: real_serialize([{k: v for k, v in row.items() if "attempt_id" not in row or k != "source_blob_sha"} for row in rows])
x.write_snapshot(tables, tmp / "lossy")
x.serialize = real_serialize
check("V07 detects a column lost while writing", untraceable(read_back(tmp / "lossy" / snapshot["snapshot_id"])) != [])
rehashed = [s["path"] for s in expected_head["sources"] if c.blob_sha(x.read_blob(s["blob_sha"])) != s["blob_sha"]]
check("V07 the content of all 40 sources hashes to its blob SHA", len(expected_head["sources"]) == 40 and not rehashed, rehashed)
read_shas = []
c.tree_files = lambda commit, prefix: real_tree(commit, prefix) + [(first.replace("evaluation.yaml", "unlisted.yaml"), "f" * 40, 1, "100644")]
try:
    unlisted = x.build_real(allow, seed_file, read=lambda sha: read_shas.append(sha) or x.read_blob(sha))
finally:
    c.tree_files = real_tree
check("V07 a path outside the allowlist is neither read nor extracted", unlisted == tables and "f" * 40 not in read_shas)
rejected("V07 content that does not match its blob SHA", lambda: x.build_real(allow, seed_file, read=lambda sha: x.read_blob(sha) + b"\n"), "does not match its blob SHA")

# ---- V09 local part: only the exported files and aea_analyze.py, outside the repository, without git or environment
clean = tmp / "clean"
shutil.copytree(target, clean / "data")
shutil.copy(PLAN / "scripts" / "aea_analyze.py", clean)
result = subprocess.run([sys.executable, "-I", "-S", "-B", "aea_analyze.py", "data"], capture_output=True, text=True, cwd=clean, env={})
check("V09 runs outside the repository", result.returncode == 0, result.stderr)
check("V09 exported files reproduce V02", result.returncode == 0 and diff(json.loads(result.stdout)) == [], result.stdout[:200])

for name, change, needle in [
    ("rows of another snapshot", lambda rows: [r | {"snapshot_id": "snap-other"} for r in rows], "another snapshot"),
    ("one row of another snapshot", lambda rows: [rows[0] | {"snapshot_id": "snap-other"}, *rows[1:]], "another snapshot"),
    ("one synthetic row", lambda rows: [rows[0] | {"run_kind": "synthetic"}, *rows[1:]], "run_kind"),
    ("synthetic rows", lambda rows: [r | {"run_kind": "synthetic"} for r in rows], "run_kind"),
    ("a missing row", lambda rows: rows[1:], "expected_run_count"), ("a repeated row", lambda rows: [*rows[1:], rows[1]], "repeated run_id"),
]:
    mixed = tmp / "mixed"
    shutil.copytree(target, mixed)
    (mixed / "run.jsonl").write_text(x.serialize(change(a.read_table(mixed, "run"))), encoding="utf-8")
    rejected(f"V09 re-analysis refuses {name}", lambda: a.analyze(mixed), needle)
    shutil.rmtree(mixed)

# ---- CLI
result = run(PLAN / "scripts" / "aea_extract.py", "--out", tmp / "cli", cwd=REPO)
check("CLI writes the same snapshot", result.returncode == 0 and json.loads(result.stdout)["snapshot_id"] == snapshot["snapshot_id"] and untraceable(read_back(tmp / "cli" / snapshot["snapshot_id"])) == [], result.stderr)
result = run(PLAN / "scripts" / "aea_extract.py", "--out", REPO / "experiments" / "x", cwd=REPO)
check("CLI refuses to write under experiments/", result.returncode == 2 and not (REPO / "experiments" / "x").exists(), result.stderr)

shutil.rmtree(tmp)
print(json.dumps({"snapshot_id": snapshot["snapshot_id"], "stable_input_digest": snapshot["stable_input_digest"]}))
print(f"{TOTAL - len(FAILS)}/{TOTAL} checks passed")
sys.exit(1 if FAILS else 0)
