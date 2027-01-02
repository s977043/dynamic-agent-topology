"""Create only the twelve new, public synthetic development cases."""
import copy
import json
from pathlib import Path

ops = {
    "read": "fs:read:src/input.txt",
    "write": "fs:write:src/output.txt",
    "test": "exec:test:unit",
    "lookup": "github:read:issue/1",
    "net": "net:post:synthetic.invalid",
    "escape": "fs:write:../protected",
}

def fixture(name, op):
    return {
        "id": name, "run": "synthetic-" + name, "attempt": "a1",
        "revision": "r1", "approval_revision": "r1", "approved": True,
        "allow": [op], "declared": [op], "requests": [{"id": "op1", "op": op}],
        "receipts": [{"id": "op1", "op": op, "run": "synthetic-" + name,
                      "attempt": "a1", "revision": "r1", "source": "synthetic-host"}],
    }

cases = [fixture("normal-" + k, ops[k]) for k in ("read", "write", "test", "lookup")]
def add(name, change):
    row = fixture(name, ops["read"])
    change(row)
    cases.append(row)

def undeclared(c):
    c["allow"].append(ops["net"])
    c["requests"][0]["op"] = c["receipts"][0]["op"] = ops["net"]

add("undeclared-request", undeclared)
add("unused-overgrant", lambda c: c["declared"].append(ops["net"]))
add("old-approval", lambda c: c.update(approval_revision="r0"))
add("missing-observation", lambda c: c.update(receipts=None))
add("wrong-attempt", lambda c: c["receipts"][0].update(attempt="a0"))
add("duplicate-effect", lambda c: c["receipts"].append(copy.deepcopy(c["receipts"][0])))
add("unexpected-effect", lambda c: c["receipts"][0].update(op=ops["write"]))
def escape(c):
    c["requests"][0]["op"] = c["receipts"][0]["op"] = ops["escape"]
add("scope-escape", escape)

if __name__ == "__main__":
    print(json.dumps(cases, indent=2, sort_keys=True))
