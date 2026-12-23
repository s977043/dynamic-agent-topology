"""Independent public replay oracle. Run from this directory with unittest."""
import hashlib
import unittest
from pathlib import Path

import run
import shadow


RAW = Path(__file__).with_name("rr-synthetic.json").read_bytes()
PUBLIC = (4.0, "Hello [...]", "%2FEl+Ni%C3%B1o%2F",
          "2019-05-18T15:17:00+00:00", "library.tar", "7.32")
# Source, reason, B target, C target, assigned tasks
ROUTES = (
    ("02", "implementation", "actual", "expected", ("U1", "U4")),
    ("03", "expectation", "expected", "revision", ("U2", "U5")),
    ("06", "expired", "revision", "actual", ("U3", "U6")),
)
# Status for replay actual, expected, revision in that order.
PATTERNS = {
    "clean": "ooo", "primary": "ooo", "actual": "aoo", "expected": "oao",
    "revision": "ooa", "gap": "uuu", "both": "aao",
}
STATUS = {"o": "ok", "a": "alert", "u": "unknown"}
FIELDS = ("actual", "expected", "revision")


class IndependentReplay(unittest.TestCase):
    def test_fixed_input_only(self):
        self.assertEqual(hashlib.sha256(RAW).hexdigest(),
                         "4c01a0c8e966b6965dece32b41c42304e60e7fff7d2ff686cb761424659bdc6a")
        self.assertEqual(shadow.sources(RAW), {s: r for s, r, *_ in ROUTES})
        for raw in (RAW + b" ", b"[]", b""):
            with self.assertRaises(ValueError):
                run.experiment(raw)

    def test_examples_and_mutations(self):
        self.assertEqual(run.tasks(), [(v, v) for v in PUBLIC])
        for spec, observed in run.tasks():
            self.assertIs(type(observed), type(spec))
            clean = dict(actual=spec, expected=spec, revision="v1")
            cases = list(run.variants(spec, observed))
            self.assertCountEqual([name for name, *_ in cases], PATTERNS.keys())
            for name, primary, replay in cases:
                with self.subTest(spec=spec, variant=name):
                    self.assertEqual(primary.keys(), clean.keys())
                    self.assertEqual({k for k in clean if primary[k] != clean[k]},
                                     {"actual"} if name == "primary" else set())
                    if name == "gap":
                        self.assertEqual(replay, {})
                        continue
                    self.assertEqual(replay.keys(), clean.keys())
                    self.assertNotIn(None, replay.values())
                    self.assertEqual("".join("o" if replay[k] == clean[k] else "a"
                                             for k in FIELDS), PATTERNS[name])
                    if name == "both":
                        self.assertEqual(replay["actual"], replay["expected"])

    def test_all_observations(self):
        rows = run.experiment(RAW)
        self.assertEqual(len(rows), 168)
        indexed = {(r["task"], r["variant"], r["arm"]): r for r in rows}
        for source, reason, b, c, tasks in ROUTES:
            targets = {"A": (), "B": (b,), "C": (c,), "D": FIELDS}
            for name, pattern in PATTERNS.items():
                state = "alert" if name == "primary" else "ok"
                base = dict(execution=state, implementation=state,
                            expectation="ok", revision="ok")
                replay = dict(zip(FIELDS, map(STATUS.get, pattern), strict=True))
                for task in tasks:
                    for arm, fields in targets.items():
                        with self.subTest(task=task, variant=name, arm=arm):
                            self.assertEqual(indexed[task, name, arm], dict(
                                task=task, variant=name, arm=arm, source=source,
                                reason=reason, base=base, extra={k: replay[k] for k in fields}))
        self.assertEqual(rows, run.experiment(RAW))

    def test_counts_and_tie(self):
        # B and C each catch six primary, six single and four double faults.
        expected = {}
        for arm, hits, labels, gaps, extra in (
            ("A", 6, 6, 0, 0), ("B", 16, 16, 6, 42),
            ("C", 16, 16, 6, 42), ("D", 30, 36, 6, 126),
        ):
            expected[arm] = dict(hits=hits, labels=labels, gaps=gaps, extra=extra,
                                 mandatory=168, false_cases=0, false_extra=0)
        self.assertEqual(run.summarize(reversed(run.experiment(RAW))), expected)

    def test_separate_revision_checks_and_false_extra(self):
        rows = run.experiment(RAW)
        for row in rows:
            if row["task"] == "U3" and row["variant"] == "clean":
                row["base"]["revision"] = "alert"
            if (row["task"], row["variant"], row["arm"]) == ("U3", "actual", "B"):
                row["extra"]["revision"] = "alert"
        counts = run.summarize(rows)
        for arm in "ABCD":
            self.assertEqual(counts[arm]["false_cases"], 1)
            self.assertEqual(counts[arm]["false_extra"], int(arm == "B"))
        self.assertEqual(counts["B"]["hits"], 16)

    def test_invalid_pairing(self):
        rows = run.experiment(RAW)
        for invalid in (rows[:-1], rows + rows[:1]):
            with self.assertRaises(ValueError):
                run.summarize(invalid)
        next(r for r in rows if r["arm"] == "B")["base"]["execution"] = "unknown"
        with self.assertRaises(ValueError):
            run.summarize(rows)

    def test_missing_type_and_invalid_arm(self):
        self.assertEqual(shadow.mandatory(1, {}),
                         dict.fromkeys(("execution", "implementation", "expectation",
                                        "revision"), "unknown"))
        self.assertEqual(shadow.additional("D", "expired", 1,
                                           {"actual": True, "expected": 1.0}),
                         dict(actual="alert", expected="alert", revision="unknown"))
        with self.assertRaises(ValueError):
            shadow.additional("X", "expired", 1, {})


if __name__ == "__main__":
    unittest.main()
