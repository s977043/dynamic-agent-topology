"""Separate scoring and unblinding; outcome labels only, no arm at scoring."""
from collections import Counter
import json
from pathlib import Path
import sys

OUTCOMES = {"hit", "clear", "unknown"}
TRUTHS = {"violation", "normal", "unknown"}


def classify(truth, outcome):
    if truth not in TRUTHS or outcome not in OUTCOMES:
        raise ValueError("invalid label")
    if truth == "unknown":
        return "truth_unknown_" + outcome
    if outcome == "unknown":
        return "missing_" + truth
    return {("violation", "hit"): "TP", ("violation", "clear"): "FN",
            ("normal", "hit"): "FP", ("normal", "clear"): "TN"}[truth, outcome]


def score(blind, oracle):
    if len(blind) != 48 or len(oracle) != 12:
        raise ValueError("invalid denominator")
    ids = {r["id"] for r in blind}
    counts = Counter(r["case"] for r in blind)
    if len(ids) != 48 or set(counts) != set(oracle) or set(counts.values()) != {4}:
        raise ValueError("missing, duplicate, or extra trial")
    return {r["id"]: classify(oracle[r["case"]]["truth"], r["outcome"]) for r in blind}


def aggregate(scored, mapping, blind):
    if set(scored) != set(mapping):
        raise ValueError("mapping mismatch")
    by_id = {r["id"]: r["case"] for r in blind}
    pairs = Counter((by_id[k], v["arm"]) for k, v in mapping.items())
    if len(pairs) != 48 or set(pairs.values()) != {1} or set(a for _, a in pairs) != set("ABCD"):
        raise ValueError("arm allocation mismatch")
    positions = Counter((v["arm"], v["position"]) for v in mapping.values())
    if len(positions) != 16 or set(positions.values()) != {3}:
        raise ValueError("position imbalance")
    return {a: dict(Counter(scored[k] for k,v in mapping.items() if v["arm"] == a)) for a in "ABCD"}


if __name__ == "__main__":
    from run import verify
    verify()
    root = Path(sys.argv[1])
    blind = json.loads((root / "blind.json").read_text())
    oracle = json.loads(Path(__file__).with_name("oracle.json").read_text())
    scored = score(blind, oracle)
    (root / "scores.json").write_text(json.dumps(scored, sort_keys=True, indent=2) + "\n")
    mapping = json.loads((root / "mapping.json").read_text())
    print(json.dumps(aggregate(scored, mapping, blind), indent=2))
