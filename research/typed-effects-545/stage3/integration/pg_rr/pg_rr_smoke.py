"""Offline integration smoke, strictly synthetic. No network or actual approvals."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

def verify_pin(root, row):
    p = (root / row["relative"]).resolve()
    if not p.is_relative_to(root):
        raise ValueError("pin path escaped source root")
    raw = p.read_bytes()
    git_blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    if git_blob != row["blob"]:
        raise ValueError("pinned source blob mismatch: " + row["relative"])
    return raw

def pg_check(root):
    sys.path.insert(0, str(root / "scripts" / "ai-loop"))
    import c3_contract
    import plan_contract
    task = root / "TASK-9901"  # fixture only, never a real task directory
    (task / "approvals").mkdir(parents=True)
    for name in c3_contract.ARTIFACTS:
        (task / name).write_text(f"DAT545 Stage 3 wholly synthetic {name}\n", encoding="utf-8")
    approval = task / "approvals" / "c3.json"
    payload = {
        "task_id": "TASK-9901", "phase": "C-3", "c3_status": "APPROVED",
        "plan_hash": c3_contract.sha256_of_file(task / "plan.md"),
    }
    approval.write_text(json.dumps(payload), encoding="utf-8")
    record = plan_contract.build_record(task)
    assert plan_contract.validate_record(task, record) == []
    approval_digest = record["approval_ref"]["approval_digest"]
    package_digest = record["plan_ref"]["plan_package_hash"]
    record_digest = hashlib.sha256(json.dumps(record,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    # Exact approval-byte identity, even when parsed approval semantics unchanged.
    approval.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    assert "approval_ref is stale or mismatched" in plan_contract.validate_record(task, record)
    approval.write_text(json.dumps(payload), encoding="utf-8")
    (task / "todo.md").write_text("synthetic modified task\n", encoding="utf-8")
    assert "plan_ref is stale or mismatched" in plan_contract.validate_record(task, record)
    return {"valid": True, "changedApprovalHold": True, "changedPlanPackageHold": True,
            "syntheticOnly": True, "mayExecute": False,
            "approvalArtifactDigest": approval_digest, "planPackageDigest": package_digest, "recordDigest": record_digest}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pinned_source_root", type=Path)
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    root = args.pinned_source_root.resolve()
    pins = json.loads((HERE / "pg-rr-pins.json").read_text(encoding="utf-8"))
    assert len(pins) == 14
    sys.dont_write_bytecode = True
    # Re-materialize only verified bytes into a new temp to avoid stale fixtures.
    with tempfile.TemporaryDirectory(prefix="dat545-stage3-smoke-") as tmp:
        verified = Path(tmp)
        for row in pins:
            raw = verify_pin(root, row)
            target = verified / row["relative"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        pg = pg_check(verified / "PlanGate")
        node = subprocess.run([args.node, "--version"], capture_output=True, check=True, text=True, timeout=10).stdout.strip()
        rr_run = subprocess.run(
            [args.node, str(HERE / "rr-smoke.mjs"), str(verified)],
            capture_output=True, check=True, text=True, timeout=30,
        )
        rr = json.loads(rr_run.stdout)
    return {"pinnedBlobs": 14, "nodeVersion": node, "node22Supported": node.startswith("v22."),
            "PG": pg, "RR": rr, "shadowOnly": True}

if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
