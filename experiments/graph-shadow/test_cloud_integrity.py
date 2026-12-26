"""Regression probes for malformed fixed-experiment observations."""
import unittest
from pathlib import Path

from run import experiment, summarize

RAW = Path(__file__).with_name("rr-synthetic.json").read_bytes()


class ObservationIntegrity(unittest.TestCase):
    def test_common_mandatory_omission(self):
        rows = experiment(RAW)
        for row in rows:
            del row["base"]["implementation"]
        with self.assertRaises(ValueError):
            summarize(rows)

    def test_unplanned_extra_keys(self):
        for arm, extra in (("A", {"actual": "alert"}),
                           ("B", {"invented": "ok"}),
                           ("B", {"revision": "ok"}),
                           ("D", {})):
            with self.subTest(arm=arm, extra=extra):
                rows = experiment(RAW)
                next(r for r in rows if r["arm"] == arm)["extra"] = extra
                with self.assertRaises(ValueError):
                    summarize(rows)

    def test_invalid_status(self):
        for section, field in (("base", "implementation"), ("extra", "actual")):
            for status in ("error", None, True, [], "unknown"):
                with self.subTest(section=section, status=status):
                    rows = experiment(RAW)
                    for row in rows:
                        if row["variant"] == "clean" and field in row[section]:
                            row[section][field] = status
                    with self.assertRaises(ValueError):
                        summarize(rows)

    def test_route_swap(self):
        rows = experiment(RAW)
        for row in rows:
            if row["task"] == "U1":
                row["source"], row["reason"] = "03", "expectation"
        with self.assertRaises(ValueError):
            summarize(rows)

    def test_primary_alert_cannot_detect_replay_revision(self):
        rows = experiment(RAW)
        for row in rows:
            if row["variant"] == "revision":
                row["base"]["revision"] = "alert"
                if "revision" in row["extra"]:
                    row["extra"]["revision"] = "ok"
        counts = summarize(rows)
        self.assertEqual([counts[a]["hits"] for a in "ABCD"], [6, 14, 14, 24])
        self.assertEqual([counts[a]["labels"] for a in "ABCD"], [6, 14, 14, 30])


    def test_planned_gap_must_remain_unknown(self):
        rows = experiment(RAW)
        for row in rows:
            if row["variant"] == "gap":
                row["extra"] = dict.fromkeys(row["extra"], "ok")
        with self.assertRaises(ValueError):
            summarize(rows)

    def test_fixed_report_shared_check_drift(self):
        from run import fixed_report

        rows = experiment(RAW)
        next(r for r in rows if (r["task"], r["variant"], r["arm"]) ==
             ("U1", "actual", "B"))["extra"]["actual"] = "ok"
        with self.assertRaisesRegex(ValueError, "probe drift"):
            fixed_report(rows)
