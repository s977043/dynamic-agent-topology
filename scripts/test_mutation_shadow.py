"""#407. Offline synthetic paired checks. No RunEvaluation or model execution."""
import hashlib
import json
import sys
import unittest
from collections import Counter
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# Separate from observations. This is a replay of one fixed, focused pilot.
COMMON = dict(version=1, source="f6fa421f514fa90106799843ba3ad1f3abe6e493", repeat=1, attempt=1,
              table="57c44e8ed185f4fd1b48147830ef0994aa1eb563f48a369a591c57cb1bc0e438",
              budget="factor3-min60")
TESTS = {"A": "107ded41247168f81815f94454da97ea37dec7b42d390a9c0085ca767a6f3e23",
         "B": "159120498daf14c0e1e87b5cced9be34949f2897fa2b342ba5108ac94a150f88"}
PILOT = {
    "M9": ("decision", "1d3a9651bf1ef974602df442554992a824c1289f66d86b4e2ee8c5f73ba5649c"),
    "W1": ("observation", "755fce0185901c162b5c72a43f8b3d21909b722fa1964120a6f42bb416ad7c8e"),
}
# Both pilot cases are critical: confirmed failure and revision integrity.
CRITICAL = frozenset({"M9", "W1"})
OUTCOMES = {(True, True): "both", (False, True): "gain",
            (True, False): "loss", (False, False): "miss"}


def classify(a, b, equivalences):
    if a["run"] == b["run"] or a["evidence"] == b["evidence"]:
        return "hold", "reused"
    if a["environment"] != b["environment"]:
        return "hold", "environment"
    states = []
    for record in (a, b):
        raw = record["raw"]
        if raw == "killed" and record["expectedFailure"] is True and record.get("confirmed") is True:
            states.append(True)
        elif raw == "survived-non-equivalent" and record["expectedFailure"] is False:
            states.append(False)
        elif raw == "equivalent" and record["id"] in equivalences and record.get("proof") == equivalences[record["id"]]:
            states.append(None)
        else:
            return "hold", raw if raw in {
                "TIMEOUT", "OOM", "ERROR", "INVALID", "killed-unconfirmed", "tautology",
                "survived-unclassified", "survived-equivalent-on-witness", "build-failed"
            } else "unconfirmed"
    if states == [None, None]:
        return "excluded", "equivalent"
    return (OUTCOMES[tuple(states)], None) if None not in states else ("hold", "conflict")


def compare(rows, plan=PILOT, equivalences=None, critical=CRITICAL):
    equivalences = equivalences or {}
    slots = {}
    failures = {}
    for row in rows:
        key, group = row.get("id"), row.get("group")
        if key not in plan or group not in TESTS:
            raise ValueError("unplanned observation")
        slot = key, group
        if slot in slots and digest(slots[slot]) != digest(row):
            failures[key] = "conflict"
        slots[slot] = row
    # One report per group. Never splice observations from different runs.
    for group in TESTS:
        members = [r for (key, g), r in slots.items() if g == group and key not in failures]
        if len({digest([r.get("run"), r.get("evidence"), r.get("environment")])
                for r in members}) > 1:
            for r in members:
                failures[r["id"]] = "identity"
    raw_states = {}
    results = {}
    reasons = {}
    timings = {}
    for key, (role, spec) in plan.items():
        pair = [slots.get((key, group)) for group in TESTS]
        problem = failures.get(key)
        raw_states[key] = [r.get("raw") if r else None for r in pair] if not problem else [None, None]
        for group, row in zip(TESTS, pair):
            if row is None:
                problem = "missing"
                break
            fixed = dict(COMMON, tests=TESTS[group], role=role, spec=spec)
            if any(digest(row.get(k)) != digest(v) for k, v in fixed.items()):
                problem = "mismatch"
            if row.get("baseline") is not True:
                problem = "baseline"
            for field, size in (("run", 40), ("environment", 64), ("evidence", 64)):
                value = row.get(field)
                if not isinstance(value, str) or len(value) != size or set(value) - set("0123456789abcdef"):
                    problem = "identity"
            if not {"raw", "expectedFailure"} <= row.keys():
                problem = "missing"
        problem = failures.get(key, problem)
        outcome, reason = ("hold", problem) if problem else classify(*pair, equivalences)
        results[key] = outcome
        if reason:
            reasons[key] = reason
        timings[key] = [r.get("ms") if r else None for r in pair] if not problem else [None, None]
    counts = Counter(results.values())
    return dict(version=1, planned=len(plan), counts=dict(counts), results=results, reasons=reasons,
                criticalLoss=sorted(k for k, v in results.items() if v == "loss" and k in critical),
                manifest=digest([COMMON, TESTS, plan, sorted(critical), equivalences]),
                raw=raw_states, ms=timings, cost=None)


def sample(key, group, raw):
    role, spec = PILOT.get(key, ("decision", digest(key)))
    return dict(COMMON, id=key, group=group, role=role, spec=spec, tests=TESTS[group],
                baseline=True, raw=raw, confirmed=raw == "killed", expectedFailure=raw == "killed",
                environment=digest("fixture"), run=digest([group, "run"])[:40],
                evidence=digest([group, "evidence"]), ms=1)


class Shadow(unittest.TestCase):
    def test_seven(self):
        hit, miss = "killed", "survived-non-equivalent"
        pairs = [(hit, hit), (miss, hit), (hit, miss), (miss, miss),
                 ("equivalent", "equivalent"), (hit, "TIMEOUT"), (hit, None)]
        plan = {str(i): ("decision", digest(str(i))) for i in range(7)}
        rows = [sample(str(i), group, raw) for i, pair in enumerate(pairs)
                for group, raw in zip(TESTS, pair) if raw]
        for row in rows:
            if row["raw"] == "equivalent":
                row["proof"] = digest(["equivalent", row["id"]])
        proofs = {"4": digest(["equivalent", "4"])}
        report = compare(rows, plan, proofs, {"2"})
        self.assertEqual(report["counts"], dict(both=1, gain=1, loss=1, miss=1, excluded=1, hold=2))
        self.assertEqual(report["criticalLoss"], ["2"])
        self.assertEqual(report["reasons"], {"4": "equivalent", "5": "TIMEOUT", "6": "missing"})
        self.assertEqual(report, compare(rows[::-1] + rows, plan, proofs, {"2"}))

    def test_invalid(self):
        a, b = [sample("M9", group, "killed") for group in TESTS]
        for change in [dict(confirmed=False), dict(version=2), dict(source="0"*40), dict(baseline=False),
                       dict(expectedFailure=False), dict(attempt=2), dict(raw="OOM"),
                       dict(raw="survived-equivalent-on-witness"), dict(raw="tautology"),
                       dict(run=a["run"]), dict(evidence=a["evidence"])]:
            with self.subTest(change=change):
                self.assertEqual(compare([a, b | change])["results"]["M9"], "hold")
        self.assertEqual(compare([a, b, b | dict(ms=2)])["reasons"]["M9"], "conflict")
        mixed = [a, b, a | dict(version=2)]
        self.assertEqual(compare(mixed), compare(mixed[::-1]))
        w = [sample("W1", group, "killed") for group in TESTS]
        w[1]["run"] = "0" * 40
        self.assertEqual(compare([a, b, *w])["counts"], {"hold": 2})
        with self.assertRaises(ValueError):
            compare([a | dict(id="unknown")])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--replay"]:
        print(json.dumps(compare(json.loads(Path(sys.argv[2]).read_text())), sort_keys=True))
    else:
        unittest.main()
