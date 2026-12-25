#!/usr/bin/env python3
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_agent_guidance.py"


def run(root):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def copy_repo(tmp):
    target = Path(tmp) / "repo"
    shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__"))
    return target


def edit_settings(repo, change):
    path = repo / ".claude" / "settings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data["permissions"]["ask"])
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


failures = []

with tempfile.TemporaryDirectory() as tmp:
    result = run(copy_repo(tmp))
    if result.returncode != 0:
        failures.append("current repository guidance must pass\n" + result.stdout)

with tempfile.TemporaryDirectory() as tmp:
    repo = copy_repo(tmp)
    agents = repo / "AGENTS.md"
    agents.write_text(agents.read_text(encoding="utf-8") + "\nSee `docs/DOES_NOT_EXIST.md`.\n", encoding="utf-8")
    result = run(repo)
    if result.returncode == 0 or "DOES_NOT_EXIST" not in result.stdout:
        failures.append("missing referenced path must fail")

with tempfile.TemporaryDirectory() as tmp:
    repo = copy_repo(tmp)
    edit_settings(repo, lambda ask: ask.remove("Edit(/roles/worker.yaml)"))
    result = run(repo)
    if result.returncode == 0 or "roles/worker.yaml" not in result.stdout:
        failures.append("frozen file without ask rule must fail")

with tempfile.TemporaryDirectory() as tmp:
    repo = copy_repo(tmp)
    edit_settings(repo, lambda ask: ask.append("Edit(/experiments/EXP-001-t0-vs-t1/pilot/**)"))
    result = run(repo)
    if result.returncode == 0 or "non-frozen file" not in result.stdout:
        failures.append("ask rule covering non-frozen files must fail")

with tempfile.TemporaryDirectory() as tmp:
    repo = copy_repo(tmp)

    def shallow_fixture_rule(ask):
        ask.remove("Edit(/fixtures/exp-001/**)")
        ask.append("Edit(/fixtures/exp-001/*)")

    edit_settings(repo, shallow_fixture_rule)
    result = run(repo)
    if result.returncode == 0 or "frozen file has no Edit ask rule: fixtures/exp-001/" not in result.stdout:
        failures.append("single-star ask rule must not cover nested frozen fixture files")

with tempfile.TemporaryDirectory() as tmp:
    repo = copy_repo(tmp)
    (repo / ".agents" / "hooks.json").write_text("{not valid json", encoding="utf-8")
    result = run(repo)
    if result.returncode == 0 or "invalid JSON" not in result.stdout:
        failures.append("invalid .agents/hooks.json must fail")

with tempfile.TemporaryDirectory() as tmp:
    repo = copy_repo(tmp)
    hooks_path = repo / ".agents" / "hooks.json"
    data = json.loads(hooks_path.read_text(encoding="utf-8"))
    data["guard-exp001-frozen"]["PreToolUse"][0]["hooks"][0]["command"] = "python3 hooks/does_not_exist.py"
    hooks_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    result = run(repo)
    if result.returncode == 0 or "does_not_exist.py" not in result.stdout:
        failures.append("missing script referenced by .agents/hooks.json must fail")

if failures:
    for failure in failures:
        print(f"FAIL: {failure}")
    sys.exit(1)
print("Agent guidance validator tests passed.")
