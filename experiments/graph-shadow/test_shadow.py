from copy import deepcopy
from pathlib import Path
import unittest

from run import experiment, summarize
from shadow import additional, mandatory, sources

RAW = Path(__file__).with_name("rr-synthetic.json").read_bytes()


class Regression(unittest.TestCase):
    def test_pin_and_one_hop(self):
        for bad in (RAW + b" ", b"", str(experiment(RAW)).encode(), b'{"approval":true}'):
            with self.assertRaises(ValueError):
                sources(bad)
        self.assertEqual(experiment(RAW), experiment(RAW))

    def test_missing_duplicate_and_drift(self):
        rows = experiment(RAW)
        changed = deepcopy(rows)
        changed[1]["base"]["revision"] = "alert"
        for bad in (rows[:-1], rows + rows[:1], changed):
            with self.assertRaises(ValueError):
                summarize(bad)

    def test_primary_revision_cannot_be_masked(self):
        rows = experiment(RAW)
        for row in rows:
            if row["task"] == "U3" and row["variant"] == "clean":
                row["base"]["revision"] = "alert"
        self.assertEqual([c["false_cases"] for c in summarize(rows).values()], [1]*4)

    def test_prior_miss_and_state(self):
        record = dict(actual=3, expected=3, revision="v0", approval=False, verdict="hold")
        before = record.copy()
        for arm in "ABCD":
            self.assertEqual(mandatory(3, record)["revision"], "alert")
            additional(arm, "implementation", 3, record)
            self.assertEqual(record, before)

    def test_no_guess(self):
        self.assertEqual(set(mandatory(3, {}).values()), {"unknown"})
        self.assertEqual(mandatory(1, {"actual": True})["implementation"], "alert")
        with self.assertRaises(ValueError):
            additional("B", "unknown", 3, {})
        with self.assertRaises(ValueError):
            additional("E", "expired", 3, {})

    def test_false_extra_with_real_fault(self):
        rows = experiment(RAW)
        for row in rows:
            if (row["task"], row["variant"], row["arm"]) == ("U1", "primary", "B"):
                row["extra"]["actual"] = "alert"
        self.assertEqual(summarize(rows)["B"]["false_extra"], 1)
