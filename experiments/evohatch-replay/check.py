"""Run and compare two offline EvoHatch mock sessions on a pinned fixture."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

PIN = "f4d2532c304da18f13a4dfb8957bdbd0f3c16e91"
UPSTREAM = "https://github.com/s977043/EvoHatch.git"
MISSION = "examples/mission.search.synthetic.json"
REGISTRY = "examples/models.mock.json"


def summarize_runs(first, second, negative, negative_digest):
    result, trace = first[1:]
    negative_id, negative_result, negative_trace = negative
    rejected = (
        negative_result["status"] == "inconclusive"
        and any(event["event"] == "candidate_rejected" for event in negative_trace)
    )
    expected = (
        result["status"] == "review_passed"
        and result["supported_evidence_ids"] == ["E3"]
        and result["exploration_steps"] == 3
        and result["calls"] == 6
    )
    same = first[1:] == second[1:]
    return {
        "status": result["status"],
        "calls": result["calls"],
        "trace_events": len(trace),
        "same_result_and_trace": same,
        "negative_control": {
            "run_id": negative_id,
            "input_sha256": negative_digest,
            "status": negative_result["status"],
            "rejected": rejected,
        },
        "passed": len({first[0], second[0], negative_id}) == 3 and expected and same and rejected,
    }


def check(repo, evidence_zip=None):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args])

    if git("rev-parse", "HEAD").decode().strip() != PIN:
        raise ValueError(f"EvoHatch HEAD must be {PIN}")

    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
        root = Path(directory)
        # Export committed files so local edits and untracked Python modules cannot enter.
        archive = git("archive", "--format=tar", PIN)
        subprocess.run(["tar", "-xf", "-", "-C", str(root)], input=archive, check=True)
        env = {**os.environ, "PYTHONPATH": str(root / "src")}
        trace_hashes = {}
        evidence = {}

        def run(mission, label, expected_exit=0):
            out = root / label
            process = subprocess.run(
                [sys.executable, "-B", "-s", "-m", "evohatch", "run",
                 "--mission", mission, "--registry", REGISTRY, "--out", str(out)],
                cwd=root, env=env, timeout=30, stdout=subprocess.PIPE,
            )
            if process.returncode != expected_exit:
                raise ValueError(f"{label}: expected EvoHatch exit {expected_exit}, got {process.returncode}")
            try:
                result = json.loads(process.stdout)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{label}: {process.stdout.decode(errors='replace').strip()}") from exc
            run_id = result.pop("run_id")
            raw_trace = (out / f"{run_id}.jsonl").read_bytes()
            trace = [json.loads(line) for line in raw_trace.decode("utf-8").splitlines()]
            terminals = [event for event in trace if event.get("event") == "mission_finished"]
            if (len(terminals) != 1 or terminals[0] != trace[-1]
                    or any(terminals[0].get(key) != result[key]
                           for key in ("status", "calls", "input_tokens", "output_tokens"))):
                raise ValueError(f"{label}: trace finish does not match the result")
            trace_hashes[run_id] = hashlib.sha256(raw_trace).hexdigest()
            if evidence_zip is not None:
                evidence[f"{label}/result.json"] = process.stdout
                evidence[f"{label}/trace.jsonl"] = raw_trace
            return run_id, result, trace

        first, second = run(MISSION, "first"), run(MISSION, "second")
        negative = json.loads((root / MISSION).read_text(encoding="utf-8"))
        negative["oracle_terms"] = ["magnetic tape"]
        negative["exploration"]["sources"]["db_query"]["evidence"]["text"] += " Control tag: magnetic tape."
        negative_path = root / "negative.json"
        negative_path.write_text(json.dumps(negative), encoding="utf-8")
        negative_id, negative_result, negative_trace = run(str(negative_path), "negative", expected_exit=2)
        report = {
            "evohatch_commit": PIN,
            "python": sys.version.split()[0],
            "input_sha256": {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                             for name in (MISSION, REGISTRY)},
            "run_ids": [first[0], second[0]],
            "trace_sha256_by_run_id": trace_hashes,
            **summarize_runs(first, second, (negative_id, negative_result, negative_trace),
                             hashlib.sha256(negative_path.read_bytes()).hexdigest()),
        }
        report_json = json.dumps(report, indent=2)
        if evidence_zip is not None:
            with tempfile.TemporaryDirectory(dir=evidence_zip.parent) as staging:
                staged_zip = Path(staging) / "evidence.zip"
                with ZipFile(staged_zip, "x") as bundle:
                    for name in (MISSION, REGISTRY, "negative.json"):
                        bundle.writestr(name, (root / name).read_bytes())
                    for name, raw in evidence.items():
                        bundle.writestr(name, raw)
                    bundle.writestr("report.json", report_json + "\n")
                os.link(staged_zip, evidence_zip)
        print(report_json)
        return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("evohatch", nargs="?", type=Path,
                        help="Checkout of the pinned EvoHatch commit")
    source.add_argument("--fetch", action="store_true",
                        help="Fetch the pinned public commit into a temporary repository")
    parser.add_argument("--evidence-zip", type=Path,
                        help="Save the synthetic inputs, results, and raw traces to a new ZIP")
    args = parser.parse_args()
    try:
        if args.evidence_zip is not None and args.evidence_zip.exists():
            raise FileExistsError(f"Evidence ZIP already exists: {args.evidence_zip}")
        if args.evohatch is not None:
            return check(args.evohatch.resolve(), args.evidence_zip)
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
            git = ["git", "-C", directory]
            subprocess.run([*git, "init", "--quiet"], check=True, timeout=30)
            subprocess.run([*git, "fetch", "--quiet", "--no-tags", "--depth=1", UPSTREAM, PIN],
                           check=True, timeout=120, env=env)
            subprocess.run([*git, "update-ref", "HEAD", PIN], check=True, timeout=30)
            return check(Path(directory), args.evidence_zip)
    except (ValueError, KeyError, IndexError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"EvoHatch replay error: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
