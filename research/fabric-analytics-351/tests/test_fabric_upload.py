#!/usr/bin/env python3
"""Pre-send check of W06 (#351, PR-C): only the allowlisted snapshot becomes a payload. Sends nothing."""
from pathlib import Path
import base64
import gzip
import json
import shutil
import subprocess
import sys
import tempfile

PLAN_ROOT = Path(__file__).resolve().parents[1]
TOOL = PLAN_ROOT / "fabric" / "prepare_upload.py"
FIXTURE = PLAN_ROOT / "fixtures/synthetic/cases/ok-pair/SYN-ok-b1-T0-evaluation.yaml"
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"{'ok  ' if ok else 'FAIL'} {name}{'' if ok else f': {detail}'}")


def run(*args):
    return subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True, text=True)


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    extracted = run(PLAN_ROOT / "scripts" / "aea_extract.py", "--out", tmp / "good")
    good = tmp / "good" / json.loads(extracted.stdout)["snapshot_id"]
    accepted = run(TOOL, good)
    scope = {}
    exec(accepted.stdout, scope)
    sent = {name: gzip.decompress(base64.b64decode(packed)) for name, (_sha, packed) in scope.get("PAYLOAD", {}).items()}
    expected = {p.name: p.read_bytes() for p in good.iterdir()} | {"aea_analyze.py": (PLAN_ROOT / "scripts" / "aea_analyze.py").read_bytes()}
    check("the allowlisted snapshot is accepted and packed unchanged", accepted.returncode == 0 and sent == expected, accepted.stderr)

    def refuse(name, change, needle):
        bad = tmp / name.replace(" ", "-") / good.name
        shutil.copytree(good, bad)
        target = change(bad) or bad
        result = run(TOOL, target)
        check(f"refused without output: {name}", result.returncode == 2 and result.stdout == "" and needle in result.stderr, result.stderr)

    def edit(file, old, new):
        def change(bad):
            text = (bad / file).read_text(encoding="utf-8")
            assert old in text
            (bad / file).write_text(text.replace(old, new, 1), encoding="utf-8")
        return change

    refuse("synthetic file outside the allowlist", lambda bad: shutil.copy(FIXTURE, bad) and None, "files must be exactly")
    refuse("missing table", lambda bad: (bad / "attempt.jsonl").unlink(), "files must be exactly")
    refuse("changed value", edit("run.jsonl", '"input_tokens": 60182', '"input_tokens": 60183'), "run: differs")
    refuse("added field", edit("run.jsonl", '{"acceptance_passed"', '{"notes": "x", "acceptance_passed"'), "run: differs")
    refuse("text in ingested_at", edit("snapshot.jsonl", '"ingested_at": "', '"ingested_at": "note '), "rejected")
    refuse("synthetic run kind", edit("run.jsonl", '"run_kind": "real"', '"run_kind": "synthetic"'), "run: differs")
    refuse("another snapshot id", lambda bad: bad.rename(bad.parent / "snap-other"), "directory name")

print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(not all(results))
