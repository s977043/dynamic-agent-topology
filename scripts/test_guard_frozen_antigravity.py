#!/usr/bin/env python3
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / ".agents" / "hooks" / "guard_frozen.py"


def run_hook(payload):
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=str(ROOT / ".agents"),
        check=True,
    )
    if result.stderr:
        raise AssertionError(f"unexpected stderr: {result.stderr}")
    if not result.stdout:
        return None
    return json.loads(result.stdout)["decision"]


def edit_decision(tool_name, path, key="Path"):
    return run_hook(
        {
            "hookEventName": "PreToolUse",
            "cwd": str(ROOT),
            "workspacePaths": [str(ROOT)],
            "toolCall": {
                "id": "toolu_test",
                "name": tool_name,
                "args": {key: path},
            },
        }
    )


def command_decision(command):
    return run_hook(
        {
            "hookEventName": "PreToolUse",
            "cwd": str(ROOT),
            "workspacePaths": [str(ROOT)],
            "toolCall": {
                "id": "toolu_test",
                "name": "run_command",
                "args": {"CommandLine": command},
            },
        }
    )


EDIT_CASES = [
    ("edit_file", str(ROOT / "roles/worker.yaml"), "Path", "ask"),
    ("write_file", str(ROOT / "experiments/EXP-001-t0-vs-t1/pilot/freeze.yaml"), "Path", "ask"),
    ("edit_file", "fixtures/exp-001/train/normalize-name/app.py", "Path", "ask"),
    ("replace_file_content", str(ROOT / "topologies/canonical/T0_single_agent.yaml"), "TargetFile", "ask"),
    ("write_to_file", str(ROOT / "roles/verifier.yaml"), "TargetFile", "ask"),
    ("edit_file", str(ROOT / "README.md"), "Path", None),
    ("write_file", str(ROOT / "experiments/EXP-001-t0-vs-t1/pilot/OPERATOR.md"), "Path", None),
    ("edit_file", "/tmp/outside.txt", "Path", None),
]

COMMAND_CASES = {
    "sed -i '' s/a/b/ roles/worker.yaml": "ask",
    f"sed -i '' s/a/b/ {ROOT / 'roles/worker.yaml'}": "ask",
    "echo x > experiments/EXP-001-t0-vs-t1/pilot/prompts/T0.md": "ask",
    "echo x >> ./roles/verifier.yaml": "ask",
    'echo x > "roles/worker.yaml"': "ask",
    "echo x > 'roles/verifier.yaml'": "ask",
    "git checkout main -- experiments/EXP-001-t0-vs-t1/pilot/freeze.yaml": "ask",
    "echo x 1>roles/worker.yaml": "ask",
    "git checkout -- .": "ask",
    "git restore .": "ask",
    "rm -rf fixtures": "ask",
    "cat roles/worker.yaml": None,
    "python scripts/validate_pilot.py --pilot experiments/EXP-001-t0-vs-t1/pilot/pilot.yaml 2>&1 | tail -3": None,
    "python scripts/validate_semantics.py > /tmp/out.txt": None,
    "sed -i '' s/a/b/ docs/README.md": None,
}

failures = []

for raw in ("not json", json.dumps({"toolCall": None}), json.dumps({"toolCall": {"name": "run_command", "args": None}})):
    result = subprocess.run([sys.executable, str(HOOK)], input=raw, text=True, capture_output=True)
    if result.returncode != 0 or result.stderr or result.stdout:
        failures.append(f"hook must fail open on {raw!r}: rc={result.returncode} out={result.stdout!r} err={result.stderr!r}")

for tool_name, path, key, want in EDIT_CASES:
    got = edit_decision(tool_name, path, key=key)
    if got != want:
        failures.append(f"{tool_name}({key}={path!r}): expected {want}, got {got}")

for command, want in COMMAND_CASES.items():
    got = command_decision(command)
    if got != want:
        failures.append(f"run_command({command!r}): expected {want}, got {got}")

if failures:
    for failure in failures:
        print(f"FAIL: {failure}")
    sys.exit(1)
print("Antigravity frozen guard tests passed.")
