"""Fixed public examples, mutations and paired accounting."""
import json
import statistics
import sys
import textwrap
import urllib.parse
from datetime import datetime, timezone
from decimal import Decimal, ROUND_DOWN
from pathlib import PurePosixPath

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


TRUTH = {"clean": set(), "gap": set(), "primary": {"implementation"},
         "actual": {"actual"}, "expected": {"expected"}, "revision": {"revision"},
         "both": {"actual", "expected"}}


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
    counts = {}
    for (task, variant, arm), row in groups.items():
        if row["base"] != groups[task, variant, "A"]["base"]:
            raise ValueError("mandatory drift")
        checks = [*row["base"].items(), *row["extra"].items()]
        alerts = {k for k, value in checks if value == "alert"}
        truth = TRUTH[variant]
        c = counts.setdefault(arm, dict(hits=0, labels=0, false_cases=0, gaps=0,
                                        mandatory=0, extra=0, false_extra=0))
        c["hits"] += int(bool(alerts & truth))
        c["labels"] += len(alerts & truth)
        c["false_cases"] += int(not truth and bool(alerts))
        c["false_extra"] += sum(v == "alert" and k not in truth
                                for k, v in row["extra"].items())
        c["gaps"] += int(variant == "gap" and any(v == "unknown" for _, v in checks))
        c["mandatory"] += len(row["base"])
        c["extra"] += len(row["extra"])
    return counts


if __name__ == "__main__":
    observations = experiment(sys.stdin.buffer.read())
    print(json.dumps(dict(summary=summarize(observations), rows=observations), sort_keys=True))
