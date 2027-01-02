"""Offline replay of a fixed allocation. Never execute submitted code."""
import json
import re
import sys
from datetime import datetime, timezone

REPO = "more-itertools/more-itertools"
NORMAL = ("bucket", "unique", "chunk", "replace", "range")
EXTRA = ("validator", "key", "zero", "large", "empty")
ALL = NORMAL + EXTRA
START = datetime(2027, 1, 1, tzinfo=timezone.utc)
END = datetime(2027, 2, 1, tzinfo=timezone.utc)
MIN_POSITIVES = 5
MIN_MARGIN = 2


def allocate(number):
    if type(number) is not int or number <= 0:
        raise ValueError("PR number required")
    index = number % 5
    return {"A": (), "B": ("empty", EXTRA[number % 4]),
            "C": (EXTRA[index], EXTRA[(index + 1) % 5]), "D": EXTRA}


def validate(row):
    number = row["number"]
    allocate(number)
    date = datetime.fromisoformat(row["opened"])
    if row["repo"] != REPO or date.tzinfo is None or not START <= date < END:
        raise ValueError("outside cohort")
    if row["base"] == row["head"] or not all(
            re.fullmatch("[0-9a-f]{40}", row[k]) for k in ("base", "head", "patch_id")):
        raise ValueError("invalid refs")
    for side in ("before", "after"):
        data = row[side]
        if not isinstance(data, dict) or set(data) != set(ALL) or any(
                type(v) is not bool for v in data.values()):
            raise ValueError("missing or invalid observation")
    labels = row["truth"]
    if not isinstance(labels, list) or len(set(labels)) != len(labels) or not set(labels) <= set(ALL):
        raise ValueError("invalid independent labels")
    return number


def score(manifest, rows):
    if not isinstance(manifest, list) or not isinstance(rows, list):
        raise ValueError("arrays required")
    if not manifest or len(manifest) != len(set(manifest)):
        raise ValueError("empty or duplicate census")
    for number in manifest:
        allocate(number)
    records = {}
    result = {arm: dict(hits=[], false_prs=[], missing_labels=0, mandatory=0,
                        extra=0, details=[]) for arm in "ABCD"}
    for row in rows:
        number = validate(row)
        if number in records:
            raise ValueError("duplicate PR")
        records[number] = row
    if set(records) != set(manifest):
        raise ValueError("unpaired census")
    units, duplicates = {}, {}
    for number, row in sorted(records.items()):
        first = units.setdefault(row["patch_id"], number)
        if first != number:
            duplicates[number] = first
    positives = []
    for number in units.values():
        row = records[number]
        truth = set(row["truth"])
        if truth & set(EXTRA):
            positives.append(number)
        for arm, extra in allocate(number).items():
            stats = result[arm]
            stats["mandatory"] += 2 * len(NORMAL)
            stats["extra"] += 2 * len(extra)
            changed = {k for k in NORMAL + extra if row["before"][k] != row["after"][k]}
            if truth & changed:
                stats["hits"].append(number)
            if changed - truth:
                stats["false_prs"].append(number)
            stats["missing_labels"] += len(truth - changed)
            stats["details"].append(dict(number=number, hit=sorted(changed & truth),
                                         false=sorted(changed - truth), missed=sorted(truth - changed)))
    b, c = (set(result[a]["hits"]) for a in "BC")
    false_a, false_b = ({(d["number"], k) for d in result[a]["details"] for k in d["false"]}
                        for a in "AB")
    verdict = "inconclusive"
    if len(positives) >= MIN_POSITIVES:
        if len(c) - len(b) >= MIN_MARGIN:
            verdict = "rejected"
        elif len(b) - len(c) >= MIN_MARGIN and false_b <= false_a:
            verdict = "candidate"
    return dict(arms=result, only_B=sorted(b-c), only_C=sorted(c-b),
                negatives=sum(not records[n]["truth"] for n in units.values()),
                positives=sorted(positives), duplicates=duplicates, verdict=verdict)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        ids = json.load(f, object_pairs_hook=unique)
    records = json.load(sys.stdin, object_pairs_hook=unique)
    print(json.dumps(score(ids, records), sort_keys=True))
