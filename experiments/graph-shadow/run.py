"""Fixed public examples, mutations and paired accounting."""
import json
import statistics
import sys
import textwrap
import urllib.parse
from datetime import datetime, timezone
from decimal import Decimal, ROUND_DOWN
from pathlib import Path, PurePosixPath

from shadow import additional, mandatory, sources


def tasks():
    return [
        (4.0, statistics.median([1, 3, 5, 7])),
        ("Hello [...]", textwrap.shorten("Hello  world!", width=11)),
        ("%2FEl+Ni%C3%B1o%2F", urllib.parse.quote_plus("/El Niño/")),
        ("2019-05-18T15:17:00+00:00",
         datetime(2019, 5, 18, 15, 17, tzinfo=timezone.utc).isoformat()),
        ("library.tar", PurePosixPath("my/library.tar.gz").stem),
        ("7.32", str(Decimal("7.325").quantize(Decimal(".01"), rounding=ROUND_DOWN))),
    ]


def variants(spec, actual):
    clean = dict(actual=actual, expected=spec, revision="v1")
    wrong = actual + 1 if isinstance(actual, float) else actual + "!"
    yield "clean", clean, clean
    yield "primary", dict(clean, actual=wrong), clean
    yield "actual", clean, dict(clean, actual=wrong)
    yield "expected", clean, dict(clean, expected=wrong)
    yield "revision", clean, dict(clean, revision="v0")
    yield "gap", clean, {}
    yield "both", clean, dict(clean, actual=wrong, expected=wrong)


# Primary and replay evidence can have the same field name but different causes.
TRUTH = {"clean": set(), "gap": set(), "primary": {("base", "implementation")},
         "actual": {("extra", "actual")}, "expected": {("extra", "expected")},
         "revision": {("extra", "revision")},
         "both": {("extra", "actual"), ("extra", "expected")}}
BASE_FIELDS = {"execution", "implementation", "expectation", "revision"}
STATUS = ("ok", "alert", "unknown")


def validate_checks(checks, expected, allow_unknown):
    if not isinstance(checks, dict) or set(checks) != expected:
        raise ValueError("unplanned or missing check")
    if any(type(value) is not str or value not in STATUS
           for value in checks.values()):
        raise ValueError("invalid observation status")
    if not allow_unknown and "unknown" in checks.values():
        raise ValueError("incomplete observation outside planned gap")


def experiment(raw):
    routes = sources(raw)
    rows = []
    for i, (spec, actual) in enumerate(tasks()):
        source = ("02", "03", "06")[i % 3]
        reason = routes[source]
        for name, primary, replay in variants(spec, actual):
            for arm in "ABCD":
                base = mandatory(spec, primary)
                extra = additional(arm, reason, spec, replay)
                rows.append(dict(task=f"U{i+1}", variant=name, arm=arm, source=source,
                                 reason=reason, base=base, extra=extra))
    return rows


def summarize(rows):
    groups = {}
    for row in rows:
        key = row["task"], row["variant"], row["arm"]
        if key in groups:
            raise ValueError("duplicate")
        groups[key] = row
    if set(groups) != {(f"U{i}", v, a) for i in range(1, 7) for v in TRUTH for a in "ABCD"}:
        raise ValueError("incomplete pairing")
    routes = sources(Path(__file__).with_name("rr-synthetic.json").read_bytes())
    counts = {}
    for (task, variant, arm), row in groups.items():
        source = ("02", "03", "06")[(int(task[1:]) - 1) % 3]
        reason = routes[source]
        if row.get("source") != source or row.get("reason") != reason:
            raise ValueError("unplanned source or reason")
        validate_checks(row["base"], BASE_FIELDS, False)
        validate_checks(row["extra"], set(additional(arm, reason, None, {})),
                        variant == "gap")
        if variant == "gap" and any(value != "unknown" for value in row["extra"].values()):
            raise ValueError("planned gap is not unknown")
        if row["base"] != groups[task, variant, "A"]["base"]:
            raise ValueError("mandatory drift")
        checks = [((stage, key), value) for stage in ("base", "extra")
                  for key, value in row[stage].items()]
        alerts = {key for key, value in checks if value == "alert"}
        truth = TRUTH[variant]
        c = counts.setdefault(arm, dict(hits=0, labels=0, false_cases=0, gaps=0,
                                        mandatory=0, extra=0, false_extra=0))
        c["hits"] += int(bool(alerts & truth))
        c["labels"] += len(alerts & truth)
        c["false_cases"] += int(not truth and bool(alerts))
        c["false_extra"] += sum(v == "alert" and ("extra", k) not in truth
                                for k, v in row["extra"].items())
        c["gaps"] += int(variant == "gap" and any(v == "unknown" for _, v in checks))
        c["mandatory"] += len(row["base"])
        c["extra"] += len(row["extra"])
    return counts


def fixed_report(observations):
    """Enforce shared deterministic checks at the fixed experiment's report boundary.

    summarize() also supports hypothetical per-arm alerts in unit tests; those
    are not valid observations of this deterministic replay.
    """
    summary = summarize(observations)
    index = {(r["task"], r["variant"], r["arm"]): r for r in observations}
    for row in observations:
        if row["arm"] in ("B", "C"):
            reference = index[row["task"], row["variant"], "D"]["extra"]
            if any(reference[key] != status for key, status in row["extra"].items()):
                raise ValueError("probe drift")
    return dict(summary=summary, rows=observations)


if __name__ == "__main__":
    observations = experiment(sys.stdin.buffer.read())
    print(json.dumps(fixed_report(observations), sort_keys=True))
