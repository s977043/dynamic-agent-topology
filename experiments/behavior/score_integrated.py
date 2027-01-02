"""Score the fixed shadow replay, keeping detection and diagnosis separate."""

import hashlib
import json
import sys
from pathlib import Path

from compare import measure


def score(report, oracle):
    historical = report["historical"]
    if historical["verified"] is not False or historical["status"] != "NOT_RUN":
        raise ValueError("unexpected historical verification")
    rows = report["rows"]
    labels = measure(rows, oracle)
    if labels["missing"]:
        raise ValueError("incomplete comparison")
    signals = {"current": [], "integrated": []}
    for row in rows:
        qa = row["current"]
        if qa["verified"] is not False or qa["status"] not in {"PASS", "FAIL", "NOT_RUN"}:
            raise ValueError("unexpected QA result")
        detected = qa["status"] != "PASS" or bool(row["reference"])
        if detected:
            signals["current"].append(row["id"])
        if detected or row["shadow"]:
            signals["integrated"].append(row["id"])
    positives = {key for key, values in oracle.items() if values}
    return {"diagnosis": labels, "positive_cases": len(positives), "signals": {
        group: {"hits": sorted(set(ids) & positives),
                "false_alarms": sorted(set(ids) - positives),
                "missed": sorted(positives - set(ids))}
        for group, ids in signals.items()}}


if __name__ == "__main__":
    raw = sys.stdin.buffer.read()
    oracle = Path(__file__).with_name("oracle-v2.json").read_bytes()
    if hashlib.sha256(oracle).hexdigest() != "56983d506ebcc46a73ced144ca0db6eab3decbf68834ab9ed745846fcd6ca784":
        raise ValueError("oracle drift")
    if hashlib.sha256(raw).hexdigest() != "8d757f7c321ae7917db95ce86d6deb4ac7475b1a5d659457bd1ecc6a58afe49a":
        raise ValueError("report drift")
    print(json.dumps(score(json.loads(raw), json.loads(oracle)), indent=2))
