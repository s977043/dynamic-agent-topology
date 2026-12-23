"""Offline #391 experiment. Only the caller's pre-frozen synthetic plan is trusted."""

from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import re

EVIDENCE_TYPES = {"specification", "capability", "execution", "verification"}
KEYS = {
    "repoRef",
    "fullRevision",
    "workRef",
    "criterionRef",
    "specDigest",
    "runRef",
    "attemptRef",
}
FIELDS = {
    "evidenceType",
    "version",
    "key",
    "sourceRevision",
    "procedureRef",
    "artifactDigest",
    "observedAt",
    "data",
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(record):
    content = {k: v for k, v in record.items() if k != "artifactDigest"}
    return hashlib.sha256(canonical(content).encode()).hexdigest()


def timestamp(value):
    if (
        not isinstance(value, str)
        or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",
            value,
        )
        or value.endswith("-00:00")
    ):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def hex_id(value, size=64):
    return (
        isinstance(value, str)
        and len(value) == size
        and re.fullmatch("[a-f0-9]+", value)
    )


def known(value):
    return (
        isinstance(value, str)
        and value.strip() == value
        and value.lower() not in ("", "unknown")
    )


def valid_data(evidence_type, data):
    if not isinstance(data, dict):
        return False
    if evidence_type == "specification":
        return data == {"specState": "current"}
    if evidence_type == "capability":
        return (
            set(data) == {"client", "capabilityDigest", "mode"}
            and known(data["client"])
            and hex_id(data["capabilityDigest"])
            and data["mode"] in ("declared", "observed")
        )
    if evidence_type == "execution":
        return (
            set(data) == {"execution", "observedEvents", "authorization"}
            and data["execution"] in ("completed", "failed", "unknown")
            and type(data["observedEvents"]) is int
            and data["observedEvents"] >= 0
            and data["authorization"] in ("unknown", "denied")
        )
    return (
        set(data) == {"verification", "audit", "kind"}
        and data["kind"] == "target"
        and data["verification"] in ("passed", "failed", "unknown")
        and data["audit"] in ("verified", "unknown", "failed")
    )


