import json
import unittest

import replay as r


def read(name):
    return json.loads((r.ROOT / name).read_text())


class Historical(unittest.TestCase):
    def setUp(self):
        self.rows = read("measured.json")["records"]

    def test_dates(self):
        timeline = read("timeline.json")
        early = {t["pr"] for t in timeline if t["merged"] < r.CUTOFF}
        self.assertEqual(early, {1153, 1270, 1279})
        self.assertEqual({str(t["pr"]) for t in timeline if t["opened"] >= r.CUTOFF},
                         set(r.TARGET))
        self.assertEqual(r.allocation(timeline[:3]), r.ARMS)
        timeline[-1]["opened"] = "2026-09-15T00:00:00Z"
        with self.assertRaises(ValueError):
            r.allocation(timeline)

    def test_coverage(self):
        self.assertEqual(set(read("pins.json")), set(self.rows))
        totals = r.score(self.rows)
        self.assertEqual(totals, read("measured.json")["summary"])
        self.assertEqual(totals["A"]["tested"], [])
        self.assertEqual(totals["B"]["hits"], ["1309", "1311"])
        self.assertEqual(totals["C"]["hits"], ["1342", "1338"])
        self.assertEqual(set(totals["D"]["hits"]), set(r.TARGET))
        self.assertEqual([c["extra"] for c in totals.values()], [0, 20, 20, 50])
        for c in totals.values():
            self.assertEqual(c["mandatory"], 50)
            self.assertFalse(c["residual"])

    def test_missing(self):
        self.rows.pop("1309post")
        with self.assertRaises(ValueError):
            r.score(self.rows)

    def test_other_change(self):
        for arm in ("C", "D"):
            self.rows["1309post"]["results"][arm]["empty"] = "ok"
        with self.assertRaisesRegex(ValueError, "unrelated"):
            r.score(self.rows)

    def test_mandatory(self):
        self.rows["1342pre"]["results"]["C"]["chunk"] = "mismatch"
        with self.assertRaisesRegex(ValueError, "mandatory"):
            r.score(self.rows)

    def test_pin(self):
        with self.assertRaises(ValueError):
            r.worker(r.ROOT, {})
