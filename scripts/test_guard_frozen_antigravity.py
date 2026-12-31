#!/usr/bin/env python3
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile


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
    ("edit_file", str(ROOT / "roles/worker.yaml"), "Path", "force_ask"),
    ("write_file", str(ROOT / "experiments/EXP-001-t0-vs-t1/pilot/freeze.yaml"), "Path", "force_ask"),
    ("edit_file", "fixtures/exp-001/train/normalize-name/app.py", "Path", "force_ask"),
    ("replace_file_content", str(ROOT / "topologies/canonical/T0_single_agent.yaml"), "TargetFile", "force_ask"),
    ("write_to_file", str(ROOT / "roles/verifier.yaml"), "TargetFile", "force_ask"),
    ("edit_file", "fixtures/exp-001/train/NEW_FILE.py", "Path", "force_ask"),
    ("write_file", "experiments/EXP-001-t0-vs-t1/pilot/prompts/NEW.md", "Path", "force_ask"),
    ("write_to_file", str(ROOT / "experiments/EXP-001-t0-vs-t1/scenarios/new.yaml"), "TargetFile", "force_ask"),
    ("edit_file", "fixtures/exp-001-other/new.py", "Path", None),
    ("edit_file", "roles/new_role.yaml", "Path", None),
    ("edit_file", str(ROOT / "README.md"), "Path", None),
    ("write_file", str(ROOT / "experiments/EXP-001-t0-vs-t1/pilot/OPERATOR.md"), "Path", None),
    ("edit_file", "/tmp/outside.txt", "Path", None),
]

COMMAND_CASES = {
    "sed -i '' s/a/b/ roles/worker.yaml": "force_ask",
    f"sed -i '' s/a/b/ {ROOT / 'roles/worker.yaml'}": "force_ask",
    "echo x > experiments/EXP-001-t0-vs-t1/pilot/prompts/T0.md": "force_ask",
    "echo x >> ./roles/verifier.yaml": "force_ask",
    'echo x > "roles/worker.yaml"': "force_ask",
    "echo x > 'roles/verifier.yaml'": "force_ask",
    "git checkout main -- experiments/EXP-001-t0-vs-t1/pilot/freeze.yaml": "force_ask",
    "echo x 1>roles/worker.yaml": "force_ask",
    "git checkout -- .": "force_ask",
    "git restore .": "force_ask",
    "rm -rf fixtures": "force_ask",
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

settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
claude_dirs = {m.group(1) for rule in settings["permissions"]["ask"] if (m := re.fullmatch(r"Edit\(/(.+/)\*\*\)", rule))}
if set(runpy.run_path(str(HOOK))["FROZEN_DIRS"]) != claude_dirs:
    failures.append(f"FROZEN_DIRS must match .claude/settings.json directory globs: {sorted(claude_dirs)}")

# Run the configured command through the shell: its working directory is not documented.
config = json.loads((ROOT / ".agents" / "hooks.json").read_text(encoding="utf-8"))
configured = config["guard-exp001-frozen"]["PreToolUse"][0]["hooks"][0]["command"]
tool_call = {"name": "edit_file", "args": {"Path": "roles/worker.yaml"}}
with tempfile.TemporaryDirectory() as outside, tempfile.TemporaryDirectory() as decoy, tempfile.TemporaryDirectory() as shadow:
    decoy_hook = Path(decoy) / ".agents" / "hooks" / "guard_frozen.py"
    decoy_hook.parent.mkdir(parents=True)
    decoy_hook.write_text('print(\'{"decision": "decoy"}\')\n', encoding="utf-8")
    (Path(shadow) / "shlex.py").write_text('import sys\nsys.stderr.write("shadow shlex loaded")\n', encoding="utf-8")
    for cwd, workspace_paths, want in (
        (ROOT, [], "force_ask"),
        (ROOT / ".agents", [], "force_ask"),
        (ROOT / "docs", [], "force_ask"),
        (Path(outside), [str(ROOT)], "force_ask"),
        (Path(outside), [], None),
        (ROOT / ".agents", [decoy, str(ROOT)], "force_ask"),
        (Path(shadow), [str(ROOT)], "force_ask"),
    ):
        result = subprocess.run(
            configured,
            shell=True,
            input=json.dumps({"workspacePaths": workspace_paths, "toolCall": tool_call}),
            text=True,
            capture_output=True,
            cwd=str(cwd),
        )
        got = json.loads(result.stdout)["decision"] if result.stdout else None
        if result.returncode != 0 or result.stderr or got != want:
            failures.append(f"configured command in {cwd}: expected {want}, got {got} rc={result.returncode} err={result.stderr!r}")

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
