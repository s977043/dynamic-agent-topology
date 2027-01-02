"""Run the `run` steps of a GitHub Actions workflow serially and record time and memory per step."""

import argparse
import hashlib
import json
import math
import os
import platform
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

STATUSES = ("passed", "failed", "timeout")
METRICS = ("elapsedSeconds", "maxProcessRssBytes", "peakTreeRssBytes")
POLL_SECONDS = 0.005
TAIL_BYTES = 4000


class InputError(Exception):
    pass


def positive(kind):
    def parse(text):
        value = kind(text)
        if not 0 < value < math.inf:
            raise argparse.ArgumentTypeError("must be a positive finite number")
        return value
    return parse


def load_steps(path: Path) -> list[dict]:
    """Reject anything that would run differently here than on GitHub instead of ignoring it."""
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        jobs = document["jobs"].items()
        if len(jobs) > 1:
            raise InputError("more than one job: job isolation is not reproduced")
        steps = []
        for job_id, job in jobs:
            unsupported = {"env", "defaults"} & document.keys()
            unsupported |= {"env", "defaults", "strategy", "container", "services", "if", "needs",
                            "continue-on-error"} & job.keys()
            if unsupported:
                raise InputError(f"job {job_id}: unsupported keys {sorted(unsupported)}")
            for step in job["steps"]:
                script = step.get("run")
                if not script and not step.get("uses"):
                    raise InputError(f"step {step.get('name')!r}: neither uses nor run")
                if script is None:
                    steps.append({"job": job_id, "name": step.get("name") or step["uses"], "script": None})
                    continue
                name = step.get("name") or f"Run {script.splitlines()[0]}"
                unsupported = step.keys() - {"id", "name", "run"}
                if unsupported or "${{" in script:
                    raise InputError(f"step {name!r}: unsupported {sorted(unsupported) or 'expression'}")
                steps.append({"job": job_id, "name": name, "script": script})
        return steps
    except (OSError, UnicodeDecodeError, yaml.YAMLError, KeyError, TypeError, AttributeError, IndexError) as error:
        raise InputError(f"cannot read workflow: {error!r}") from error


def plan_steps(steps: list[dict], excludes: list[list[str]], setup_names: list[str]) -> None:
    runnable = [step["name"] for step in steps if step["script"] is not None]
    for name in [name for name, _ in excludes] + setup_names:
        if runnable.count(name) != 1:
            raise InputError(f"step name must match exactly one run step: {name!r}")
    reasons = {name: reason.strip() for name, reason in excludes}
    if len(reasons) != len(excludes):
        raise InputError("a step is excluded more than once")
    if not all(reasons.values()):
        raise InputError("an exclusion needs a reason")
    for step in steps:
        step["phase"] = "setup" if step["name"] in setup_names else "check"
        if step["script"] is None:
            step.update(status="not-run", reason="uses step: provided by the GitHub runner, not executable locally")
        elif step["name"] in reasons:
            step.update(status="excluded", reason=reasons[step["name"]])
    if all("status" in step for step in steps):
        raise InputError("no step left to run")


def process_table() -> list[tuple[int, int, int, int]]:
    """(pid, ppid, pgid, rss KiB) of every process, or [] when ps is unavailable."""
    try:
        done = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,pgid=,rss="], capture_output=True, text=True, check=True)
        return [tuple(map(int, line.split())) for line in done.stdout.splitlines()]
    except (OSError, subprocess.CalledProcessError, ValueError):
        return []


def process_tree(root: int) -> list[tuple[int, int, int, int]]:
    table = process_table()
    members = {pid for pid, _, pgid, _ in table if pid == root or pgid == root}
    while True:
        children = {pid for pid, ppid, _, _ in table if ppid in members} - members
        if not children:
            return [row for row in table if row[0] in members]
        members |= children


