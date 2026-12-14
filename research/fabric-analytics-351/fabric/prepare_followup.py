#!/usr/bin/env python3
"""Print the whole Notebook cell of the second Fabric run (#351: V03, V04, V05, V09). Sends nothing.

    python research/fabric-analytics-351/fabric/prepare_followup.py > cell.py

The payload holds synthetic fixtures, the output the canonical scripts give for them, analysis code, and SHA-256 values
of what the cell must show. Real rows are not in it: the cell reads them from the tables that v08_run.py wrote.
"""
from pathlib import Path
import hashlib
import json
import re
import sys
import tempfile

import yaml

import prepare_upload as p
from prepare_upload import PLAN_ROOT, c, e

sys.path.insert(0, str(c.REPO_ROOT / "scripts"))
import compare_paired_blocks as cpb  # noqa: E402

SYNTHETIC = PLAN_ROOT / "fixtures" / "synthetic"
CODE = ("aea_analyze.py", "aea_contract.py", "aea_extract.py")
RUNS = "experiments/EXP-001-t0-vs-t1"
SENT_SPEC = {"metadata.name", "spec.conditions[].id", "spec.controls.sameRuntime", "spec.controls.sameModel", "spec.controls.sameEffort"}
LOCAL_SPEC = {"apiVersion", "kind", "metadata.version", "metadata.description", "spec.question", "spec.hypothesis", "spec.conditions[].executionRef.kind",
              "spec.conditions[].executionRef.name", "spec.runtimeScope[]", "spec.scenarioSets[].split", "spec.scenarioSets[].path", "spec.metrics.primary[]",
              "spec.controls.freshWorkspacePerRun", "spec.decisionPolicy.minimumRunsPerScenarioPerCondition", "spec.decisionPolicy.criteria[]"}
EXPECT_KEYS = {"registry", "comparable", "reasons", "valueStates", "cells"}
SYNTHETIC_TEXT = re.compile(r"(SYN-|syn-|snap-syn-)[A-Za-z0-9-]+")
WORDS = {"synthetic", "T0", "T1", "high", "low", "pass", "observed", "missing", "not_measured", "not_applicable"}
MEASURED = ("input_tokens", "output_tokens", "total_tokens", "wall_clock_ms")


def sent_spec(spec):
    """The spec fields the analysis reads. A field in neither list is refused, not dropped."""
    unclassified = {path for path, _ in c.flatten(spec)} - SENT_SPEC - LOCAL_SPEC
    if unclassified:
        raise ValueError(f"unclassified spec fields {sorted(unclassified)}")
    return {"metadata": {"name": spec["metadata"]["name"]},
            "spec": {"conditions": [{"id": x["id"]} for x in spec["spec"]["conditions"]],
                     "controls": {k: spec["spec"]["controls"][k] for k in ("sameRuntime", "sameModel", "sameEffort")}}}


def check_synthetic(spec, cases, real_runs):
    """Refuse text that is neither a synthetic name nor a known word, and measurements equal to a real run."""
    for name, case in cases.items():
        rows = case["rows"]
        texts = [name_ for name_ in (spec["metadata"]["name"], *case["blocks"], *case["cells"]) if not name_.startswith("SYN-")]
        for path, value in [leaf for part in (spec, rows, case["registry"], case["cells"]) for leaf in c.flatten(part)]:
            if isinstance(value, str) and value not in WORDS and not SYNTHETIC_TEXT.fullmatch(value):
                texts.append(value)
        texts += [r for b in case["blocks"].values() for r in b["reject_reasons"] if not re.fullmatch("[A-Z_]+", r)]
        if texts or any(not (r["run_id"].startswith("SYN-") and r["experiment"].startswith("SYN-")) for r in rows):
            raise ValueError(f"{name}: not a synthetic fixture {texts[:3]}")
        if set(case["cells"]) - {r["run_id"] for r in rows} or any(set(cells) - set(rows[0]) for cells in case["cells"].values()):
            raise ValueError(f"{name}: expected cells name an unknown run or column")
        for column in MEASURED:
            if {r[column] for r in rows} & {r[column] for r in real_runs} - {None, 0}:
                raise ValueError(f"{name}: {column} equals a measured value")


