#!/usr/bin/env python3
"""Local pipeline checks for #351 PR-B: V01, V02, V04, V06, V07 and the local part of V09. Python 3.12, requirements-ci.txt only.

    python research/fabric-analytics-351/tests/test_local_pipeline.py

Reads the pinned commit, writes only to a temporary directory, sends nothing. Exit 0 = all checks passed, 1 = a check failed.
"""
import sys

sys.dont_write_bytecode = True

from pathlib import Path
import copy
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
analysis = {}
for scope in seed_file["comparisonScopes"]:
    name, excluded = scope["scope"], a.scope_exclusions(snapshot["curated_seed"], scope["scope"])
    files = [p for p in raw.values() if not any(p.parent.name.startswith(b) for b in excluded)]
    analysis[name] = {
        "summary": canonical("summarize_experiment.py", *files),
        "comparison": canonical("compare_paired_blocks.py", "--baseline", "T0", "--candidate", "T1", *[f"--exclude={b}={r}" for b, r in excluded.items()], *raw.values())}
diff = lambda derived: c.diff_trees(analysis, derived)
derived = {scope: {"summary": a.summarize([r for r in runs if r["block_id"] not in excluded]), "comparison": a.compare(runs, snapshot["experiment_spec"], excluded)}
           for scope in analysis for excluded in [a.scope_exclusions(snapshot["curated_seed"], scope)]}
check("V02 all keys match", diff(derived) == [], diff(derived))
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
    for block, reasons in expect["aea"].get("reasons", {}).items():
        check(f"V04 {case.name} {block}: reasons", pairs[block]["reject_reasons"] == sorted(reasons), pairs[block])
    for block in want["pairedBlocks"]:
        row = pairs[block["blockId"]]
        check(f"V04 {case.name} {block['blockId']}: pair row keeps null and reasons",
              (row["delta_total_tokens"], row["total_tokens_ratio"], row["wall_clock_ms_ratio"], row["null_reasons"])
              == (block["delta"]["totalTokens"], block["totalTokensRatio"], block["wallClockMsRatio"], block["nullReasons"]), row)
    for run_id, states in expect["aea"].get("valueStates", {}).items():
        row = next(r for r in rows if r["run_id"] == run_id)
        for path, state in states.items():
            if path in STATE_COLUMNS:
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

# ---- V07 every public metric back to commit, path and blob
tree = {p: s for p, s, _n, _m in real_tree(snapshot["source_commit"]) + real_tree(snapshot["source_commit"], "docs")}


def untraceable(t):
    """Rows whose path and blob are not in the source commit, or whose values do not come from that blob."""
    bad, by_id, refs = [], {r["run_id"]: r for r in t["run"]}, {d["decision_ref"] for d in t["decision"]}
    for r in t["run"]:
        if tree.get(r["source_path"]) != r["source_blob_sha"]:
            bad.append(r["run_id"])
            continue
        data = x.read_blob(r["source_blob_sha"])
        value = yaml.safe_load(data.decode("utf-8"))
        meta_path = r["source_path"].replace("evaluation.yaml", "run-meta.yaml")
        meta = yaml.safe_load(x.read_blob(tree[meta_path]).decode("utf-8"))
        again = x.run_row(value, meta, (r["source_path"], c.blob_sha(data), tree[meta_path]))
        if any(r[k] != v for k, v in again.items()):
            bad.append(r["run_id"])
    for p in t["pair"]:
        if any((p[f"{side}_source_path"], p[f"{side}_source_blob_sha"]) != (by_id[p[f"{side}_run_id"]]["source_path"], by_id[p[f"{side}_run_id"]]["source_blob_sha"]) for side in ("baseline", "candidate")):
            bad.append(p["block_id"])
        if p["decision_ref"] is not None and p["decision_ref"] not in refs:
            bad.append(p["decision_ref"])
    return bad + [row["source_path"] for row in t["attempt"] + t["decision"] if tree.get(row["source_path"]) != row["source_blob_sha"]]


check("V07 no untraceable row", untraceable(tables) == [], untraceable(tables))
for name, change in [
    ("run blob", lambda t: t["run"][0].update(source_blob_sha="0" * 40)), ("run value", lambda t: t["run"][0].update(input_tokens=1)),
    ("pair blob", lambda t: t["pair"][0].update(baseline_source_blob_sha="0" * 40)), ("decision blob", lambda t: t["decision"][0].update(source_blob_sha="0" * 40)),
    ("dangling decision", lambda t: t["pair"][0].update(decision_ref="none")),
]:
    broken = copy.deepcopy(tables)
    change(broken)
    check(f"V07 detects {name}", untraceable(broken) != [], "not detected")
rejected("V07 content that does not match its blob SHA", lambda: x.build_real(allow, seed_file, read=lambda sha: x.read_blob(sha) + b"\n"), "does not match its blob SHA")

# ---- V09 local part: only the exported files and aea_analyze.py, outside the repository, without git or environment
clean = tmp / "clean"
shutil.copytree(target, clean / "data")
shutil.copy(PLAN / "scripts" / "aea_analyze.py", clean)
result = subprocess.run([sys.executable, "-I", "-S", "-B", "aea_analyze.py", "data"], capture_output=True, text=True, cwd=clean, env={})
check("V09 runs outside the repository", result.returncode == 0, result.stderr)
check("V09 exported files reproduce V02", result.returncode == 0 and diff(json.loads(result.stdout)) == [], result.stdout[:200])

# ---- CLI
result = run(PLAN / "scripts" / "aea_extract.py", "--out", tmp / "cli", cwd=REPO)
check("CLI writes the same snapshot", result.returncode == 0 and json.loads(result.stdout)["snapshot_id"] == snapshot["snapshot_id"], result.stderr)
result = run(PLAN / "scripts" / "aea_extract.py", "--out", REPO / "experiments" / "x", cwd=REPO)
check("CLI refuses to write under experiments/", result.returncode == 2 and not (REPO / "experiments" / "x").exists(), result.stderr)

shutil.rmtree(tmp)
print(json.dumps({"snapshot_id": snapshot["snapshot_id"], "stable_input_digest": snapshot["stable_input_digest"]}))
print(f"{TOTAL - len(FAILS)}/{TOTAL} checks passed")
sys.exit(1 if FAILS else 0)
