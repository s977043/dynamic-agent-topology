"""Offline replay. No policy, approval or runtime hooks."""
import hashlib
import json

PIN = "4c01a0c8e966b6965dece32b41c42304e60e7fff7d2ff686cb761424659bdc6a"
FIELDS = ("actual", "expected", "revision")
REASONS = ("implementation", "expectation", "expired")


def sources(raw):
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("only the pinned RR synthetic report is allowed")
    return {row["id"]: row["shadow"][0] for row in json.loads(raw)["rows"]
            if row["id"] in {"02", "03", "06"}}


def compare(left, right):
    if left is None or right is None:
        return "unknown"
    return "ok" if type(left) is type(right) and left == right else "alert"


def mandatory(spec, primary):
    actual, expected = primary.get("actual"), primary.get("expected")
    return {"execution": compare(actual, expected),
            "implementation": compare(actual, spec),
            "expectation": compare(expected, spec),
            "revision": compare(primary.get("revision"), "v1")}


def additional(arm, reason, spec, replay):
    if arm not in ("A", "B", "C", "D"):
        raise ValueError("invalid arm")
    if arm == "A":
        return {}
    if arm == "D":
        keys = FIELDS
    else:
        index = (REASONS.index(reason) + int(arm == "C")) % len(FIELDS)
        keys = (FIELDS[index],)
    return {key: compare(replay.get(key), "v1" if key == "revision" else spec)
            for key in keys}
