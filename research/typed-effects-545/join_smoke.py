"""Check the pinned DAT join without promoting synthetic receipts to real evidence."""
import copy
import importlib.util
import json
import sys
from pathlib import Path
from shadow import ROOT, audit

def main(source):
    spec = importlib.util.spec_from_file_location("pinned_join", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    case = json.loads((ROOT / "cases.json").read_text())[0]
    assert audit(case, "D")["verdict"] == "PASS"
    key = dict(repoRef="synthetic-repo", fullRevision="a"*40, workRef="synthetic-545",
               criterionRef="AC1", specDigest="b"*64, runRef="synthetic-run",
               attemptRef="synthetic-attempt")
    # No synthetic PASS is translated into verified QA, observed capability, or execution.
    data = {
        "specification": {"specState": "current"},
        "capability": {"client": "synthetic-only", "capabilityDigest": "c"*64, "mode": "declared"},
        "execution": {"execution": "unknown", "observedEvents": 0, "authorization": "unknown"},
        "verification": {"verification": "unknown", "audit": "unknown", "kind": "target"},
    }
    rows = [dict(version="v1", evidenceType=k, key=key, sourceRevision="a"*40,
                 procedureRef="synthetic-shadow", observedAt="2027-01-02T00:00:00Z",
                 data=v) for k,v in data.items()]
    for row in rows:
        row["artifactDigest"] = module.digest(row)
    plan = dict(version="v1", key=key, asOf="2027-01-02T00:00:01Z", ttlSeconds=60,
                independentQA=False, pins={r["evidenceType"]:r["artifactDigest"] for r in rows})
    first = module.join(plan, rows)
    assert first["joinStatus"] == "matched" and first["eligible"] is False
    assert first["verification"] == "unknown" and first["authorization"] == "unknown"
    bad = copy.deepcopy(rows)
    bad[-1]["data"]["verification"] = "passed"
    second = module.join(plan, bad)
    assert second["joinStatus"] == "mismatch" and second["eligible"] is False
    print(json.dumps({"matched_but_ineligible": first, "tampered_ineligible": second}, indent=2, sort_keys=True))

if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) == 2 else ROOT.parents[1] / "scripts/evidence_join.py")
