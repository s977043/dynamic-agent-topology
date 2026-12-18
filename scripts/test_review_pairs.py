"""Synthetic regression cases for DAT #370."""
import unittest

from review_pairs import compare_reviews


class ReviewPairs(unittest.TestCase):
    def setUp(self):
        self.a = [["a"], ["a", "b"], ["b"]]
        self.b = [["a"], ["b"], ["c"]]

    def compare(self):
        return compare_reviews(self.a, self.b, {"a", "b", "c"}, {"b"})

    def test_prefix_and_route(self):
        repeat, route = self.compare()
        self.assertEqual(repeat["gained"], ["b"])
        self.assertEqual(route["gained"], ["c"])
        self.assertEqual(route["lost"], [])

    def test_swap(self):
        self.b[1] = ["a"]
        route = self.compare()[1]
        self.assertEqual(route["lost_critical"], ["b"])
        self.assertEqual(route["recall_delta"], 0)

    def test_missing_route(self):
        self.b[1] = None
        repeat, route = self.compare()
        self.assertEqual(repeat["gained"], ["b"])
        self.assertEqual(route["status"], "INCONCLUSIVE")

    def test_failed_baseline(self):
        self.a[2] = None
        for pair in self.compare():
            self.assertEqual(pair["status"], "INCONCLUSIVE")

    def test_clean(self):
        passes = [[], [], []]
        for pair in compare_reviews(passes, passes, set(), set()):
            self.assertIsNone(pair["recall_delta"])

    def test_unmatched(self):
        self.a[0] = ["unknown"]
        with self.assertRaises(ValueError):
            self.compare()

    def test_duplicates(self):
        self.b = [["a", "a"]] * 3
        self.assertEqual(self.compare()[1]["gained"], [])


def fixture():
    def slot(condition, index):
        ref = f"{condition}-{index}"
        return dict(
            executionRef=ref, costMicros=10, status="ok", matches=["a"],
            falsePositives=[], evaluation=dict(
                apiVersion="dat/v1alpha1", kind="RunEvaluation", verdict="pass",
                metadata=dict(runId=ref, experiment="demo", scenario="case",
                              blockId="snapshot-r1", condition=condition),
                executionContext=dict(runtime="mock", model="fixture"),
                outcome=dict(taskSuccess=True, regressionDetected=False,
                             acceptanceCriteriaPassed=1, acceptanceCriteriaTotal=1),
                collaboration=dict(topologyAdherence=1, boundaryViolations=0,
                                   handoffFailures=0, humanInterventions=0),
                evidence=dict(requiredGates=1, passedGates=1, completeness=1),
                efficiency=dict(inputTokens=2, outputTokens=1, wallClockMs=5,
                                agentInvocations=1, coordinationTransitions=0)))
    return {key: [slot(key, i) for i in range(3)] for key in ("A3", "B3")}


class Integration(unittest.TestCase):
    def setUp(self):
        self.rows = fixture()

    def report(self):
        from review_pairs import measure
        return measure(self.rows, {"a"}, {"a"}, {"A1": ["a"], "A3": ["a"], "B3": []})

    def test_accounting(self):
        result = self.report()
        self.assertEqual(result["costMicros"], 60)
        self.assertEqual(result["tokens"], 18)
        self.assertEqual(result["B3"]["aggregationLoss"], ["a"])
        self.assertAlmostEqual(result["A3"]["duplicateRate"], 2 / 3)

    def test_timeout(self):
        self.rows["B3"][1] = dict(status="timeout", executionRef="t", costMicros=5)
        result = self.report()
        self.assertEqual(result["costMicros"], 55)
        self.assertIsNone(result["tokens"])
        self.assertEqual(result["pairs"][0]["status"], "COMPLETE")
        self.assertIsNone(result["B3"])

    def test_mismatch(self):
        for key in ("blockId", "condition", "runId"):
            self.rows = fixture()
            self.rows["B3"][0]["evaluation"]["metadata"][key] = "A3-0"
            with self.assertRaises(ValueError):
                self.report()

    def test_unattributed_cost(self):
        self.rows["B3"][1] = dict(status="missing", costMicros=5)
        with self.assertRaises(ValueError):
            self.report()

    def test_context_mismatch_even_on_timeout(self):
        slot = self.rows["B3"][1]
        slot["status"] = "timeout"
        slot["evaluation"]["executionContext"]["model"] = "other"
        with self.assertRaises(ValueError):
            self.report()

    def test_reuse(self):
        self.rows["B3"][0]["executionRef"] = "A3-0"
        with self.assertRaises(ValueError):
            self.report()

    def test_clean_false_positive(self):
        from review_pairs import measure
        for row in self.rows["A3"] + self.rows["B3"]:
            row.update(matches=[], falsePositives=["fp"])
        result = measure(self.rows, set(), set(), {})
        self.assertEqual(result["A3"]["falsePositives"], 1)
        self.assertIsNone(result["A3"]["aggregationLoss"])
        self.assertIsNone(result["pairs"][0]["recall_delta"])


if __name__ == "__main__":
    unittest.main()