def kill_tree(root: int) -> None:
    descendants = [row[0] for row in process_tree(root) if row[0] != root]
    try:
        os.killpg(root, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    for pid in descendants:
        try:
            os.kill(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def run_step(script: str, repo: Path, timeout: float, interval: float) -> tuple[dict, str]:
    peaks = []
    done = threading.Event()

    def sample(root: int) -> None:
        while not done.is_set():
            peaks.append(sum(row[3] for row in process_tree(root)))
            done.wait(interval)

    with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryFile() as log:
        script_path = Path(temp) / "step.sh"
        script_path.write_text(script)
        start = time.monotonic()
        process = subprocess.Popen(["bash", "-e", str(script_path)], cwd=repo, stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        sampler = threading.Thread(target=sample, args=(process.pid,))
        sampler.start()
        reaped = timed_out = False
        try:
            while not reaped:
                pid, status, usage = os.wait4(process.pid, os.WNOHANG)
                elapsed = time.monotonic() - start
                if pid:
                    reaped = True
                elif elapsed > timeout:
                    timed_out = True
                    kill_tree(process.pid)
                    _, status, usage = os.wait4(process.pid, 0)
                    reaped = True
                else:
                    time.sleep(POLL_SECONDS)
        finally:
            if not reaped:
                kill_tree(process.pid)
                os.wait4(process.pid, 0)
            done.set()
            sampler.join()
        process.returncode = os.waitstatus_to_exitcode(status)
        log.seek(max(0, log.seek(0, os.SEEK_END) - TAIL_BYTES))
        tail = log.read().decode(errors="replace")

    unit = 1 if sys.platform == "darwin" else 1024
    return {
        "status": "timeout" if timed_out else "failed" if process.returncode else "passed",
        "exitCode": process.returncode,
        "elapsedSeconds": round(elapsed, 3),
        "maxProcessRssBytes": usage.ru_maxrss * unit or None,
        "peakTreeRssBytes": max(peaks, default=0) * 1024 or None,
        "treeSamples": len(peaks),
    }, tail


def summarize(values: list[float | None]) -> dict | None:
    known = [value for value in values if value is not None]
    if not known:
        return None
    return {"n": len(known), "median": round(statistics.median(known), 3), "min": min(known), "max": max(known)}


def serial_totals(steps: list[dict], repeat: int) -> dict:
    totals = {}
    for phase in ("setup", "check"):
        measured = [step for step in steps if step["phase"] == phase and "runs" in step]
        per_iteration = []
        for index in range(repeat):
            runs = [step["runs"][index] for step in measured]
            complete = runs and all(run["status"] == "passed" for run in runs)
            per_iteration.append(round(sum(run["elapsedSeconds"] for run in runs), 3) if complete else None)
        totals[phase] = {"steps": len(measured), "perIterationSeconds": per_iteration,
                         "summary": summarize(per_iteration)}
    return totals


def capture(command: list[str], cwd: Path) -> str | None:
    try:
        return subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def is_dirty(repo: Path) -> bool | None:
    status = capture(["git", "status", "--porcelain"], repo)
    return None if status is None else bool(status)


def ram_bytes() -> int | None:
    try:
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError):
        return None


def load_average() -> list[float] | None:
    """1, 5 and 15 minute load averages."""
    try:
        return [round(value, 2) for value in os.getloadavg()]
    except (AttributeError, OSError):
        return None


def file_record(repo: Path, name: str) -> dict:
    path = (repo / name).resolve()
    try:
        return {"path": path.relative_to(repo).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    except (OSError, ValueError) as error:
        raise InputError(f"cannot read {name} inside the repository") from error


def measure(args: argparse.Namespace) -> dict:
    repo = args.repo.resolve()
    try:
        created = not args.output.exists()
        args.output.open("a").close()
        if created:
            os.unlink(os.path.realpath(args.output))
    except OSError as error:
        raise InputError(f"cannot write the output: {error}") from error
    if shutil.which("bash") is None:
        raise InputError("bash is not on PATH")
    ledger = {
        "startedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "commit": capture(["git", "rev-parse", "HEAD"], repo),
        "workingTreeDirty": {"before": is_dirty(repo)},
        "workflow": file_record(repo, args.workflow),
        "requirements": file_record(repo, args.requirements),
        "host": {"os": platform.system(), "osRelease": platform.release(), "machine": platform.machine(),
                 "logicalCpus": os.cpu_count(), "ramBytes": ram_bytes()},
        "python": {"measure": platform.python_version(),
                   "steps": capture(["python", "-c", "import platform; print(platform.python_version())"], repo)},
        "repeat": args.repeat,
        "timeoutSeconds": args.timeout,
        "sampleIntervalSeconds": args.sample_interval,
        "loadAverage": [],
    }
    steps = load_steps(repo / args.workflow)
    plan_steps(steps, args.exclude, args.setup_step)

    pending = [step for step in steps if "status" not in step]
    for step in pending:
        step["runs"] = []
    for iteration in range(1, args.repeat + 1):
        load_at_start = load_average()
        for step in pending:
            run, tail = run_step(step["script"], repo, args.timeout, args.sample_interval)
            step["runs"].append(run)
            print(f"[{iteration}/{args.repeat}] {run['status']:7} {run['elapsedSeconds']:8.3f}s {step['name']}",
                  file=sys.stderr, flush=True)
            if run["status"] != "passed":
                print(tail, file=sys.stderr, flush=True)
        ledger["loadAverage"].append({"start": load_at_start, "end": load_average()})

    for step in pending:
        statuses = [run["status"] for run in step["runs"]]
        passed = [run for run in step["runs"] if run["status"] == "passed"]
        step["status"] = next((status for status in statuses if status != "passed"), "passed")
        step["counts"] = {status: statuses.count(status) for status in STATUSES}
        step["summary"] = {metric: summarize([run[metric] for run in passed]) for metric in METRICS}
    ledger["workingTreeDirty"]["after"] = is_dirty(repo)
    for step in steps:
        del step["script"]
    return {"ledger": ledger, "serialTotals": serial_totals(steps, args.repeat), "steps": steps}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--workflow", default=".github/workflows/spec-lint.yml", help="path inside the repository")
    parser.add_argument("--requirements", default="requirements-ci.txt", help="path inside the repository")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeat", type=positive(int), default=3)
    parser.add_argument("--timeout", type=positive(float), default=900, help="seconds per step")
    parser.add_argument("--sample-interval", type=positive(float), default=0.2, help="seconds between ps samples")
    parser.add_argument("--exclude", nargs=2, action="append", default=[], metavar=("STEP", "REASON"))
    parser.add_argument("--setup-step", action="append", default=[], metavar="STEP",
                        help="count this step as dependency setup in the serial totals")
    args = parser.parse_args(argv)
    try:
        result = measure(args)
    except InputError as error:
        print(f"input error: {error}", file=sys.stderr)
        return 2
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return 0 if all(step["status"] in ("passed", "excluded", "not-run") for step in result["steps"]) else 1


if __name__ == "__main__":
    sys.exit(main())
