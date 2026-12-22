"""#436 Synthetic pair accounting. Read only a pinned RR report from stdin."""

import hashlib
import json
import sys
from pathlib import Path

FIXTURE = "fe646784df3288007c63f898145e1247f2e178133bb1f96d6cb70ba8dca3355e"
REPORT = "d1d93bf7b3dba7b7518382e2c7bf9242189a1881a28cb54a44643dc4e8a5abe7"


def measure(rows, oracle):
    groups = ("reference", "shadow")
    seen = set()
    paired = set()
    truth = set()
    hits = {g: set() for g in groups}
    extra = {g: set() for g in groups}
    alarms = dict.fromkeys(groups, 0)
    controls = 0
    for row in rows:
        key = row["id"]
        if key in seen or key not in oracle:
            raise ValueError("duplicate or unknown case")
        seen.add(key)
        if any(row.get(g) is None for g in groups):
            continue
        paired.add(key)
        expected = set(oracle[key])
        controls += int(not expected)
        truth.update(f"{key}:{code}" for code in expected)
        for group in groups:
            values = row[group]
            if not isinstance(values, list) or len(set(values)) != len(values):
                raise ValueError("invalid or duplicate labels")
            actual = set(values)
            alarms[group] += int(not expected and bool(actual))
            hits[group].update(f"{key}:{code}" for code in actual & expected)
            extra[group].update(f"{key}:{code}" for code in actual - expected)
    result = dict(pairs=len(paired), missing=sorted(set(oracle) - paired),
                  added=sorted(hits["shadow"] - hits["reference"]),
                  lost=sorted(hits["reference"] - hits["shadow"]),
                  labels=len(truth), controls=controls)
    for group in groups:
        result[group] = dict(
            matched=len(hits[group]), unexpected=sorted(extra[group]),
            recall=len(hits[group]) / len(truth) if truth else None,
            false_alarm_rate=alarms[group] / controls if controls else None,
        )
    return result


if __name__ == "__main__":
    raw = sys.stdin.buffer.read()
    if hashlib.sha256(raw).hexdigest() != REPORT:
        raise ValueError("expected the frozen synthetic RR report")
    report = json.loads(raw)
    if report["fixture"] != FIXTURE:
        raise ValueError("fixture mismatch")
    oracle = json.loads(Path(__file__).with_name("oracle.json").read_text(encoding="utf-8"))
    print(json.dumps(measure(report["rows"], oracle), indent=2))
