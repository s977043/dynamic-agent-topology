#!/usr/bin/env python3
"""Checks of the second Fabric run (#351: V03, V04, V05, V09) that need no Spark. Sends nothing."""
import sys

sys.dont_write_bytecode = True

from pathlib import Path
import copy
import json
import shutil
import tempfile

PLAN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN_ROOT / "fabric"))
import prepare_followup as f  # noqa: E402
import verify_export as v  # noqa: E402
from prepare_upload import c, e  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f": {str(detail)[:400]}"))


def refused(name, action, needle):
    try:
        action()
    except (AssertionError, ValueError) as error:
        check(name, needle in str(error), error)
    else:
        check(name, False, "accepted")


source = f.cell()
check("the cell is ASCII without backslash", source.isascii() and "\\" not in source)
notebook = {}
exec(source.split("# FOLLOWUP SPARK FROM HERE")[0], notebook)
spec, cases = f.synthetic_cases()
check("seven synthetic cases", len(cases) == 7)
run_ids = [row["run_id"] for case in cases.values() for row in case["rows"]]
check("synthetic run ids are unique", len(set(run_ids)) == len(run_ids))


def screen(name, change=lambda rows: rows):
    return notebook["screen"](cases[name], spec, change(copy.deepcopy(cases[name]["rows"])), e.a, c, e)


for name in cases:
    check(f"V04 {name} gives what is expected", screen(name) == [], screen(name))


def put(index, **values):
    def change(rows):
        rows[index].update(values)
        return rows
    return change


for label, name, change in [
    ("a missing value filled with 0", "na-null-missing-zero", put(0, total_tokens=0)),
    ("a state turned into observed", "na-null-missing-zero", put(0, total_tokens_state="observed")),
    ("a not applicable value filled, state kept", "na-null-missing-zero", put(0, verifier_false_accept=0.5)),
    ("an unmeasured value filled, state kept", "na-null-missing-zero", put(0, topology_adherence=0.5)),
    ("a missing input filled with 0, state kept", "na-null-missing-zero", put(0, input_tokens=0)),
    ("an observed 0 turned into null", "zero-denominator", put(0, total_tokens=None)),
    ("one duplicate dropped", "duplicate-condition", lambda rows: [r for r in rows if not r["run_id"].endswith("-again")]),
    ("a missing side filled", "missing-one-side", lambda rows: rows + [rows[0] | {"run_id": "SYN-x", "block_id": "SYN-miss-b2"}]),
    ("an unknown environment relabelled", "unknown-environment", lambda rows: [r | {"runtime": "syn-runtime", "model": "syn-model", "effort": "high"} for r in rows]),
    ("a control mismatch hidden", "control-mismatch", lambda rows: [r | {"runtime": "syn-runtime"} for r in rows]),
    ("a normal pair broken", "ok-pair", lambda rows: rows[1:]),
]:
    check(f"V04 detects {label}", screen(name, change) != [])

tables = e.build_real(c.load_json(c.ALLOWLIST_PATH), c.load_json(PLAN_ROOT / "contracts" / "curated-seed.json"))
pairs, decisions, attempts, runs = (tables[t] for t in ("pair", "decision", "attempt", "run"))
shown = f.shown()


def panel(pairs, decisions, scope):
    return notebook["panel"](pairs, decisions, scope, shown["panels"][scope])


def attempt_lines(attempts, runs, conditions):
    return notebook["attempt_lines"](attempts, runs, conditions, shown["attempts"])


title, bars = panel(pairs, decisions, "all_18")
check("V03 the 18-run panel names the decision as its own", len(bars) == 9 and title.endswith("Decision on this scope: Keep T0"), title)
title, bars = panel(pairs, decisions, "excl_env_confounded_16")
check("V03 the 16-run panel names the exclusion and the scope of the decision",
      len(bars) == 8 and "without train-normalize-name-r01 (environment_confounded)" in title and title.endswith("Sensitivity only. Decision (Keep T0) was made on all_18"), title)
linked = [p | {"decision_ref": "EXP-001/DECISION#judgment", "decision_scope_match": "basis"} for p in pairs]
refused("V03 the decision on the 16-run scope is refused", lambda: panel(linked, decisions, "excl_env_confounded_16"), "wrong scope")
refused("V03 an exclusion without reason is refused", lambda: panel([p | {"exclusion_reason_code": None} for p in pairs], decisions, "excl_env_confounded_16"), "without reason")
R01 = "EXP-001-train-normalize-name-r01"
refused("V03 a lost exclusion row is refused", lambda: panel([p for p in pairs if p["structural_status"] != "excluded"], decisions, "excl_env_confounded_16"), "differ from the record")
refused("V03 a lost pair is refused", lambda: panel([p for p in pairs if p["block_id"] != R01], decisions, "all_18"), "differ from the record")
refused("V03 a changed ratio is refused", lambda: panel([p | {"total_tokens_ratio": 1.0} if p["block_id"] == R01 else p for p in pairs], decisions, "all_18"), "differ from the record")