def join(plan, records):
    """One predetermined AC/run/attempt per batch. Never select the latest row."""
    if not isinstance(plan, dict):
        plan = {}
    reasons = set()
    seen = defaultdict(set)
    evidence = {}
    as_of = timestamp(plan.get("asOf"))
    ttl = plan.get("ttlSeconds")
    pins = plan.get("pins")
    target = plan.get("key")
    if (
        plan.get("version") != "v1"
        or not isinstance(target, dict)
        or set(target) != KEYS
        or not all(map(known, target.values()))
    ):
        reasons.add("unknown:plan")
    if not isinstance(pins, dict) or set(pins) != EVIDENCE_TYPES:
        reasons.add("unknown:pins")
        pins = {}
    if not as_of or type(ttl) is not int or ttl < 0:
        reasons.add("unknown:window")
    if not isinstance(records, list):
        records = []
    for row in records:
        evidence_type = row.get("evidenceType") if isinstance(row, dict) else None
        if not isinstance(evidence_type, str) or evidence_type not in EVIDENCE_TYPES:
            reasons.add("unknown:evidenceType")
            continue
        key = row.get("key")
        try:
            seen[evidence_type, canonical(key)].add(canonical(row))
            actual = digest(row)
        except (ValueError, TypeError):
            reasons.add("unknown:encoding")
            continue
        if (
            set(row) != FIELDS
            or row.get("version") != "v1"
            or not known(row.get("procedureRef"))
            or not (
                hex_id(row.get("sourceRevision"), 40)
                or hex_id(row.get("sourceRevision"))
            )
            or not valid_data(evidence_type, row.get("data"))
        ):
            reasons.add("unknown:record")
        if (
            not isinstance(key, dict)
            or set(key) != KEYS
            or not all(map(known, key.values()))
            or not hex_id(key["specDigest"])
            or not (hex_id(key["fullRevision"], 40) or hex_id(key["fullRevision"]))
        ):
            reasons.add("unknown:key")
        elif key != target:
            reasons.add("mismatch:key")
        if not hex_id(row.get("artifactDigest")) or not hex_id(pins.get(evidence_type)):
            reasons.add("unknown:digest")
        elif actual != row["artifactDigest"] or actual != pins[evidence_type]:
            reasons.add("mismatch:digest")
        observed = timestamp(row.get("observedAt"))
        if not observed or (as_of and observed > as_of):
            reasons.add("unknown:time")
        elif (
            as_of
            and type(ttl) is int
            and ttl >= 0
            and (as_of - observed).total_seconds() > ttl
        ):
            reasons.add("stale:expired")
        evidence[evidence_type] = row.get("data")
    if set(evidence) != EVIDENCE_TYPES:
        reasons.add("unknown:missing")
    if any(len(items) > 1 for items in seen.values()):
        reasons.add("conflict:duplicate")

    # Editing a key or timestamp also breaks the pin. Preserve both diagnostics.
    statuses = {r.split(":")[0] for r in reasons}
    status = next(
        (s for s in ("conflict", "unknown", "stale", "mismatch") if s in statuses),
        "matched",
    )
    execution = evidence["execution"] if not reasons else {}
    qa = evidence["verification"] if not reasons else {}
    independent = plan.get("independentQA") is True and qa.get("audit") == "verified"
    eligible = (
        independent
        and execution.get("execution") == "completed"
        and evidence["capability"]["mode"] == "observed"
        and qa["verification"] in ("passed", "failed")
    )
    if not reasons:
        if not independent:
            reasons.add("excluded:independence")
        if execution["execution"] != "completed":
            reasons.add("excluded:execution")
        if evidence["capability"]["mode"] != "observed":
            reasons.add("excluded:declaration")
        if qa["verification"] == "unknown":
            reasons.add("excluded:verification")
    return dict(
        joinStatus=status,
        reasonCodes=sorted(reasons),
        eligible=eligible,
        execution=execution.get("execution", "unknown"),
        observedEvents=execution.get("observedEvents"),
        verification=qa.get("verification", "unknown"),
        independence="verified" if independent else "unknown",
        authorization=execution.get("authorization", "unknown"),
        freshness=(
            "stale" if "stale" in statuses else ("unknown" if statuses else "current")
        ),
    )


def aggregate(batches):
    """Opaque synthetic AC labels only, one batch per planned trial."""
    trials = {}
    target = None
    specs = {}
    for label, plan, rows in batches:
        key = plan["key"]
        if (
            not re.fullmatch(r"AC[0-9]+", label)
            or label != key.get("criterionRef")
            or set(key) != KEYS
            or not all(map(known, key.values()))
        ):
            raise ValueError("invalid planned trial or synthetic label")
        # Anonymous AC counts cannot retain target identity after aggregation.
        current = (key["repoRef"], key["workRef"], key["fullRevision"])
        if target is None:
            target = current
        if current != target:
            raise ValueError("mixed targets in synthetic aggregate")
        if specs.setdefault(label, key["specDigest"]) != key["specDigest"]:
            raise ValueError("conflicting specifications for one criterion")
        frozen, combined = trials.setdefault(canonical(key), (plan, []))
        if canonical(frozen) != canonical(plan) or not isinstance(rows, list):
            raise ValueError("conflicting plans or invalid batch")
        combined.extend(rows)
    counts = defaultdict(Counter)
    for plan, rows in trials.values():
        label = plan["key"]["criterionRef"]
        result = join(plan, rows)
        counts[label].update(
            total=1,
            eligible=int(result["eligible"]),
            missing=int(not result["eligible"]),
            passed=int(result["eligible"] and result["verification"] == "passed"),
        )
    return {
        label: dict(counts[label], constraints=None, cost=None)
        for label in sorted(counts)
    }
