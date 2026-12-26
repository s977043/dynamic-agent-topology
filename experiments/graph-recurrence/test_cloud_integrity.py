"""Reject unknown or malformed replay evidence before detection accounting."""
import json
import unittest

import replay as r


class ObservationIntegrity(unittest.TestCase):
    def records(self):
        return json.loads((r.ROOT / "measured.json").read_text())["records"]

    def test_unknown_or_unrecognized_status_not_a_detection(self):
        for status in ("unknown", "bogus", None, True, []):
            with self.subTest(status=status):
                rows = self.records()
                for arm in ("B", "D"):
                    rows["1309pre"]["results"][arm]["validator"] = status
                with self.assertRaises(ValueError):
                    r.score(rows)

    def test_missing_status_in_post(self):
        rows = self.records()
        for arm in ("B", "D"):
            rows["1309post"]["results"][arm]["validator"] = "unknown"
        with self.assertRaises(ValueError):
            r.score(rows)

    def test_invalid_duration(self):
        for duration in (float("nan"), float("inf"), -1, True, "0"):
            with self.subTest(duration=duration):
                rows = self.records()
                rows["1309pre"]["median_us"]["B"] = duration
                with self.assertRaises(ValueError):
                    r.score(rows)
