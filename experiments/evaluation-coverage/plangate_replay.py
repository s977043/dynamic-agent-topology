"""Run PlanGate's validator against four states of a public synthetic fixture."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

PIN = "39d28473f5e63e101299669253ee61eb4740f8af"


def replay(repo):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(repo), *args], timeout=30,
        )

    if git("rev-parse", "HEAD").decode().strip() != PIN:
        raise ValueError(f"PlanGate HEAD must be {PIN}")

    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as temporary:
        root = Path(temporary)
        subprocess.run(["tar", "-xf", "-", "-C", str(root)],
                       input=git("archive", "--format=tar", PIN), check=True, timeout=30)
        fixture = root / "fixture-copy"
        shutil.copytree(root / "tests/fixtures/complete-task", fixture)
        plan = fixture / "plan.md"
        receipt = fixture / "approvals/c3.json"
        original_plan, original_receipt = plan.read_bytes(), receipt.read_bytes()
        rows = []

        def observe(label, expected_exit, marker):
            result = subprocess.run(
                ["sh", "bin/plangate", "validate", "--dir", str(fixture)],
                cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=30,
            )
            output = result.stdout + result.stderr
            rows.append({
                "stage": label, "expected_exit": expected_exit, "exit": result.returncode,
                "expected_message": marker, "matched": result.returncode == expected_exit and marker in output,
                "stdout": result.stdout, "stderr": result.stderr,
            })

        observe("baseline", 0, "Result: PASS")
        plan.write_bytes(original_plan + b"\nSynthetic change for DAT #481.\n")
        observe("changed-plan", 1, "plan.md hash MISMATCH")
        receipt.rename(root / "stored-c3.json")
        observe("missing-evidence", 1, "approvals/c3.json not found")
        plan.write_bytes(original_plan)
        (root / "stored-c3.json").rename(receipt)
        observe("restored-fixture", 0, "Result: PASS")
        return {
            "plangate_commit": PIN,
            "original_input_sha256": {
                "plan.md": hashlib.sha256(original_plan).hexdigest(),
                "approvals/c3.json": hashlib.sha256(original_receipt).hexdigest(),
            },
            "stages": rows,
            "passed": all(row["matched"] for row in rows),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plangate", type=Path)
    args = parser.parse_args()
    try:
        result = replay(args.plangate.resolve())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"PlanGate replay error: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(int(not result["passed"]))
