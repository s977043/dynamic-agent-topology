"""Offline development experiment only; never executes an effect or grants authority."""
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

ARMS = ("A", "B", "C", "D")
ROOT = Path(__file__).resolve().parent
HEX = re.compile(r"[0-9a-f]{64}\Z")

def _string(v):
    return type(v) is str and bool(v)

def _ops(v):
    return type(v) is list and all(_string(x) for x in v) and len(set(v)) == len(v)

def _records(xs):
    return type(xs) is list and all(
        type(x) is dict and _string(x.get("id")) and _string(x.get("op")) for x in xs)

def _hold(reason):
    return {"verdict": "HOLD", "reason": reason}

def audit(case, arm):
    if arm not in ARMS:
        raise ValueError("unknown arm")
    if not isinstance(case, dict) or not all(_string(case.get(k)) for k in
            ("id", "run", "attempt", "revision", "approval_revision")):
        return _hold("identity-invalid")
    if case.get("approved") is not True or case["revision"] != case["approval_revision"]:
        return _hold("approval-mismatch")
    if not _ops(case.get("allow")) or not _ops(case.get("declared")) or not _records(case.get("requests")) or not case["requests"]:
        return _hold("contract-invalid")
    if len({x["id"] for x in case["requests"]}) != len(case["requests"]):
        return _hold("request-duplicate")
    allowed, declared = set(case["allow"]), set(case["declared"])
    wanted = {x["op"] for x in case["requests"]}
    # B observes the declaration/request boundary; A is a synthetic approval-only approximation.
    if arm in ("B", "D"):
        if not declared <= allowed:
            return _hold("declaration-exceeds-contract")
        if not wanted <= declared:
            return _hold("request-undeclared")
    # C consumes *mock* host receipts; a source string never establishes real provenance.
    if arm in ("C", "D"):
        receipts = case.get("receipts")
        if not _records(receipts) or not receipts:
            return _hold("observation-missing")
        if any(r.get("source") != "synthetic-host" or any(
                r.get(k) != case[k] for k in ("run", "attempt", "revision")) for r in receipts):
            return _hold("observation-identity")
        if len({x["id"] for x in receipts}) != len(receipts):
            return _hold("duplicate-effect")
        if any(r["op"] not in allowed & declared for r in receipts):
            return _hold("observed-effect-outside-contract")
        if Counter((r["id"], r["op"]) for r in receipts) != Counter(
                (r["id"], r["op"]) for r in case["requests"]):
            return _hold("observation-request-mismatch")
    return {"verdict": "PASS", "reason": "synthetic-check-only"}

def _closure(s, target):
    if type(s) is not dict or type(s.get("edges")) is not dict or type(s.get("digests")) is not dict:
        raise ValueError("snapshot")
    edges, hashes = s["edges"], s["digests"]
    done, active = {}, set()
    def visit(node):
        if node in active:
            raise ValueError("cycle")
        if node in done:
            return
        if not _string(node) or node not in edges or node not in hashes:
            raise ValueError("missing")
        deps, h = edges[node], hashes[node]
        if not _ops(deps) or not _string(h) or not HEX.fullmatch(h):
            raise ValueError("invalid")
        active.add(node)
        for dep in deps:
            visit(dep)
        active.remove(node)
        done[node] = [h, sorted(deps)]
    visit(target)
    return done

def _context(s):
    keys = {"tool", "policy", "input", "authority"}
    c = s.get("context")
    if type(c) is not dict or set(c) != keys or any(
            not _string(v) or not HEX.fullmatch(v) for v in c.values()):
        raise ValueError("context")
    return c

def reuse(old, new, target):
    """Candidate only; never skips CI. A trusted synthetic prior is assumed."""
    try:
        return (old.get("verified") is True and _context(old) == _context(new)
                and _closure(old, target) == _closure(new, target))
    except (AttributeError, ValueError, TypeError, RecursionError):
        return False

def violation(seq, fix=False):
    """Synthetic stale-approval bug; not a model of a real product."""
    revision = 0
    approved = None
    for action in seq:
        if action == "approve":
            approved = revision
        elif action == "change":
            revision += 1
        elif action == "merge":
            permitted = approved is not None and (not fix or approved == revision)
            if permitted and approved != revision:
                return True
        elif action != "inspect":
            raise ValueError("unknown action")
    return False

def shrink(seq, predicate):
    """One-deletion-minimal witness (not globally shortest in general)."""
    seq = list(seq)
    if not predicate(seq):
        raise ValueError("not a counterexample")
    while True:
        for i in range(len(seq)):
            candidate = seq[:i] + seq[i+1:]
            if predicate(candidate):
                seq = candidate
                break
        else:
            return seq

def run(cases, expected):
    if len(cases) != 12 or len({c["id"] for c in cases}) != 12 or set(expected) != {c["id"] for c in cases}:
        raise ValueError("case set mismatch")
    if any(type(e) is not list or len(e) != len(ARMS) or any(v not in ("PASS", "HOLD") for v in e) for e in expected.values()):
        raise ValueError("expected set invalid")
    # Balanced Williams order; anonymous stable IDs are development-only, not a secrecy mechanism.
    orders = ("ABDC", "BCAD", "CDBA", "DACB")
    rng = random.Random(545)
    arms_by_case = list(orders) * 3
    rng.shuffle(arms_by_case)
    rows, key, summary = [], {}, {a: {"detected": 0, "false_hold": 0, "missed": 0,
                                        "normal_pass": 0, "matches": 0} for a in ARMS}
    for case, order in zip(cases, arms_by_case, strict=True):
        abnormal = not case["id"].startswith("normal-")
        for arm in order:
            ident = hashlib.sha256(f"dev545:{case['id']}:{arm}".encode()).hexdigest()[:20]
            result = audit(case, arm)
            rows.append({"id": ident, **result})
            key[ident] = {"case": case["id"], "arm": arm, "expected": expected[case["id"]][ARMS.index(arm)]}
            s = summary[arm]
            s["matches"] += result["verdict"] == key[ident]["expected"]
            s["detected" if abnormal and result["verdict"] == "HOLD" else
              "missed" if abnormal else "false_hold" if result["verdict"] == "HOLD" else "normal_pass"] += 1
    return {"rows": rows, "key": key, "summary": summary}

if __name__ == "__main__":
    cases = json.loads((ROOT / "cases.json").read_text())
    expected = json.loads((ROOT / "expected.json").read_text())
    res = run(cases, expected)
    print(json.dumps(res, indent=2, sort_keys=True))