conditions = {"T0": {"runs": 9}, "T1": {"runs": 9}}
lines = attempt_lines(attempts, runs, conditions)
check("V05 shows the denominator, the record levels and the unknown part",
      lines[0] == 'complete runs 18, by condition {"T0": 9, "T1": 9}' and 'recorded attempts 3 {"artifact_backed": 2, "mention_only": 1}' in lines[1] and lines[1].endswith("unrecorded attempts: unknown") and len(lines) == 5, lines)
check("V05 keeps the undecided attempt undecided", sum("counts as attempt: UNDECIDED" in line for line in lines) == 1, lines)
refused("V05 an attempt in the denominator is refused", lambda: attempt_lines(attempts, runs, conditions | {"T0": {"runs": 10}}), "denominator")
refused("V05 an attempt marked as complete is refused", lambda: attempt_lines([attempts[0] | {"excluded_from_complete_denominator": False}], runs, conditions), "inside the denominator")
refused("V05 an unrecorded attempt is refused", lambda: attempt_lines([*attempts, attempts[0] | {"attempt_id": "ATT-x"}], runs, conditions), "curated record")
refused("V05 lost attempts are refused", lambda: attempt_lines([], runs, conditions), "curated record")
refused("V05 a shifted denominator is refused", lambda: attempt_lines(attempts, runs, {"T0": {"runs": 10}, "T1": {"runs": 8}}), "denominator")


def fixture(edit):
    """The synthetic cases after `edit` changed a copy of the fixture folder, through the pre-send check."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(shutil.copytree(f.SYNTHETIC, Path(tmp) / "synthetic"))
        edit(root)
        f.checked_cases(runs, root)


def replace(name, old, new):
    def edit(root):
        text = (root / name).read_text(encoding="utf-8")
        assert old in text
        (root / name).write_text(text.replace(old, new, 1), encoding="utf-8")
    return edit


OK_RUN = "cases/ok-pair/" + sorted(p.name for p in (f.SYNTHETIC / "cases" / "ok-pair").glob("*-evaluation.yaml"))[0]
fixture(lambda root: None)
refused("send: an unclassified spec field is refused", lambda: fixture(replace("experiment.synthetic.yaml", "  question:", "  extra: x\n  question:")), "unclassified spec fields ['spec.extra']")
refused("send: an unclassified expectation is refused", lambda: fixture(replace("cases/ok-pair/expect.json", '"registry"', '"extra": 1, "registry"')), "unclassified expectation")
refused("send: a name that is not synthetic is refused", lambda: fixture(replace(OK_RUN, "model: syn-model", "model: " + runs[0]["model"])), "not a synthetic fixture")
refused("send: a measured value is refused", lambda: fixture(replace("cases/ok-pair/" + Path(OK_RUN).name, "wallClockMs: ", f"wallClockMs: {runs[0]['wall_clock_ms']} # ")), "equals a measured value")
refused("send: a renamed case is refused", lambda: fixture(lambda root: (root / "cases/ok-pair").rename(root / "cases/REVIEW_MARKER")), "not the approved fixtures")
refused("send: a changed value outside the measured columns is refused", lambda: fixture(replace(OK_RUN, "agentInvocations: ", f"agentInvocations: {runs[0]['agent_invocations']} # ")), "not the approved fixtures")
refused("send: a case added through a symbolic link is refused", lambda: fixture(lambda root: (root / "cases/REVIEW_MARKER").symlink_to(root / "cases/ok-pair")), "symbolic link")
check("send: only the spec fields the analysis reads", {path for path, _ in c.flatten(spec)} == f.SENT_SPEC)

stamped = tables | {"snapshot": [tables["snapshot"][0] | {"ingested_at": "2026-12-11T00:00:00.000001+00:00"}]}


def exported(changed=stamped, edit=lambda text: text, code=source):
    """A Notebook file as Fabric would export it, built from local rows."""
    text = edit("\n".join(notebook["export_lines"]({t: notebook["flatten"](rows) for t, rows in changed.items()})) + "\n")
    path = Path(tmp) / "notebook.ipynb"
    path.write_text(json.dumps({"cells": [{"cell_type": "code", "source": code.splitlines(keepends=True), "outputs": [{"output_type": "stream", "text": text.splitlines(keepends=True)}]}]}), encoding="utf-8")
    return path


with tempfile.TemporaryDirectory() as tmp:
    check("V09 an exported Notebook reproduces every key", v.verify(exported())["result_sha256"] == f.real_result()[1])
    refused("V09 a changed run is refused", lambda: v.verify(exported(stamped | {"run": [runs[0] | {"wall_clock_ms": 1}, *runs[1:]]})), "differs from the canonical output")
    refused("V09 a changed attempt is refused", lambda: v.verify(exported(stamped | {"attempt": attempts[1:]})), "fresh extraction")
    refused("V09 a missing table is refused", lambda: v.verify(exported(edit=lambda text: text.split("\n", 1)[1])), "exported tables")
    refused("V09 damaged text is refused", lambda: v.verify(exported(edit=lambda text: text.replace("run.jsonl ", "run.jsonl " + "0" * 64 + " ", 1).replace(" " + text.split("run.jsonl ")[1].split(" ")[0], "", 1))), "SHA-256")
    refused("V09 other code is refused", lambda: v.verify(exported(code=source + "print(1)\n")), "cells hold the code")

print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(not all(results))
