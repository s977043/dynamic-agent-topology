"""Run and compare two offline EvoHatch mock sessions on a pinned fixture."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PIN = "f4d2532c304da18f13a4dfb8957bdbd0f3c16e91"
UPSTREAM = "https://github.com/s977043/EvoHatch.git"
MISSION = "examples/mission.search.synthetic.json"
REGISTRY = "examples/models.mock.json"


def check(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    if git("rev-parse", "HEAD").decode().strip() != PIN:
        raise ValueError(f"EvoHatch HEAD must be {PIN}")

    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
        root = Path(directory)
        # Export committed files so local edits and untracked Python modules cannot enter.
        archive = git("archive", "--format=tar", PIN)
        subprocess.run(["tar", "-xf", "-", "-C", str(root)], input=archive, check=True)
        env = {**os.environ, "PYTHONPATH": str(root / "src")}
        runs = []
        for index in range(2):
            out = root / f"run-{index}"
            result = json.loads(subprocess.check_output(
                [sys.executable, "-B", "-s", "-m", "evohatch", "run",
                 "--mission", MISSION, "--registry", REGISTRY, "--out", str(out)],
                cwd=root, env=env, timeout=30,
            ))
            run_id = result.pop("run_id")
            trace = [json.loads(line) for line in
                     (out / f"{run_id}.jsonl").read_text(encoding="utf-8").splitlines()]
            runs.append((run_id, result, trace))

        first, second = runs
        result, trace = first[1:]
        expected = (
            result["status"] == "review_passed"
            and result["supported_evidence_ids"] == ["E3"]
            and result["exploration_steps"] == 3
            and result["calls"] == 6
            and trace[-1]["event"] == "mission_finished"
            and trace[-1]["status"] == result["status"]
        )
        report = {
            "evohatch_commit": PIN,
            "python": sys.version.split()[0],
            "input_sha256": {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                             for name in (MISSION, REGISTRY)},
            "run_ids": [first[0], second[0]],
            "status": result["status"],
            "calls": result["calls"],
            "trace_events": len(trace),
            "same_result_and_trace": first[1:] == second[1:],
            "passed": first[0] != second[0] and expected and first[1:] == second[1:],
        }
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("evohatch", nargs="?", type=Path,
                        help="Checkout of the pinned EvoHatch commit")
    source.add_argument("--fetch", action="store_true",
                        help="Fetch the pinned public commit into a temporary repository")
    args = parser.parse_args()
    try:
        if args.evohatch is not None:
            return check(args.evohatch.resolve())
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
            git = ["git", "-C", directory]
            subprocess.run([*git, "init", "--quiet"], check=True, timeout=30)
            subprocess.run([*git, "fetch", "--quiet", "--no-tags", "--depth=1", UPSTREAM, PIN],
                           check=True, timeout=120, env=env)
            subprocess.run([*git, "update-ref", "HEAD", PIN], check=True, timeout=30)
            return check(Path(directory))
    except (ValueError, KeyError, IndexError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"EvoHatch replay error: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
