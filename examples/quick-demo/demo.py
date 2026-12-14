"""Reproduce the published EXP-001 comparison from local artifacts."""

import json
from pathlib import Path
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = Path("experiments/EXP-001-t0-vs-t1")
MATRIX = EXPERIMENT / "pilot/run-matrix.yaml"
EXCLUDED_BLOCK = "EXP-001-train-normalize-name-r01"


def summarize(files):
    output = subprocess.check_output(
        [sys.executable, "-B", "scripts/summarize_experiment.py", *files],
        cwd=ROOT,
    )
    conditions = json.loads(output)[EXPERIMENT.name]["conditions"]
    t0, t1 = conditions["T0"], conditions["T1"]
    if not t0["meanTotalTokens"]:
        raise ValueError("T0 mean tokens must be positive to compute the ratio")
    ratio = t1["meanTotalTokens"] / t0["meanTotalTokens"]
    return (
        f"  T0: {t0['runs']} runs, {t0['taskSuccessRate']:.0%} success, "
        f"{t0['meanTotalTokens']:,.2f} mean tokens\n"
        f"  T1: {t1['runs']} runs, {t1['taskSuccessRate']:.0%} success, "
        f"{t1['meanTotalTokens']:,.2f} mean tokens\n"
        f"  Mean token ratio (T1/T0): {ratio:.3f}"
    )


def main():
    subprocess.run(
        [
            sys.executable, "-B", "scripts/validate_pilot.py",
            "--pilot", EXPERIMENT / "pilot/pilot.yaml",
            "--matrix", MATRIX, "--require-complete",
        ],
        cwd=ROOT,
        check=True,
    )
    matrix = yaml.safe_load((ROOT / MATRIX).read_text(encoding="utf-8"))
    all_runs = []
    sensitivity = []
    for run in matrix["spec"]["runs"]:
        path = EXPERIMENT / "runs/pilot-codex" / run["runId"] / "evaluation.yaml"
        evaluation = yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))
        # The summarizer allows partial token coverage. This demo requires every run.
        if not {"inputTokens", "outputTokens"} <= evaluation["efficiency"].keys():
            raise ValueError(f"{path}: incomplete token counts")
        all_runs.append(path)
        if run["blockId"] != EXCLUDED_BLOCK:
            sensitivity.append(path)

    if len(all_runs) != 18 or len(sensitivity) != 16:
        raise ValueError("Expected 18 complete runs and 16 after excluding one pair")
    primary = summarize(all_runs)
    reduced = summarize(sensitivity)
    policy_path = Path("policies/routing/R0_dynamic.yaml")
    rule = yaml.safe_load((ROOT / policy_path).read_text(encoding="utf-8"))["rules"][0]
    inputs = ", ".join(f"{key}={value}" for key, value in rule["when"].items())
    print(f"Selection example (first R0 rule): {inputs} -> {rule['topology']}")
    print(f"Source: {policy_path}\n")
    print("EXP-001 pilot: T0 (single agent) vs T1 (worker + independent verifier)")
    print("All completed runs, including one pair with different environments")
    print(primary)
    print(f"Sensitivity check excluding {EXCLUDED_BLOCK}")
    print(reduced)
    print("Recorded decision for these three scenarios: Keep T0")
    print(f"Sources: {MATRIX} and {EXPERIMENT / 'DECISION.md'}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Quick Demo failed: {exc}")
