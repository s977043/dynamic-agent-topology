"""Check the internal consistency of a saved EvoHatch synthetic evidence ZIP."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from check import MISSION, PIN, REGISTRY, summarize_runs

LABELS = ("first", "second", "negative")
INPUTS = (MISSION, REGISTRY, "negative.json")
MEMBERS = {"report.json", *INPUTS, *(
    f"{label}/{name}" for label in LABELS for name in ("result.json", "trace.jsonl")
)}


def verify(path):
    with ZipFile(path) as archive:
        names = archive.namelist()
        if set(names) != MEMBERS or len(names) != len(MEMBERS):
            raise ValueError("unexpected, missing, or duplicate ZIP members")
        report = json.loads(archive.read("report.json"))
        if report["evohatch_commit"] != PIN:
            raise ValueError("unexpected EvoHatch commit")
        negative = report["negative_control"]
        expected_inputs = {**report["input_sha256"], "negative.json": negative["input_sha256"]}
        if set(report["input_sha256"]) != {MISSION, REGISTRY}:
            raise ValueError("unexpected input digest keys")
        for name in INPUTS:
            if hashlib.sha256(archive.read(name)).hexdigest() != expected_inputs[name]:
                raise ValueError(f"input digest mismatch: {name}")
        expected_ids = [*report["run_ids"], negative["run_id"]]
        hashes = report["trace_sha256_by_run_id"]
        if len(expected_ids) != 3 or len(set(expected_ids)) != 3 or set(hashes) != set(expected_ids):
            raise ValueError("invalid run ID mapping")
        runs = []
        for label, run_id in zip(LABELS, expected_ids, strict=True):
            result = json.loads(archive.read(f"{label}/result.json"))
            if result["run_id"] != run_id:
                raise ValueError(f"run ID mismatch: {label}")
            raw = archive.read(f"{label}/trace.jsonl")
            if hashlib.sha256(raw).hexdigest() != hashes[run_id]:
                raise ValueError(f"trace digest mismatch: {label}")
            events = [json.loads(line) for line in raw.splitlines()]
            terminals = [event for event in events if event["event"] == "mission_finished"]
            if (len(terminals) != 1 or terminals[0] != events[-1]
                    or any(terminals[0][key] != result[key]
                           for key in ("status", "calls", "input_tokens", "output_tokens"))):
                raise ValueError(f"trace finish disagrees with result: {label}")
            del result["run_id"]
            runs.append((run_id, result, events))
        summary = summarize_runs(*runs, expected_inputs["negative.json"])
        for key, value in summary.items():
            if report[key] != value:
                raise ValueError(f"report disagrees with archived results: {key}")
    return {"verified_runs": len(expected_ids), "verified_inputs": len(INPUTS),
            "experiment_passed": summary["passed"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--require-pass", action="store_true",
                        help="Exit 1 if the archive is consistent but the experiment failed")
    args = parser.parse_args()
    try:
        result = verify(args.archive)
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        parser.exit(2, f"Evidence ZIP error: {exc}\n")
    print(json.dumps(result))
    if args.require_pass and not result["experiment_passed"]:
        raise SystemExit(1)
