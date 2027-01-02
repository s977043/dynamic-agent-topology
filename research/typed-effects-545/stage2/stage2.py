"""Synthetic, offline research. Public fixture credentials confer no authority.

HMAC models caller-pinned role trust. It does not establish actual host/operator identity.
No effect, authorization, CI skip, or production decision is executed by this module.
"""
import copy
import hashlib
import hmac
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEX = re.compile(r"[0-9a-f]{64}\Z")
TOKEN = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
# These are logical fixture resource names, never filesystem access.
RESOURCE = re.compile(r"synthetic/[a-z0-9_-]+(?:/[a-z0-9_-]+)*\Z")
ROLES = ("approval", "host", "inventory", "qa")

class Invalid(ValueError):
    pass

def require(condition, reason):
    if not condition:
        raise Invalid(reason)

def exact(obj, keys, reason):
    require(type(obj) is dict and set(obj) == set(keys), reason)

def canonical(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")

def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()

def hex_digest(s):
    return type(s) is str and HEX.fullmatch(s) is not None

def validate_trust(keys):
    exact(keys, ROLES, "trust-roles")
    require(all(type(v) is bytes and len(v) == 32 for v in keys.values()), "trust-key-shape")
    require(len(set(keys.values())) == len(ROLES), "trust-role-separation")

def mac(role, payload, key):
    return hmac.new(key, canonical({"domain": "DAT545-stage2-v1", "role": role, "payload": payload}), hashlib.sha256).hexdigest()

def envelope(role, payload, key):
    """Fixture signing helper; not a real signer or authority."""
    return {"role": role, "payload": copy.deepcopy(payload), "mac": mac(role, payload, key)}

def verify(env, role, keys):
    exact(env, ("role", "payload", "mac"), "envelope-shape")
    require(env["role"] == role, "issuer-role")
    require(hex_digest(env["mac"]), "mac-shape")
    require(hmac.compare_digest(env["mac"], mac(role, env["payload"], keys[role])), "mac-mismatch")
    return env["payload"]

def validate_context(ctx):
    exact(ctx, ("run", "attempt", "revision"), "context-shape")
    require(all(type(ctx[k]) is str and TOKEN.fullmatch(ctx[k]) for k in ("run", "attempt")), "context-id")
    require(hex_digest(ctx["revision"]), "revision-shape")

def ops(items):
    require(type(items) is list, "operations-shape")
    result = []
    for item in items:
        exact(item, ("kind", "resource"), "operation-shape")
        require(item["kind"] in ("read", "write") and type(item["resource"]) is str
                and RESOURCE.fullmatch(item["resource"]), "operation-scope")
        result.append((item["kind"], item["resource"]))
    require(len(set(result)) == len(result), "operation-duplicate")
    return set(result)

def validate_contract(contract, ctx):
    exact(contract, ("context", "allow", "declared", "requests"), "contract-shape")
    require(contract["context"] == ctx, "contract-context")
    allowed, declared = ops(contract["allow"]), ops(contract["declared"])
    require(declared <= allowed, "declaration-scope")
    require(type(contract["requests"]) is list, "requests-shape")
    ids = set()
    for row in contract["requests"]:
        exact(row, ("id", "op"), "request-shape")
        require(type(row["id"]) is str and TOKEN.fullmatch(row["id"]) and row["id"] not in ids, "request-id")
        ids.add(row["id"])
        require(ops([row["op"]]) <= declared, "request-outside-contract")

def result(verdict, reason):
    return {"verdict": verdict, "reason": reason, "mayExecute": False, "maySkip": False}

def audit(contract, approval, receipt, expected_context, now, keys):
    try:
        validate_trust(keys)
        validate_context(expected_context)
        validate_contract(contract, expected_context)
        require(type(now) is int and now >= 0, "time-invalid")
        a = verify(approval, "approval", keys)
        exact(a, ("context", "contractDigest", "approved", "issued", "expires"), "approval-shape")
        require(a["context"] == expected_context and a["contractDigest"] == digest(contract), "approval-binding")
        require(a["approved"] is True and type(a["issued"]) is int and type(a["expires"]) is int
                and 0 <= a["issued"] <= now < a["expires"], "approval-invalid-or-expired")
        r = verify(receipt, "host", keys)
        exact(r, ("context", "contractDigest", "approvalDigest", "complete", "outcome", "events"), "receipt-shape")
        require(r["context"] == expected_context and r["contractDigest"] == digest(contract)
                and r["approvalDigest"] == digest(approval), "receipt-binding")
        require(r["complete"] is True and r["outcome"] == "completed", "receipt-incomplete-or-unknown")
        expected_events = [dict(row, status="completed") for row in contract["requests"]]
        require(type(r["events"]) is list and r["events"] == expected_events, "event-mismatch")
        return result("CONSISTENT", "synthetic-pinned-authentication-and-completion")
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as e:
        return result("HOLD", str(e) if isinstance(e, Invalid) else "invalid-input")

def graph(snapshot, context):
    exact(snapshot, ("context", "edges", "content"), "graph-shape")
    require(snapshot["context"] == context, "graph-context")
    exact(context, ("policy", "tool", "input", "authority"), "graph-context-shape")
    require(all(hex_digest(v) for v in context.values()), "graph-context-digest")
    edges, content = snapshot["edges"], snapshot["content"]
    require(type(edges) is dict and type(content) is dict and set(edges) == set(content) and bool(edges), "graph-inventory-shape")
    for node, deps in edges.items():
        require(type(node) is str and TOKEN.fullmatch(node) and type(deps) is list
                and all(type(d) is str and d in edges for d in deps) and len(set(deps)) == len(deps)
                and type(content[node]) is str, "graph-node")
    active, visited = set(), set()
    def walk(node):
        require(node not in active, "graph-cycle")
        if node in visited:
            return
        active.add(node)
        for dep in edges[node]:
            walk(dep)
        active.remove(node)
        visited.add(node)
    for node in edges:
        walk(node)
    return {"context": context, "edges": {n: sorted(v) for n, v in edges.items()},
            "digests": {n: hashlib.sha256(v.encode("utf-8")).hexdigest() for n,v in content.items()}}

def graph_check(snapshot, signed_inventory, context, snapshot_id, keys):
    observed = graph(snapshot, context)
    expected = verify(signed_inventory, "inventory", keys)
    require(expected == {"snapshotId": snapshot_id, "graph": observed}, "inventory-mismatch")
    return observed

def closure(g, target):
    require(type(target) is str and target in g["edges"], "target-missing")
    out = {}
    def collect(n):
        if n not in out:
            out[n] = [g["digests"][n], g["edges"][n]]
            for dep in g["edges"][n]:
                collect(dep)
    collect(target)
    return out

def reuse(old, new, old_inventory, new_inventory, old_proof, old_id, new_id, context, target, keys):
    try:
        validate_trust(keys)
        require(type(old_id) is str and TOKEN.fullmatch(old_id) and type(new_id) is str
                and TOKEN.fullmatch(new_id) and old_id != new_id, "snapshot-id")
        a = graph_check(old, old_inventory, context, old_id, keys)
        b = graph_check(new, new_inventory, context, new_id, keys)
        proof = verify(old_proof, "qa", keys)
        require(proof == {"snapshotId": old_id, "inventoryDigest": digest(old_inventory),
                          "target": target, "verified": True} and proof["verified"] is True, "prior-qa-binding")
        require(closure(a, target) == closure(b, target), "dependency-delta")
        return result("CANDIDATE", "synthetic-complete-inventory-and-unchanged-closure")
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as e:
        return result("HOLD", str(e) if isinstance(e, Invalid) else "invalid-input")

# Public deterministic fixtures. Not keys from any real authority; no secret material.
def fixture_keys():
    return {role: hashlib.sha256(("PUBLIC-TEST-ONLY:" + role).encode()).digest() for role in ROLES}

def op(kind="write", resource="synthetic/file"):
    return {"kind": kind, "resource": resource}

def effect_fixture(mutation):
    keys = fixture_keys()
    ctx = {"run": "run-stage2", "attempt": "a1", "revision": digest("r1")}
    operation = op("read" if mutation == "read" else "write")
    if mutation == "traversal":
        operation = op(resource="synthetic/../outside")
    elif mutation == "untyped":
        operation = op("unknown")
    no_effect = mutation == "no-effect"
    c = {"context": copy.deepcopy(ctx), "allow": [] if no_effect else [operation],
         "declared": [] if no_effect else [operation], "requests": [] if no_effect else [{"id": "e1", "op": operation}]}
    a_payload = {"context": copy.deepcopy(ctx), "contractDigest": digest(c), "approved": True, "issued": 10,
                 "expires": 20 if mutation == "expired" else 100}
    a = envelope("approval", a_payload, keys["approval"])
    if mutation == "changed-contract":
        c = copy.deepcopy(c)
        c["allow"][0]["resource"] = "synthetic/other"
        c["declared"][0]["resource"] = "synthetic/other"
        c["requests"][0]["op"]["resource"] = "synthetic/other"
    if mutation == "missing-approval":
        a = None
    r_payload = {"context": copy.deepcopy(ctx), "contractDigest": digest(c), "approvalDigest": digest(a),
                 "complete": True, "outcome": "completed", "events": [dict(row, status="completed") for row in c["requests"]]}
    if mutation == "wrong-attempt":
        r_payload["context"]["attempt"] = "a2"
    elif mutation == "wrong-approval":
        r_payload["approvalDigest"] = digest("another approval")
    elif mutation in ("unknown-result", "failed-result"):
        r_payload["outcome"] = mutation.split("-")[0]
    elif mutation == "incomplete":
        r_payload["complete"] = False
    elif mutation == "duplicate":
        r_payload["events"].append(copy.deepcopy(r_payload["events"][0]))
    r = envelope("host", r_payload, keys["host"])
    if mutation == "forged-host":
        r["mac"] = "0" * 64
    elif mutation == "wrong-role":
        r = envelope("approval", r_payload, keys["approval"])
    elif mutation == "missing-receipt":
        r = None
    elif mutation == "stale-revision":
        ctx["revision"] = digest("r2")
    elif mutation == "same-key":
        keys["host"] = keys["approval"]
    return c, a, r, ctx, 30, keys

def graph_fixture(mutation):
    keys = fixture_keys()
    ctx = {key: digest(key) for key in ("policy", "tool", "input", "authority")}
    old = {"context": copy.deepcopy(ctx), "edges": {"test": ["fn"], "fn": ["helper"], "helper": [], "unrelated": []},
           "content": {"test": "test", "fn": "function", "helper": "helper-v1", "unrelated": "unrelated"}}
    new = copy.deepcopy(old)
    if mutation == "unrelated":
        new["content"]["unrelated"] = "changed"
    if mutation == "transitive":
        new["content"]["helper"] = "helper-v2"
    ai = envelope("inventory", {"snapshotId": "old", "graph": graph(old, ctx)}, keys["inventory"])
    bi = envelope("inventory", {"snapshotId": "new", "graph": graph(new, ctx)}, keys["inventory"])
    proof = envelope("qa", {"snapshotId": "old", "inventoryDigest": digest(ai), "target": "test", "verified": True}, keys["qa"])
    if mutation == "shared-omission":
        for snap in (old, new):
            snap["edges"]["fn"] = []
    elif mutation == "forged-inventory":
        bi["mac"] = "0" * 64
    elif mutation == "context":
        new["context"]["authority"] = digest("other")
    elif mutation == "cycle":
        new["edges"]["helper"] = ["test"]
    elif mutation == "missing-blob":
        new["content"].pop("helper")
    elif mutation == "reused-proof":
        proof = envelope("qa", {"snapshotId": "older", "inventoryDigest": digest(ai), "target": "test", "verified": True}, keys["qa"])
    elif mutation == "unsigned-proof":
        proof["mac"] = "0" * 64
    elif mutation == "content-mismatch":
        new["content"]["helper"] = "changed-after-inventory"
    return old, new, ai, bi, proof, "old", "new", ctx, "test", keys

def run_cases(cases):
    require(type(cases) is list and all(type(x) is list and len(x) == 4 for x in cases), "case-shape")
    require(len({x[0] for x in cases}) == len(cases), "duplicate-cases")
    rows = []
    for case, kind, mutation, expected in cases:
        require(kind in ("effect", "graph"), "case-kind")
        r = audit(*effect_fixture(mutation)) if kind == "effect" else reuse(*graph_fixture(mutation))
        rows.append({"id": case, "kind": kind, "expected": expected, "actual": r["verdict"],
                     "reason": r["reason"], "mayExecute": r["mayExecute"], "maySkip": r["maySkip"]})
    return rows

if __name__ == "__main__":
    rows = run_cases(json.loads((ROOT / "cases.json").read_text()))
    print(json.dumps(rows, indent=2, sort_keys=True))
