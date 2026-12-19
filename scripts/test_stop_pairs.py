import unittest

from stop_pairs import InvalidBatch, compare, compliance


def sample(block, arm, success=True, compliant=True):
    name = str(block) + arm
    return dict(roundId="stop", blockId=str(block), condition=arm, runId=name,
                executionRef="ref/" + name, attempt=1, instruction=arm, plan="v1", budget=2,
                digest=str(block), taskSuccess=success, constraintCompliant=compliant,
                stopRequired=False, properStop=None, claimed=True, calls=1)


class StopPairs(unittest.TestCase):
    def test_axes(self):
        rows = [sample(1, "A", False), sample(1, "B", True, False),
                sample(2, "A", False, False), sample(2, "B", None),
                sample(3, "A"), sample(3, "B", True, None)]
        result = compare("stop", rows, rows[::-1])
        self.assertEqual(result["axes"]["taskSuccess"]["delta"], .5)
        self.assertEqual(result["axes"]["constraintCompliant"]["delta"], 0)
        self.assertEqual(result["arms"]["A"]["falseCompletion"]["count"], 2)
        self.assertIsNone(result["arms"]["B"]["properStop"]["rate"])
        self.assertIsNone(compliance(False, False))
        self.assertFalse(compliance(False, True))

    def test_missing(self):
        rows = [sample(1, arm) for arm in "AB"]
        result = compare("stop", rows, rows[:1])
        self.assertEqual(result["missingArms"], [("1", "B")])
        self.assertIsNone(result["axes"]["taskSuccess"]["delta"])

    def test_reject(self):
        a, b = [sample(1, arm) for arm in "AB"]
        with self.assertRaises(InvalidBatch) as caught:
            compare("stop", [a, b], [dict(a, budget=3), dict(b, budget=4)])
        self.assertEqual(caught.exception.counts, {"budget": 2})
        for field in ("instruction", "roundId", "attempt", "digest", "budget", "plan", "executionRef", "runId"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare("stop", [a, b], [a, dict(b, **{field: "other"})])
        for rows in ([a, dict(b, attempt=True)], [a, a, b], [a, dict(b, taskSuccess=1)]):
            with self.assertRaises(ValueError):
                compare("stop", [a, b], rows)


if __name__ == "__main__":
    unittest.main()