def approved(folder_root):
    """Refuse fixture files that differ from approved-fixtures.json: case names, rows and expectations are pinned."""
    pinned = c.load_json(PLAN_ROOT / "fabric" / "approved-fixtures.json")["files"]
    links = [str(p.relative_to(folder_root)) for p in folder_root.rglob("*") if p.is_symlink()]
    if folder_root.is_symlink() or links:
        raise ValueError(f"not the approved fixtures: symbolic link {links[:3]}")
    found = {str(p.relative_to(folder_root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder_root.rglob("*")) if p.is_file()}
    if found != pinned:
        raise ValueError(f"not the approved fixtures: {sorted(set(found.items()) ^ set(pinned.items()))[:3]}")


def checked_cases(real_runs, folder_root=SYNTHETIC):
    """What the cell may carry of the fixtures, after every pre-send check."""
    spec, cases = synthetic_cases(folder_root)
    check_synthetic(spec, cases, real_runs)
    approved(folder_root)
    return spec, cases


def synthetic_cases(folder_root=SYNTHETIC):
    """Run rows of each fixture case with what the canonical script and expect.json say about them."""
    spec = yaml.safe_load((folder_root / "experiment.synthetic.yaml").read_text(encoding="utf-8"))
    validator, cases = cpb.schema_validator(cpb.EVALUATION_SCHEMA), {}
    for folder in sorted(d for d in (folder_root / "cases").iterdir() if d.is_dir()):
        items = [cpb.load_validated(f, validator, "RunEvaluation") for f in sorted(folder.glob("*-evaluation.yaml"))]
        rows = [{"snapshot_id": "snap-syn-v04", "run_kind": "synthetic", **e.run_row(item, None, (None, None, None))} for item in items]
        expect = c.load_json(folder / "expect.json")["aea"]
        if set(expect) - EXPECT_KEYS:
            raise ValueError(f"{folder.name}: unclassified expectation {sorted(set(expect) - EXPECT_KEYS)}")
        cases[folder.name] = {
            "rows": rows, "canonical": cpb.compare(items, spec, "T0", "T1", {}), "registry": expect["registry"], "cells": expect.get("cells", {}),
            "blocks": {b: {"comparable": ok, "reject_reasons": sorted(expect.get("reasons", {}).get(b, []))} for b, ok in expect["comparable"].items()}}
    return sent_spec(spec), cases


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def shown():
    """SHA-256 of what V03 and V05 must show, from the curated seed and the canonical script, not from aea_extract.py."""
    seed = c.load_json(PLAN_ROOT / "contracts" / "curated-seed.json")
    validator = cpb.schema_validator(cpb.EVALUATION_SCHEMA)
    items = [cpb.load_validated(f, validator, "RunEvaluation") for f in sorted((c.REPO_ROOT / RUNS / "runs" / "pilot-codex").glob("*/evaluation.yaml"))]
    spec = yaml.safe_load((c.REPO_ROOT / RUNS / "experiment.yaml").read_text(encoding="utf-8"))
    panels = {}
    for scope in (s["scope"] for s in seed["comparisonScopes"]):
        left_out = sorted([x["blockId"], x["reasonCode"], x["sourceRef"]["path"] + "#" + x["sourceRef"]["anchor"]] for x in seed["exclusions"] if x["scope"] == scope)
        ratios = {b["blockId"]: b["totalTokensRatio"] for b in cpb.compare(items, spec, "T0", "T1", {block: reason for block, reason, _ in left_out})["pairedBlocks"]}
        if set(ratios) | {x[0] for x in left_out} != {b["blockId"] for b in seed["blocks"]}:
            raise ValueError(f"{scope}: blocks differ from the curated seed")
        panels[scope] = digest([sorted(map(list, ratios.items())), left_out])
    attempts = sorted([x["attemptId"], x["runId"], x["recordLevel"], x["failureClass"], x["excludedFromCompleteDenominator"], x.get("countsAsAttempt"),
                       x["sourceRef"]["path"], x["sourceRef"]["anchor"]] for x in seed["attempts"])
    return {"panels": panels, "attempts": digest(attempts)}


def real_result():
    """(snapshot id, SHA-256 of the aggregates, run rows) of a fresh local extraction. The rows never enter the cell."""
    allowlist = c.load_json(c.ALLOWLIST_PATH)
    tables = e.build_real(allowlist, c.load_json(PLAN_ROOT / "contracts" / "curated-seed.json"))
    snapshot_id = tables["snapshot"][0]["snapshot_id"]
    with tempfile.TemporaryDirectory() as tmp:
        e.write_snapshot(tables, tmp)
        result = e.a.analyze(Path(tmp) / snapshot_id)
    return snapshot_id, digest(result), tables["run"]


def cell():
    snapshot_id, result, real_runs = real_result()
    spec, cases = checked_cases(real_runs)
    files = {name: (PLAN_ROOT / "scripts" / name).read_bytes() for name in CODE}
    files["expected.json"] = json.dumps({"spec": spec, "cases": cases, "result": result, "shown": shown()}, ensure_ascii=False, sort_keys=True).encode("utf-8")
    helpers = (PLAN_ROOT / "fabric" / "v08_run.py").read_text(encoding="utf-8").split("# SPARK FROM HERE")[0]
    return p.payload_cell(snapshot_id, files) + helpers + (PLAN_ROOT / "fabric" / "followup_run.py").read_text(encoding="utf-8")


if __name__ == "__main__":
    print(cell(), end="")
