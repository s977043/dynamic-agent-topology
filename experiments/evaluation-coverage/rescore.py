"""Compare Graph Shadow observations produced from one fixed input."""

import argparse
import json
from pathlib import Path


def index(report):
    rows = {}
    for row in report["rows"]:
        key = (row["task"], row["variant"], row["arm"])
        if key in rows:
            raise ValueError(f"duplicate observation {key}")
        checks = {(plane, name): status for plane in ("base", "extra")
                  for name, status in row[plane].items()}
        if not checks or any(status not in ("ok", "alert", "unknown") for status in checks.values()):
            raise ValueError(f"invalid checks for {key}")
        rows[key] = checks
    return rows


def compare(before, after):
    left, right = index(before), index(after)
    result = {name: [] for name in ("added", "lost", "reasonChanged", "missing")}
    for key in sorted(left.keys() | right.keys()):
        a, b = left.get(key, {}), right.get(key, {})
        changes = {"task": key[0], "variant": key[1], "arm": key[2]}
        gaps = sorted(check for check in a.keys() | b.keys()
                      if a.get(check) in (None, "unknown") or b.get(check) in (None, "unknown"))
        if gaps:
            result["missing"].append({**changes, "checks": [
                {"plane": plane, "name": name, "before": a.get((plane, name)),
                 "after": b.get((plane, name))} for plane, name in gaps
            ]})
            continue
        old = sorted(check for check, status in a.items() if status == "alert")
        new = sorted(check for check, status in b.items() if status == "alert")
        if old != new:
            field = "reasonChanged" if old and new else "added" if new else "lost"
            result[field].append({**changes, "before": old, "after": new})
    return {"beforeRows": len(left), "afterRows": len(right), **result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(json.loads(args.before.read_text(encoding="utf-8")),
                                 json.loads(args.after.read_text(encoding="utf-8"))), indent=2))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.error(str(exc))
