"""Reproducible characterization of independent QA limitations (not acceptance tests)."""
import copy
import itertools
import json
from shadow import ROOT, audit, shrink, violation

cases = json.loads((ROOT / "cases.json").read_text())
c = copy.deepcopy(cases[0])
for k in ("allow", "declared"):
    c[k] = ["unknown-effect"]
for k in ("requests", "receipts"):
    for r in c[k]:
        r["op"] = "unknown-effect"
assert audit(c, "D")["verdict"] == "PASS"
c = copy.deepcopy(cases[0])
c["receipts"][0]["status"] = "pending"
assert audit(c, "D")["verdict"] == "PASS"
c = copy.deepcopy(cases[0])
c["requests"] = []; c["receipts"] = []
assert audit(c, "D")["verdict"] == "HOLD"
n = bugs = fixed_bugs = minimal = 0
for size in range(9):
    for seq in itertools.product(("approve", "change", "merge", "inspect"), repeat=size):
        n += 1
        fixed_bugs += violation(seq, fix=True)
        if violation(seq):
            bugs += 1
            reduced = shrink(seq, violation)
            minimal += violation(reduced) and all(
                not violation(reduced[:i] + reduced[i+1:]) for i in range(len(reduced))
            )
assert (n, bugs, fixed_bugs, minimal) == (87381, 20348, 0, 20348)
print(json.dumps(dict(sequences=n, old_violations=bugs, fixed_violations=fixed_bugs,
                      minimal_witnesses=minimal, unknown_effect="PASS",
                      pending_status="PASS", no_effect="HOLD"), sort_keys=True))
