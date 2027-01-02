"""Run from this folder in a DAT checkout. Synthetic wiring only, never attest real QA."""
import hashlib
import json
import sys
from pathlib import Path

root = Path.cwd().parents[1]
sys.path.insert(0, str(root / "scripts"))
from evidence_join import digest, join

raw = (root / "fixtures/evidence-join/synthetic.json").read_text()
cases = json.loads(Path("cases.json").read_text())
for case, spec in cases:
    previous = None
    for arm in "ABCD":
        fixture = json.loads(raw)
        plan, rows = fixture["plan"], fixture["records"]
        key = dict(plan["key"], workRef="synthetic454", criterionRef=case,
                   specDigest=hashlib.sha256(spec.encode()).hexdigest(),
                   runRef=case+arm, attemptRef="try1")
        plan["key"] = key
        for row in rows:
            row["key"] = key.copy()
            plan["pins"][row["producer"]] = row["artifactDigest"] = digest(row)
        assert join(plan, rows)["eligible"]
        assert not join(plan, rows[:-1])["eligible"]
        if previous:
            assert not join(plan, rows[:-1]+previous[-1:])["eligible"]
        previous = rows
print("synthetic join OK", len(cases)*4)
