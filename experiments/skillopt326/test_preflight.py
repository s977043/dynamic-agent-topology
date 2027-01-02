import unittest
from preflight import fixture, gaps, validator


class TestDryRun(unittest.TestCase):
    def test_mock(self):
        for arm in "ABCD":
            row = fixture(arm)
            validator.validate(row)
            self.assertIn("execution", gaps(row))

    def test_absent(self):
        for field in ("model", "wallClockMs", "artifacts"):
            row = fixture("A")
            del row[field]
            self.assertEqual(gaps(row), ["schema"])

    def test_reversed(self):
        row = fixture("A")
        row.update(startedAt="2026-01-01T00:00:02Z", endedAt="2026-01-01T00:00:00Z")
        self.assertIn("timeOrder", gaps(row))

    def test_unknown_amount(self):
        row = fixture("A")
        del row["usage"]
        self.assertIn("tokens", gaps(row))


    def test_placeholders_and_lowercase_zone(self):
        row = fixture("A")
        row.update(startedAt="2026-01-01T00:00:00z", endedAt="2026-01-01T00:00:01z",
                   wallClockMs=1000, runtime=[dict(role="worker",name="unknown",version="unknown")],
                   model=[dict(role="worker",id="test",effort="unknown")],
                   artifacts=[dict(ref="unknown",state="open")])
        for field in ("runtimeVersion", "modelDetail", "outputRef"):
            self.assertIn(field, gaps(row))
