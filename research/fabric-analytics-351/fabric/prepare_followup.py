#!/usr/bin/env python3
"""Print the whole Notebook cell of the second Fabric run (#351: V03, V04, V05, V09). Sends nothing.

    python research/fabric-analytics-351/fabric/prepare_followup.py > cell.py

The payload holds synthetic fixtures, the output the canonical scripts give for them, and analysis code.
Real rows are not in it: the cell reads them from the tables that v08_run.py wrote.
"""
from pathlib import Path
import hashlib
import json
import sys
import tempfile

import yaml

import prepare_upload as p
from prepare_upload import PLAN_ROOT, c, e

sys.path.insert(0, str(c.REPO_ROOT / "scripts"))
import compare_paired_blocks as cpb  # noqa: E402

SYNTHETIC = PLAN_ROOT / "fixtures" / "synthetic"
CODE = ("aea_analyze.py", "aea_contract.py", "aea_extract.py")
STATE_COLUMNS = {"evidence.verifierFalseAccept": "verifier_false_accept_state", "collaboration.topologyAdherence": "topology_adherence_state",
                 "efficiency.inputTokens": "total_tokens_state"}


def synthetic_cases():
    """Run rows of each fixture case with what the canonical script and expect.json say about them."""
    spec = yaml.safe_load((SYNTHETIC / "experiment.synthetic.yaml").read_text(encoding="utf-8"))
    validator, cases = cpb.schema_validator(cpb.EVALUATION_SCHEMA), {}
    for folder in sorted(d for d in (SYNTHETIC / "cases").iterdir() if d.is_dir()):
        items = [cpb.load_validated(f, validator, "RunEvaluation") for f in sorted(folder.glob("*-evaluation.yaml"))]
        rows = [{"snapshot_id": "snap-syn-v04", "run_kind": "synthetic", **e.run_row(item, None, (None, None, None))} for item in items]
        if not all(row["run_id"].startswith("SYN-") and row["experiment"].startswith("SYN-") for row in rows):
            raise ValueError(f"{folder.name}: not a synthetic fixture")
        expect = c.load_json(folder / "expect.json")["aea"]
        cells = {run_id: {STATE_COLUMNS[path]: state for path, state in states.items() if path in STATE_COLUMNS}
                 for run_id, states in expect.get("valueStates", {}).items()}
        for run_id, states in expect.get("valueStates", {}).items():
            if states.get("collaboration.humanInterventions") == "observed":
                cells[run_id]["human_interventions"] = 0
        cases[folder.name] = {
            "rows": rows, "canonical": cpb.compare(items, spec, "T0", "T1", {}), "registry": expect["registry"], "cells": cells,
            "blocks": {b: {"comparable": ok, "reject_reasons": sorted(expect.get("reasons", {}).get(b, []))} for b, ok in expect["comparable"].items()}}
    return spec, cases


def real_result():
    """(snapshot id, SHA-256 of the aggregates) of a fresh local extraction. Only these two strings enter the cell."""
    allowlist = c.load_json(c.ALLOWLIST_PATH)
    tables = e.build_real(allowlist, c.load_json(PLAN_ROOT / "contracts" / "curated-seed.json"))
    snapshot_id = tables["snapshot"][0]["snapshot_id"]
    with tempfile.TemporaryDirectory() as tmp:
        e.write_snapshot(tables, tmp)
        result = e.a.analyze(Path(tmp) / snapshot_id)
    return snapshot_id, hashlib.sha256(json.dumps(result, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def cell():
    spec, cases = synthetic_cases()
    snapshot_id, result = real_result()
    files = {name: (PLAN_ROOT / "scripts" / name).read_bytes() for name in CODE}
    files["expected.json"] = json.dumps({"spec": spec, "cases": cases, "result": result}, ensure_ascii=False, sort_keys=True).encode("utf-8")
    helpers = (PLAN_ROOT / "fabric" / "v08_run.py").read_text(encoding="utf-8").split("# SPARK FROM HERE")[0]
    return p.payload_cell(snapshot_id, files) + helpers + (PLAN_ROOT / "fabric" / "followup_run.py").read_text(encoding="utf-8")


if __name__ == "__main__":
    print(cell(), end="")
