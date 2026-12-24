"""Synthetic replay only; no real client, policy or evaluation data."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

from evidence_join import aggregate, digest, join

BASE = json.loads(
    (
        Path(__file__).resolve().parents[1] / "fixtures/evidence-join/synthetic.json"
    ).read_text(encoding="utf-8")
)


def pin(plan, row):
    # New independent synthetic scenario, never used to repair a received record.
    plan["pins"][row["evidenceType"]] = row["artifactDigest"] = digest(row)


def trial(ac="AC1", run="run1"):
    plan, rows = deepcopy((BASE["plan"], BASE["records"]))
    if (ac, run) != ("AC1", "run1"):
        plan["key"].update(criterionRef=ac, runRef=run)
        for row in rows:
            row["key"] = plan["key"].copy()
            pin(plan, row)
    return plan, rows


class Replay(unittest.TestCase):
    def test_distinct_targets_cannot_share_an_aggregate(self):
        original = ("AC1", *trial())
        for field, value in (
            ("repoRef", "synthetic/other"),
            ("workRef", "W2"),
            ("fullRevision", "b" * 40),
            ("specDigest", "c" * 64),
        ):
            plan, rows = trial()
            plan["key"][field] = value
            for row in rows:
                row["key"] = plan["key"].copy()
                pin(plan, row)
            self.assertTrue(join(plan, rows)["eligible"])
            batches = [original, ("AC1", plan, rows)]
            for ordered in (batches, batches[::-1]):
                with self.subTest(field=field), self.assertRaises(ValueError):
                    aggregate(ordered)

    def test_distinct_criteria_can_have_distinct_specs(self):
        plan, rows = trial("AC2")
        plan["key"]["specDigest"] = "d" * 64
        for row in rows:
            row["key"] = plan["key"].copy()
            pin(plan, row)
        counts = aggregate([("AC1", *trial()), ("AC2", plan, rows)])
        self.assertEqual(
            {ac: row["passed"] for ac, row in counts.items()}, {"AC1": 1, "AC2": 1}
        )

    def check(self, plan, rows, status, eligible=False):
        result = join(plan, rows)
        self.assertEqual(result, join(plan, rows[::-1]))
        self.assertEqual(result["joinStatus"], status)
        self.assertIs(result["eligible"], eligible)
        self.assertIn(result["authorization"], ("unknown", "denied"))
        if status != "matched":
            self.assertEqual(result["verification"], "unknown")
        return result

    def test_axes(self):
        plan, rows = trial()
        actual = self.check(plan, rows, "matched", True)
        self.assertEqual(
            (actual["verification"], actual["authorization"]), ("passed", "unknown")
        )
        rows[2]["data"]["authorization"] = "denied"
        rows[3]["data"]["verification"] = "unknown"
        for row in rows[2:]:
            pin(plan, row)
        actual = self.check(plan, rows, "matched")
        self.assertEqual(
            (actual["verification"], actual["authorization"]), ("unknown", "denied")
        )

    def test_keys(self):
        for k in BASE["plan"]["key"]:
            with self.subTest(key=k):
                p, r = trial()
                v = r[-1]["key"][k]
                r[-1]["key"][k] = "b" * len(v)
                pin(p, r[-1])
                self.check(p, r, "mismatch")
        p, r = trial()
        old = deepcopy(r[-1])
        old["key"]["attemptRef"] = "try1"
        old["observedAt"] = "2026-12-19T00:59:00Z"
        self.check(p, r + [old], "mismatch")

    def test_missing(self):
        for i in range(4):
            p, r = trial()
            self.check(p, r[:i] + r[i + 1 :], "unknown")
            for field in r[i]:
                bad = deepcopy(r)
                del bad[i][field]
                self.check(p, bad, "unknown")
        for obj in ("plan", "row"):
            p, r = trial()
            item = p if obj == "plan" else r[0]
            item["version"] = "v999"
            self.check(p, r, "unknown")
            item["version"] = "v1"
            item["key"]["attemptRef"] = "unknown"
            self.check(p, r, "unknown")

    def test_contract_versions_and_types_fail_closed(self):
        # A self-consistent old or mixed contract must not be silently migrated.
        p, r = trial()
        p["version"] = "v0"
        for row in r:
            row["version"] = "v0"
            pin(p, row)
        self.check(p, r, "unknown")

        p, r = trial()
        r[0]["version"] = "v0"
        pin(p, r[0])
        self.check(p, r, "unknown")

        for invalid in ("unknown", "custom-tool", None, []):
            p, r = trial()
            r[0]["evidenceType"] = invalid
            result = self.check(p, r, "unknown")
            self.assertIn("unknown:evidenceType", result["reasonCodes"])

        p, r = trial()
        r[0]["producer"] = r[0].pop("evidenceType")
        self.check(p, r, "unknown")

        p, r = trial()
        bad = deepcopy(r[0])
        bad["version"] = "v0"
        actual = self.check(p, r + [bad], "conflict")
        self.assertIn("unknown:record", actual["reasonCodes"])

        p, r = trial()
        bad = deepcopy(r[0])
        bad["procedureRef"] = "alternate"
        self.check(p, r + [bad], "conflict")

    def test_arbitrary_runtime_identity(self):
        p, r = trial()
        r[1]["data"]["client"] = "unrelated-public-runtime"
        pin(p, r[1])
        self.check(p, r, "matched", True)

    def test_time(self):
        for value, status in [
            ("2026-12-19T09:00:00+09:00", "matched"),
            ("2026-12-18T23:59:59Z", "stale"),
            ("2026-02-30T00:00:00Z", "unknown"),
            ("2026-12-19T01:00:01Z", "unknown"),
            ("2026-12-19T00:00:00", "unknown"),
        ]:
            p, r = trial()
            r[0]["observedAt"] = value
            pin(p, r[0])
            self.check(p, r, status, status == "matched")

    def test_conflict(self):
        p, r = trial()
        self.check(p, r + r, "matched", True)
        bad = deepcopy(r[-1])
        bad["observedAt"] = "2026-12-18T01:00:00Z"
        actual = self.check(p, r + [bad], "conflict")
        self.assertEqual(
            actual["reasonCodes"],
            ["conflict:duplicate", "mismatch:digest", "stale:expired"],
        )
        r[0]["artifactDigest"] = "0" * 64
        self.check(p, r, "mismatch")
        r[0]["artifactDigest"] = digest(r[0])
        r[-1]["data"]["verification"] = "failed"
        r[-1]["artifactDigest"] = digest(r[-1])
        self.check(p, r, "mismatch")

    def test_exclusions(self):
        for i, field, value in [
            (3, "kind", "control"),
            (2, "authorization", "granted"),
            (2, "observedEvents", False),
            (0, "specState", "obsolete"),
        ]:
            p, r = trial()
            r[i]["data"][field] = value
            pin(p, r[i])
            self.check(p, r, "unknown")
        for i, field, value in [
            (1, "mode", "declared"),
            (3, "audit", "unknown"),
            (2, "execution", "failed"),
        ]:
            p, r = trial()
            r[i]["data"][field] = value
            pin(p, r[i])
            self.check(p, r, "matched")
        p, r = trial()
        p.pop("independentQA")
        self.check(p, r, "matched")

    def test_anonymous_aggregate(self):
        p, r = trial()
        q, s = trial(run="run2")
        s[-1]["data"]["verification"] = "failed"
        pin(q, s[-1])
        self.check(q, s, "matched", True)
        batches = [
            ("AC1", p, r),
            ("AC1", p, r),
            ("AC1", q, s),
            ("AC2", trial("AC2")[0], []),
        ]
        expected = {
            "AC1": dict(
                total=2, eligible=2, missing=0, passed=1, constraints=None, cost=None
            ),
            "AC2": dict(
                total=1, eligible=0, missing=1, passed=0, constraints=None, cost=None
            ),
        }
        self.assertEqual(aggregate(batches), expected)
        self.assertEqual(aggregate(batches[::-1]), expected)
        with self.assertRaises(ValueError):
            aggregate([("AC2", p, r)])
        with self.assertRaises(ValueError):
            aggregate(batches + [("AC1", dict(p, ttlSeconds=10), r)])
        bad = deepcopy(r)
        bad[-1]["data"]["verification"] = "failed"
        self.assertEqual(
            aggregate([("AC1", p, r), ("AC1", p, bad)])["AC1"]["missing"], 1
        )


if __name__ == "__main__":
    unittest.main()
