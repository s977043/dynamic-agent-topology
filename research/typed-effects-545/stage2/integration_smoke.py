"""Run only reviewed, fixed-blob functions on new synthetic data.

No checkout, final evaluation fixtures, workflow, network, or live project DB.
The caller supplies six pinned source files; this runner verifies every Git blob hash.
"""
import copy
import hashlib
import importlib.util
import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from stage2 import ROOT, audit, digest, effect_fixture

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def main(refs):
    pins = json.loads((ROOT / "source-pins.json").read_text())
    for row in pins:
        b = (refs / row["local"]).read_bytes()
        assert hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() == row["blob"]
    accepted = effect_fixture("valid")
    shadow = audit(*accepted)
    assert shadow["verdict"] == "CONSISTENT" and shadow["mayExecute"] is False
    contract_digest = digest(accepted[0])
    pg = load_module("pinned_pg", refs / "plangate.py")
    container = {"plan_hash": pg.canonical_hash(accepted[0]), "source_sha": "a"*40,
                 "plan_package_hash": pg.canonical_hash({"contractDigest": contract_digest})}
    reviewers = {m: dict(container, verdict="approve", evidence_ref="synthetic-" + m)
                 for m in ("model_a", "model_b")}
    assert pg.check_snapshot_trio(container, reviewers, True) == []
    changed = copy.deepcopy(reviewers)
    changed["model_b"]["plan_package_hash"] = pg.canonical_hash({"contractDigest": digest("changed")})
    assert pg.check_snapshot_trio(container, changed, True)
    pg_result = {"matching_trio": True, "changed_package_rejected": True, "approval_granted": False}

    dat = load_module("pinned_dat", refs / "dat.py")
    key = dict(repoRef="synthetic-repo", fullRevision="a"*40, workRef="stage2-545",
               criterionRef="AC1", specDigest=contract_digest, runRef="synthetic-run", attemptRef="synthetic-attempt")
    data = {
        "specification": {"specState": "current"},
        "capability": {"client": "synthetic-only", "capabilityDigest": contract_digest, "mode": "declared"},
        "execution": {"execution": "unknown", "observedEvents": 0, "authorization": "unknown"},
        "verification": {"verification": "unknown", "audit": "unknown", "kind": "target"},
    }
    rows = [dict(version="v1", evidenceType=k, key=key, sourceRevision="a"*40,
                 procedureRef="stage2-shadow", observedAt="2027-01-02T00:00:00Z",
                 data=v) for k,v in data.items()]
    for row in rows:
        row["artifactDigest"] = dat.digest(row)
    plan = dict(version="v1", key=key, asOf="2027-01-02T00:00:01Z", ttlSeconds=60,
                independentQA=False, pins={r["evidenceType"]:r["artifactDigest"] for r in rows})
    join = dat.join(plan, rows)
    assert join["joinStatus"] == "matched" and join["eligible"] is False and join["authorization"] == "unknown"
    altered = copy.deepcopy(rows)
    altered[-1]["data"]["verification"] = "passed"
    bad = dat.join(plan, altered)
    assert bad["joinStatus"] == "mismatch" and bad["eligible"] is False

    evo = load_module("pinned_evo", refs / "evo.py")
    with tempfile.TemporaryDirectory(prefix="synthetic-545-") as tmp:
        db = Path(tmp) / "synthetic.sqlite"
        with sqlite3.connect(db) as con:
            con.execute("CREATE TABLE run_ledger(run_id TEXT PRIMARY KEY, manifest_sha256 TEXT)")
            con.executemany("INSERT INTO run_ledger VALUES (?, ?)",
                            [(r,contract_digest) for r in ("equal","mismatch","declared")])
        assert evo.applied_manifest(db,"declared") is None
        evo.record_applied(db,"equal",contract_digest)
        evo.record_applied(db,"mismatch",digest("different"))
        evo.record_applied(db,"unregistered",contract_digest)
        actual = {k:evo.applied_manifest(db,k) for k in ("equal","mismatch","declared","unregistered")}
        assert actual == {"equal":contract_digest,"mismatch":None,"declared":None,"unregistered":None}
    js = json.loads(subprocess.run(["node",str(ROOT/"node_smoke.cjs"),str(refs)], input=json.dumps({
        "contractDigest":contract_digest,"datEligible":join["eligible"],"syntheticMayExecute":shadow["mayExecute"]
    }), capture_output=True,text=True,check=True,timeout=20).stdout)
    return {"verified_source_blobs":len(pins),"synthetic_contract_digest":contract_digest,
            "plangate":pg_result,"dat":{"matched":join,"tampered":bad},"evohatch":actual,**js,
            "production_authorization":"NOT_VERIFIED","production_completion":"NOT_EVALUATED","maySkip":False}

if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
