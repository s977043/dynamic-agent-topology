"""Read-only summaries of scored DAT pairs; never infer truth from a delta."""
import json
import sys


def _ids(values):
    if not isinstance(values, (set, frozenset)) or any(
        not isinstance(v, str) or not v.strip() for v in values
    ):
        raise ValueError("expected an explicit set of oracle IDs")
    return values


def review_misses(oracle, critical, before, after):
    """Use independently matched, aligned ID sets. None means an incomplete arm."""
    if not _ids(critical) <= _ids(oracle):
        raise ValueError("unknown critical ID")
    for arm in (before, after):
        if arm is not None and not _ids(arm) <= oracle:
            raise ValueError("unknown match")
    if before is None or after is None:
        return {"status": "INCONCLUSIVE"}
    shared = oracle - (before | after)
    return {
        "status": "COMPLETE",
        "shared": sorted(shared),
        "sharedCritical": sorted(shared & critical),
        "lostCritical": sorted((before - after) & critical),
        "sharedRate": len(shared) / len(oracle) if oracle else None,
    }


def summarize(report):
    """Partition compare_paired_blocks output; preserve unavailable denominators."""
    labels = {(1, 1): "both_correct", (1, 0): "regressed",
              (0, 1): "improved", (0, 0): "both_wrong"}
    cells = dict.fromkeys(labels.values(), 0)
    seen, runs = set(), set()
    for group in ("paired", "invalid", "excluded"):
        rows = report[group + "Blocks"]
        count = report[group + "BlockCount"]
        if not isinstance(rows, list) or type(count) is not int or count != len(rows):
            raise ValueError("inconsistent block count")
        for row in rows:
            key = row["scenario"], row["blockId"]
            if not all(isinstance(k, str) and k.strip() for k in key) or key in seen:
                raise ValueError("invalid block identity")
            seen.add(key)
            ids = row["runIds"]
            if not isinstance(ids, list) or not all(isinstance(i, str) and i.strip() for i in ids):
                raise ValueError("invalid run identity")
            if runs.intersection(ids):
                raise ValueError("run reused across blocks")
            runs.update(ids)
            if group != "paired":
                continue
            if len(ids) < 2 or len(ids) != len(set(ids)):
                raise ValueError("missing or duplicated run")
            a, b, delta = (row[name]["taskSuccess"] for name in ("baseline", "candidate", "delta"))
            if (any(type(v) is not int for v in (a, b, delta))
                    or (a, b) not in labels or delta != b - a):
                raise ValueError("invalid taskSuccess or delta")
            cells[labels[a, b]] += 1
    n = sum(cells.values())
    return {"cells": cells, "scored": n, "reported": len(seen),
            "invalid": report["invalidBlocks"], "excluded": report["excludedBlocks"],
            "bothWrongRate": cells["both_wrong"] / n if n else None}


if __name__ == "__main__":
    try:
        print(json.dumps(summarize(json.load(sys.stdin)), sort_keys=True))
    except (KeyError, TypeError, ValueError) as error:
        sys.exit(f"invalid paired comparison: {error}")
