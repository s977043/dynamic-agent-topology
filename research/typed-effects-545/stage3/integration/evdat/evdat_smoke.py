"""Shadow-only checks of DAT/EvoHatch/AAT pinned source; no production DB or authority.
Reference files are external to this experiment and must match the exact Git blobs.
"""
from __future__ import annotations
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def checked_sources(refdir: Path):
    pins = json.loads((ROOT / "source-pins.json").read_text())
    assert len(pins) == 4
    result = {}
    for pin in pins:
        raw = (refdir / pin["local"]).read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
        assert blob == pin["blob"], pin["local"]
        result[pin["local"]] = raw
    assert len(result) == 4
    return result


def load_python(source, name):
    namespace = {"__file__": name, "__name__": f"pinned_{name}"}
    exec(compile(source, name, "exec"), namespace)
    return namespace


def dat_smoke(dat):
    key = {
        "repoRef": "fresh-synth-repo", "fullRevision": "a" * 40,
        "workRef": "stage3", "criterionRef": "AC1",
        "specDigest": "b" * 64, "runRef": "run-stage3", "attemptRef": "try1",
    }
    records = []
    for evidence_type, value in [
        ("specification", {"specState": "current"}),
        ("capability", {"client": "fresh-synthetic", "capabilityDigest": "d" * 64, "mode": "declared"}),
        ("execution", {"execution": "unknown", "observedEvents": 0, "authorization": "unknown"}),
        ("verification", {"verification": "unknown", "audit": "unknown", "kind": "target"}),
    ]:
        record = {
            "evidenceType": evidence_type, "version": "v1", "key": copy.deepcopy(key),
            "sourceRevision": "c" * 40, "procedureRef": "synthetic-shadow-only",
            "observedAt": "2027-01-02T00:00:00Z", "data": value,
        }
        record["artifactDigest"] = dat["digest"](record)
        records.append(record)
    plan = {
        "version": "v1", "key": key,
        "pins": {v["evidenceType"]: v["artifactDigest"] for v in records},
        "asOf": "2027-01-02T00:05:00Z", "ttlSeconds": 600, "independentQA": False,
    }
    stale = copy.deepcopy(plan)
    stale["asOf"] = "2027-01-02T00:20:00Z"
    changed = copy.deepcopy(records)
    changed[-1]["data"]["verification"] = "passed"
    results = {
        "matched": dat["join"](plan, records),
        "stale": dat["join"](stale, records),
        "tamper": dat["join"](plan, changed),
    }
    assert results["matched"]["joinStatus"] == "matched"
    assert results["stale"]["joinStatus"] == "stale"
    assert results["tamper"]["joinStatus"] == "mismatch"
    assert all(r["eligible"] is False and r["authorization"] == "unknown" for r in results.values())
    return results


def evo_smoke(evo):
    # SyntheticHost and DurableLedger operate only on these two disposable DBs.
    # Inherited crash-injection env must not affect the smoke.
    os.environ.pop("EVOHATCH_KILL_AT", None)
    with tempfile.TemporaryDirectory(prefix="dat545-stage3-synthetic-") as folder:
        root = Path(folder)
        ledger_path, host_path = root / "ledger.db", root / "host.db"
        ledger = evo["DurableLedger"](str(ledger_path), budget=3, manifest_digest="a" * 64)
        host = evo["SyntheticHost"](str(host_path))
        shutil.copyfile(ledger_path, root / "ledger.before")
        shutil.copyfile(host_path, root / "host.before")
        process = evo["process_event"]
        first = process(ledger, host, "synthetic-event", permitted=lambda: True)
        duplicate = process(ledger, host, "synthetic-event", permitted=lambda: True)
        assert first["status"] == "COMPLETED"
        assert duplicate["status"] == "ALREADY_PROCESSED"
        assert first["result"] == duplicate["result"]
        assert ledger.spent() == 1 and host.adoption_count() == 1
        duplicate_spend = ledger.spent()
        duplicate_adoptions = host.adoption_count()
        revoked = process(ledger, host, "synthetic-denied", permitted=lambda: False)
        assert revoked == {"status": "HOLD", "reason": "permission_revoked"}
        assert host.adoption_count() == 1
        old = ledger.admit("synthetic-takeover")
        new = ledger.admit("synthetic-takeover", on_takeover=lambda g: host.raise_fence("synthetic-takeover", g))
        assert old["generation"] == 1 and new["generation"] == 2
        stale = evo["run_admitted"](ledger, host, "synthetic-takeover", 1, permitted=lambda: True)
        current = evo["run_admitted"](ledger, host, "synthetic-takeover", 2, permitted=lambda: True)
        assert stale["status"] == "STALE_WORKER" and current["status"] == "COMPLETED"
        assert host.adoption_count() == 2
        # Negative control: jointly rolling old DB files back rewinds replay state.
        shutil.copyfile(root / "ledger.before", ledger_path)
        shutil.copyfile(root / "host.before", host_path)
        old_ledger = evo["DurableLedger"](str(ledger_path), budget=3, manifest_digest="a" * 64)
        old_host = evo["SyntheticHost"](str(host_path))
        rolled_back = process(old_ledger, old_host, "synthetic-event", permitted=lambda: True)
        assert rolled_back["status"] == "COMPLETED"
        return {
            "firstSyntheticAdoption": first["status"],
            "sameEventReplay": duplicate["status"],
            "sameResult": first["result"] == duplicate["result"],
            "sameEventBudgetSpend": duplicate_spend,
            "sameEventHostAdoptions": duplicate_adoptions,
            "revoked": revoked,
            "olderAttempt": stale["status"],
            "currentAttempt": current["status"],
            "bothDbRollbackReplay": rolled_back["status"],
            "externalAnchorRequired": True,
            "productionAuthority": "NOT_VERIFIED",
        }


def main(refdir):
    src = checked_sources(refdir)
    dat = dat_smoke(load_python(src["evidence_join.py"], "evidence_join.py"))
    evo = evo_smoke(load_python(src["durable_ledger.py"], "durable_ledger.py"))
    # Pass verified bytes to node over stdin, not mutable files to load afterward.
    payload = json.dumps({
        "source": src["autonomy-tiers.js"].decode("utf-8"),
        "config": json.loads(src["autonomy-tiers.json"]),
    })
    result = subprocess.run(["node", str(ROOT / "aat_smoke.cjs")], input=payload, text=True,
                            check=True, capture_output=True, timeout=30)
    aat = json.loads(result.stdout)
    assert all(r["mayExecute"] is False and r["authorization"] == "NOT_VERIFIED" for r in aat.values())
    return {"DAT": dat, "EvoHatch": evo, "AAT": aat,
            "sourceBlobsVerified": len(src), "mayExecute": False, "maySkip": False,
            "scope": "synthetic-shadow-only"}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3.12 evdat_smoke.py <directory-with-four-pinned-source-files>")
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, indent=2))
