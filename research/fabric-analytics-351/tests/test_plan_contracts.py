#!/usr/bin/env python3
"""Local checks for the #351 plan artifacts (PR-A). Python 3.12, PyYAML/jsonschema as in requirements-ci.txt.

    python research/fabric-analytics-351/tests/test_plan_contracts.py
    python research/fabric-analytics-351/tests/test_plan_contracts.py --regen-inventory   # rewrites contracts/source-inventory.tsv

Read-only on experiments/, scripts/, schemas/. Exit 0 = all checks passed, 1 = a check failed.
Not wired into CI (changing spec-lint.yml is a rule-change PR).
"""
import sys

sys.dont_write_bytecode = True

from pathlib import Path
import copy
import json
import math
import random
import re
import subprocess

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
sys.path.insert(0, str(PLAN / "scripts"))
import aea_contract as c  # noqa: E402

REPO = c.REPO_ROOT
sys.path.insert(0, str(REPO / "scripts"))
import yaml  # noqa: E402
import compare_paired_blocks as cpb  # noqa: E402

RUNS = REPO / "experiments" / "EXP-001-t0-vs-t1" / "runs" / "pilot-codex"
SYN = PLAN / "fixtures" / "synthetic"
FAILS, TOTAL = [], 0


def check(name, ok, detail=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FAILS.append(f"{name}: {detail}")
        print(f"FAIL {name}: {detail}")


def load_yaml(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def get_path(obj, path):
    for key, index in re.findall(r"([A-Za-z_]\w*)|\[(\d+)\]", path):
        obj = obj[key] if key else obj[int(index)]
    return obj


def run_script(*args):
    out = subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True, text=True, cwd=REPO)
    return out.returncode, out.stdout, out.stderr


allow = c.load_json(c.ALLOWLIST_PATH)
seed = c.load_json(PLAN / "contracts" / "curated-seed.json")
eval_files = sorted(RUNS.glob("*/evaluation.yaml"))
evals = {p.parent.name: load_yaml(p) for p in eval_files}


def without_notes(e):
    e = copy.deepcopy(e)
    e.pop("notes", None)
    return e


# ---- A. allowlist shape (fail-closed by construction)
check("A1 default deny", allow["policy"]["default"] == "deny" and allow["policy"]["failClosed"] is True)
for must in ["evidence.txt", "prompt.md", "patch.diff", "trace.yaml", "execution-attestation.yaml", "STOP-REPORT.md"]:
    check(f"A2 denyAlways {must}", must in allow["denyAlways"]["basenameGlobs"])
check("A3 infrastructure-failures denied", "infrastructure-failures" in allow["denyAlways"]["pathSegmentGlobs"])
check("A4 notes explicitly denied", "notes" in next(s for s in allow["sources"] if s["id"] == "run-evaluation")["explicitlyDeniedFields"])
check("A5 pinned commit matches curated seed", allow["pinnedCommit"] == seed["pinnedCommit"] == c.PINNED_COMMIT)
check("A6 no source feeds a denied basename", all(not any(c.fnmatchcase(Path(s["pathGlob"]).name, g) for g in allow["denyAlways"]["basenameGlobs"]) for s in allow["sources"]))

# ---- B. field inventory (markdown) == real leaf set == allowlist
real_leaves = set()
for e in evals.values():
    real_leaves |= {p for p, _ in c.flatten(e)}
src = next(s for s in allow["sources"] if s["id"] == "run-evaluation")
allowed_fields, denied_fields = set(src["fields"]), set(src["explicitlyDeniedFields"])
check("B1 18 evaluation files", len(evals) == 18, str(len(evals)))
check("B2 real leaves == allowed + denied", real_leaves == allowed_fields | denied_fields,
      f"extra={sorted(real_leaves - allowed_fields - denied_fields)} missing={sorted((allowed_fields | denied_fields) - real_leaves)}")
check("B3 allowed and denied disjoint", not (allowed_fields & denied_fields))
inventory_md = (PLAN / "contracts" / "evaluation-field-inventory.md").read_text(encoding="utf-8")
rows, doc = [], {}
for line in inventory_md.splitlines():
    if line.startswith("| `"):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows.append(cells)
        doc[cells[0].strip("`")] = cells[4]  # column 5 = Bronze 送信
check("B4 inventory lists every real field once", set(doc) == real_leaves and len(rows) == len(doc), f"{sorted(set(doc) ^ real_leaves)}")
expected_verdict = {p: ("検証のみ" if src["fields"][p].get("store") is False else "可") for p in allowed_fields}
expected_verdict.update({p: "不可" for p in denied_fields})
check("B5 inventory verdicts match allowlist", doc == expected_verdict, str({p for p in doc if doc.get(p) != expected_verdict.get(p)}))

# ---- C. real data passes the allowlist, except exactly the denied free text
bad = {}
for name, e in evals.items():
    if c.check_record("run-evaluation", without_notes(e), allow):
        bad[name] = c.check_record("run-evaluation", without_notes(e), allow)
    notes_only = c.check_record("run-evaluation", e, allow)
    if notes_only != [("DENIED_FIELD", "notes")]:
        bad[name + ":with-notes"] = notes_only
check("C1 18 real evaluations pass; notes alone is rejected", not bad, str(bad))
metas = sorted(RUNS.glob("*/run-meta.yaml"))
bad = {p.parent.name: c.check_record("run-meta", load_yaml(p), allow) for p in metas}
bad = {k: v for k, v in bad.items() if set(v) != {("DENIED_FIELD", "spec.workspaceId"), ("DENIED_FIELD", "spec.promptSha256")}}
check("C2 18 run-meta: only workspaceId/promptSha256 rejected", len(metas) == 18 and not bad, str(bad))
exp_leaves = [(p, v) for p, v in c.flatten(load_yaml(REPO / "experiments/EXP-001-t0-vs-t1/experiment.yaml"))]
exp_src = next(s for s in allow["sources"] if s["id"] == "experiment-spec")
kept = [(p, v) for p, v in exp_leaves if p in exp_src["fields"]]
dropped = {p for p, _ in exp_leaves if p not in exp_src["fields"]}
check("C3 experiment.yaml: kept leaves pass", c.check_leaves("experiment-spec", kept, allow) == [], str(c.check_leaves("experiment-spec", kept, allow)))
check("C4 experiment.yaml: every dropped leaf is explicitly denied (no silent unknowns)",
      all(c.check_leaves("experiment-spec", [(p, "x")], allow)[0][0] == "DENIED_FIELD" for p in dropped), str(sorted(dropped)))

# ---- D. violation corpus
corpus = c.load_json(SYN / "allowlist-violations.json")
for case in corpus["paths"]:
    cls, _ = c.classify_path(case["path"], allow)
    check(f"D path {case['id']}", cls == case["rejectClass"], f"{cls} != {case['rejectClass']}")
base_leaves = {
    "run-evaluation": [(p, v) for p, v in c.flatten(without_notes(next(iter(evals.values()))))],
    "run-meta": [(p, v) for p, v in c.flatten(load_yaml(metas[0])) if p in next(s for s in allow["sources"] if s["id"] == "run-meta")["fields"]],
    "experiment-spec": kept,
}
for case in corpus["records"]:
    leaves = list(base_leaves[case["source"]])
    check(f"D record {case['id']} baseline clean", c.check_leaves(case["source"], leaves, allow) == [])
    for path, value in case["mutate"].get("set", {}).items():
        value = float("nan") if value == "NaN-FLOAT" else value
        index = next((i for i, (p, _) in enumerate(leaves) if p == path), None)
        if index is None:
            leaves.append((path, value))
        else:
            leaves[index] = (path, value)
    leaves = [(p, v) for p, v in leaves if p not in case["mutate"].get("delete", [])]
    got = c.check_leaves(case["source"], leaves, allow)
    check(f"D record {case['id']}", tuple(case["expectViolation"]) in got, str(got))

# ---- E. classification of the pinned tree and the committed inventory
if c.commit_available():
    files = c.tree_files()
    classes = {}
    for path, _sha, _size in files:
        classes.setdefault(c.classify_path(path, allow)[0], []).append(path)
    allow_paths = classes.get("ALLOW_FIELDS", [])
    check("E1 only evaluation/run-meta/experiment are extractable",
          all(Path(p).name in ("evaluation.yaml", "run-meta.yaml", "experiment.yaml") for p in allow_paths), str(allow_paths[:3]))
    check("E2 exactly 18 + 18 + 1 extractable files", len(allow_paths) == 37, str(len(allow_paths)))
    check("E3 every evidence/prompt/patch/trace/attestation is denied",
          all(c.classify_path(p, allow)[0] != "ALLOW_FIELDS" for p, *_ in files if Path(p).name in ("evidence.txt", "prompt.md", "patch.diff", "trace.yaml", "execution-attestation.yaml")))
    check("E4 nothing under infrastructure-failures is extractable",
          all(c.classify_path(p, allow)[0] == "DENY_ALWAYS" for p, *_ in files if "/infrastructure-failures/" in p))
    check("E5 DECISION.md is reference-only", c.classify_path("experiments/EXP-001-t0-vs-t1/DECISION.md", allow)[0] == "CURATED_REF")
    committed = (PLAN / "contracts" / "source-inventory.tsv")
    regenerated = c.inventory_tsv(allow, files)
    if "--regen-inventory" in sys.argv:
        committed.write_text(regenerated, encoding="utf-8")
        print(f"wrote {committed}")
    check("E6 committed inventory == regenerated from the pinned commit", committed.read_text(encoding="utf-8") == regenerated)
    work_blobs = {p: s for p, s, _ in files}
    drift = [p for p in allow_paths if c.blob_sha((REPO / p).read_bytes()) != work_blobs[p]]
    check("E7 working-tree blob SHAs equal pinned commit for extractable files", not drift, str(drift[:3]))
    diff = c.git("diff", "--name-only", c.PINNED_COMMIT, "--", "experiments", "scripts", "schemas", "AGENTS.md", "CLAUDE.md", ".claude", ".codex", ".github", "docs").split()
    status = c.git("status", "--porcelain", "--", "experiments", "scripts", "schemas", "AGENTS.md", "CLAUDE.md", ".claude", ".codex", ".github", "docs").split()
    check("E8 frozen data, scripts, schemas, rules, docs unchanged vs pinned commit", not diff and not status, f"{diff[:3]} {status[:3]}")
else:
    print(f"SKIP E*: commit {c.PINNED_COMMIT} is not available in this clone (shallow?)")

# ---- F. tolerance rules
cases = [
    (5, 5, True), (5, 6, False), (5, 5.0, False), (True, True, True), (True, 1, False), (False, 0, False),
    (0.1 + 0.2, 0.3, True), (1.0, 1.0 + 1e-12, True), (1.0, 1.0 + 1e-8, False), (0.0, 5e-10, True), (0.0, 2e-9, False),
    (150080.66666666666, 150080.67, False),   # display rounding is not canonical precision
    (68022.0, 68022.0004, False),
    (float("nan"), float("nan"), False), (float("inf"), float("inf"), False),
    (None, None, True), (None, 0, False), (0, None, False), (None, 0.0, False),
    ("a", "a", True), ("a", "b", False), ("1", 1, False),
    (1e12, 1e12 + 1, True),   # documents why integer-valued metrics must be typed integer and never compared as float
]
for a, b, want in cases:
    got, _ = c.values_match(a, b)
    check(f"F values_match({a!r}, {b!r})", got == want, f"got {got}")
check("F tolerance constants", c.REL_TOL == 1e-9 and c.ABS_TOL == 1e-9)
check("F diff_trees reports key drift", c.diff_trees({"a": 1}, {"a": 1, "b": 2}) == ["b: only in derived"])
check("F diff_trees int exact", c.diff_trees({"n": 18}, {"n": 17}) == ["n: integer mismatch (exact)"])

# ---- G. fixtures through the canonical comparator plus the analytics screen
eval_validator = cpb.schema_validator(cpb.EVALUATION_SCHEMA)
syn_spec = cpb.load_validated(SYN / "experiment.synthetic.yaml", cpb.schema_validator(cpb.EXPERIMENT_SCHEMA), "Experiment")
check("G0 fixture dir is outside every allowlist source", all(c.classify_path(str(p.relative_to(REPO)), allow)[0] != "ALLOW_FIELDS" for p in SYN.rglob("*.yaml")))
case_dirs = sorted(d for d in (SYN / "cases").iterdir() if d.is_dir())
check("G1 seven anomaly/control cases present", len(case_dirs) == 7, str([d.name for d in case_dirs]))
for d in case_dirs:
    expect = json.loads((d / "expect.json").read_text(encoding="utf-8"))
    files = sorted(d.glob("*-evaluation.yaml"))
    items = [cpb.load_validated(f, eval_validator, "RunEvaluation") for f in files]
    check(f"G {d.name}: synthetic markers", all(i["metadata"]["experiment"].startswith("SYN-") and i["metadata"]["runId"].startswith("SYN-") and "SYNTHETIC" in i["notes"] for i in items))
    result = cpb.compare(items, syn_spec, expect["baseline"], expect["candidate"], {})
    for a in expect["asserts"]:
        try:
            value = get_path(result, a["path"])
        except (KeyError, IndexError) as error:
            check(f"G {d.name} {a['path']}", False, f"missing {error}")
            continue
        if "equals" in a:
            ok = value == a["equals"] and type(value) is type(a["equals"])
        elif "approx" in a:
            ok = c.values_match(float(value), float(a["approx"]))[0]
        else:
            ok = a["contains"] in value
        check(f"G {d.name} {a['path']}", ok, f"got {value!r} want {a}")
    aea = expect["aea"]
    verdicts = c.screen_blocks(result, items, aea["registry"])
    for block, comparable in aea["comparable"].items():
        check(f"G {d.name} {block} comparable", verdicts[block]["comparable"] is comparable, str(verdicts[block]))
    for block, reasons in aea.get("reasons", {}).items():
        check(f"G {d.name} {block} reasons", verdicts[block]["reasons"] == sorted(reasons), str(verdicts[block]))
    for run_id, states in aea.get("valueStates", {}).items():
        item = next(i for i in items if i["metadata"]["runId"] == run_id)
        for path, state in states.items():
            got = c.value_state(item, path, item["metadata"]["condition"])
            check(f"G {d.name} {run_id} {path}", got == state, got)
check("G unmapped canonical problem is rejected, not ignored", c.map_problem("brand new problem text") == "UNMAPPED_PROBLEM")

# ---- H. canonical match on the frozen data (V02/V03 prototype), read-only
def derived_pairs(items):
    blocks = {}
    for e in items:
        blocks.setdefault((e["metadata"]["scenario"], e["metadata"]["blockId"]), {})[e["metadata"]["condition"]] = e
    rows = {}
    for (scenario, block), sides in sorted(blocks.items()):
        t0, t1 = sides["T0"], sides["T1"]
        tok = lambda e: e["efficiency"]["inputTokens"] + e["efficiency"]["outputTokens"]
        rows[block] = {"deltaTotalTokens": tok(t1) - tok(t0), "deltaWallClockMs": t1["efficiency"]["wallClockMs"] - t0["efficiency"]["wallClockMs"],
                       "totalTokensRatio": tok(t1) / tok(t0), "wallClockMsRatio": t1["efficiency"]["wallClockMs"] / t0["efficiency"]["wallClockMs"]}
    mean = lambda xs: sum(xs) / len(xs)
    return {"pairedBlockCount": len(rows), "blocks": rows,
            "meanTotalTokensRatio": mean([tok(s["T1"]) for s in blocks.values()]) / mean([tok(s["T0"]) for s in blocks.values()]),
            "meanWallClockMsRatio": mean([s["T1"]["efficiency"]["wallClockMs"] for s in blocks.values()]) / mean([s["T0"]["efficiency"]["wallClockMs"] for s in blocks.values()])}


def canonical_pairs(result):
    return {"pairedBlockCount": result["pairedBlockCount"],
            "blocks": {b["blockId"]: {"deltaTotalTokens": b["delta"]["totalTokens"], "deltaWallClockMs": b["delta"]["wallClockMs"],
                                      "totalTokensRatio": b["totalTokensRatio"], "wallClockMsRatio": b["wallClockMsRatio"]} for b in result["pairedBlocks"]},
            "meanTotalTokensRatio": result["meanTotalTokensRatio"], "meanWallClockMsRatio": result["meanWallClockMsRatio"]}


all_files = [str(p) for p in eval_files]
excluded_block = seed["comparisonScopes"][1]["excludedBlockIds"][0]
scopes = {"all_18": (all_files, []),
          "excl_env_confounded_16": ([f for f in all_files if excluded_block not in Path(f).parent.name], ["--exclude", f"{excluded_block}=env"])}
DISPLAY = {  # DECISION.md displayed values: (scope, condition, key, decimals, shown)
    ("all_18", "T0", "meanTotalTokens", 2, 68022.0), ("all_18", "T1", "meanTotalTokens", 2, 150080.67),
    ("all_18", "T0", "meanWallClockMs", 2, 44540.11), ("all_18", "T1", "meanWallClockMs", 2, 55777.78),
    ("excl_env_confounded_16", "T0", "meanTotalTokens", 3, 65642.125), ("excl_env_confounded_16", "T1", "meanTotalTokens", 3, 145717.0),
    ("excl_env_confounded_16", "T0", "meanWallClockMs", 3, 40625.0), ("excl_env_confounded_16", "T1", "meanWallClockMs", 3, 56375.0)}
for scope in seed["comparisonScopes"]:
    files, extra = scopes[scope["scope"]]
    items = [without_notes(evals[Path(f).parent.name]) for f in files]
    exp = scope["expected"]
    check(f"H {scope['scope']} run count", len(items) == exp["runs"], str(len(items)))
    code, out, err = run_script(REPO / "scripts/summarize_experiment.py", *files)
    check(f"H {scope['scope']} summarize exit 0", code == 0, err[:200])
    canon = json.loads(out)["EXP-001-t0-vs-t1"]["conditions"]
    derived = c.aggregate_by_condition(items)
    check(f"H {scope['scope']} runs per condition", all(canon[k]["runs"] == exp["runsPerCondition"] for k in canon))
    check(f"H {scope['scope']} summarize == derived (rel/abs 1e-9, ints exact)", not c.diff_trees(canon, derived), str(c.diff_trees(canon, derived)))
    # compare_paired_blocks needs the excluded block present in its input; summarize_experiment has no exclusion option.
    code, out, err = run_script(REPO / "scripts/compare_paired_blocks.py", "--baseline", "T0", "--candidate", "T1", *extra, *all_files)
    check(f"H {scope['scope']} compare exit 0", code == 0, err[:200])
    cres = json.loads(out)
    check(f"H {scope['scope']} paired blocks == {exp['pairedBlocks']}", cres["pairedBlockCount"] == exp["pairedBlocks"] and cres["invalidBlockCount"] == 0)
    check(f"H {scope['scope']} pair metrics match", not c.diff_trees(canonical_pairs(cres), derived_pairs(items)), str(c.diff_trees(canonical_pairs(cres), derived_pairs(items)))[:300])
    seed_blocks = {b["blockId"] for b in seed["blocks"]} - set(scope["excludedBlockIds"])
    check(f"H {scope['scope']} blocks == curated seed", {b["blockId"] for b in cres["pairedBlocks"]} == seed_blocks)
    if scope["excludedBlockIds"]:
        check("H exclusion reason is carried", [b["blockId"] for b in cres["excludedBlocks"]] == scope["excludedBlockIds"])
    for sc, cond, key, nd, shown in DISPLAY:
        if sc == scope["scope"]:
            check(f"H display {sc} {cond} {key}", round(canon[cond][key], nd) == shown, f"{canon[cond][key]!r} vs shown {shown}")
check("H 9 curated blocks, 2 conditions, 18 runs", len(seed["blocks"]) == 9 and sum(1 for _ in eval_files) == 18)
registry = {tuple(x) for x in seed["environmentRegistry"]["entries"]}
check("H all 18 real runs are in the environment registry",
      all((e["executionContext"]["runtime"], e["executionContext"]["model"], e["executionContext"].get("effort")) in registry for e in evals.values()))
real_screen = c.screen_blocks(json.loads(run_script(REPO / "scripts/compare_paired_blocks.py", "--baseline", "T0", "--candidate", "T1", *all_files)[1]),
                              list(evals.values()), seed["environmentRegistry"]["entries"])
check("H real data: 9 blocks comparable, none rejected", len(real_screen) == 9 and all(v["comparable"] and not v["reasons"] for v in real_screen.values()), str(real_screen))
check("H curated attempts: 2 artifact-backed, 1 mention-only, none counted in the 18",
      [a["recordLevel"] for a in seed["attempts"]] == ["artifact_backed", "artifact_backed", "mention_only"]
      and all(a["excludedFromCompleteDenominator"] for a in seed["attempts"]))
check("H attempt rows carry no session-like ids", not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", json.dumps(seed["attempts"])))

# ---- I. stable digest
entries = [(p, s) for p, s, _ in c.tree_files() if c.classify_path(p, allow)[0] == "ALLOW_FIELDS"] if c.commit_available() else [("a", "1"), ("b", "2")]
d0 = c.stable_digest(entries, allow["allowlistVersion"], "t0")
shuffled = entries[:]
random.Random(7).shuffle(shuffled)
check("I1 order independent", c.stable_digest(shuffled, allow["allowlistVersion"], "t0") == d0)
check("I2 re-ingest of identical entries is idempotent", c.stable_digest(entries + entries[:3], allow["allowlistVersion"], "t0") == d0)
changed = [(entries[0][0], "0" * 40)] + entries[1:]
check("I3 blob change changes digest", c.stable_digest(changed, allow["allowlistVersion"], "t0") != d0)
check("I4 allowlist version changes digest", c.stable_digest(entries, "9.9.9", "t0") != d0)
check("I5 transform version changes digest", c.stable_digest(entries, allow["allowlistVersion"], "t1") != d0)
check("I6 git blob sha algorithm", c.blob_sha(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a")

print(f"{TOTAL - len(FAILS)}/{TOTAL} checks passed")
sys.exit(1 if FAILS else 0)
