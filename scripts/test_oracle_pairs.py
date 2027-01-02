"""Exploration-only contract checks. No model or evaluation corpus."""
import unittest
from oracle_pairs import summarize, review_misses


def report():
    blocks = [
        dict(scenario="s", blockId=str(i), runIds=[f"a{i}", f"b{i}"],
             baseline={"taskSuccess": a}, candidate={"taskSuccess": b},
             delta={"taskSuccess": b-a})
        for i, (a, b) in enumerate([(0, 0), (1, 1), (0, 1), (1, 0)])
    ]
    return dict(pairedBlocks=blocks, invalidBlocks=[], excludedBlocks=[],
                pairedBlockCount=4, invalidBlockCount=0, excludedBlockCount=0)


class OraclePairs(unittest.TestCase):
    def test_cells(self):
        self.assertEqual(summarize(report())["cells"],
                         dict(both_correct=1, both_wrong=1, improved=1, regressed=1))

    def test_invalid(self):
        for key, value in (("runIds", ["a0","b0"]), ("blockId","0"),
                           ("baseline", {"taskSuccess": None}), ("delta", {"taskSuccess": 1})):
            data = report()
            data["pairedBlocks"][1][key] = value
            with self.assertRaises(ValueError):
                summarize(data)

    def test_unscored(self):
        data = report()
        data.update(pairedBlocks=[], pairedBlockCount=0, invalidBlockCount=1,
                    invalidBlocks=[dict(scenario="s", blockId="z", runIds=["a"], reasons=["missing"])])
        self.assertIsNone(summarize(data)["bothWrongRate"])

    def test_shared_vs_lost(self):
        for x, shared, lost in [("ab", ["c"], []), ("ac", [], ["c"]), ("abc", [], ["c"])]:
            r = review_misses(set("abc"), {"c"}, set(x), set("ab"))
            self.assertEqual(r["sharedCritical"], shared)
            self.assertEqual(r["lostCritical"], lost)

    def test_no_oracle_and_clean(self):
        self.assertIsNone(review_misses(set(), set(), set(), set())["sharedRate"])
        self.assertEqual(review_misses({"a"}, set(), set(), set())["shared"], ["a"])
        self.assertEqual(review_misses({"a"}, set(), None, set())["status"], "INCONCLUSIVE")
        for oracle in (None, {"b"}, {""}):
            with self.assertRaises(ValueError):
                review_misses(oracle, {"a"}, set(), set())


    def test_review_pairs_when_available(self):
        import importlib.util
        if importlib.util.find_spec("review_pairs") is None:
            self.skipTest("optional DAT #383 integration")
        from review_pairs import compare_reviews
        oracle, critical = set("abc"), {"c"}
        for left in ("ab", "ac", "abc"):
            a, b = [[left[0]], list(left), []], [["a"], ["b"], []]
            repeat, route = compare_reviews(a, b, oracle, critical)
            for row, x, y in [(repeat, set(left[0]), set(left)), (route, set(left), set("ab"))]:
                result = review_misses(oracle, critical, x, y)
                self.assertEqual(result["lostCritical"], row["lost_critical"])
                self.assertEqual(sorted(result["sharedCritical"] + result["lostCritical"]),
                                 row["missed_critical"])
        repeat, route = compare_reviews(a, None, oracle, critical)
        self.assertEqual(repeat["status"], "COMPLETE")
        self.assertEqual(route["status"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
