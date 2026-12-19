import unittest

from compression_pairs import CASES, evaluate


class CompressionTests(unittest.TestCase):
    def test_recovery(self):
        full, short, related = evaluate(CASES["recover"]).values()
        self.assertLess(short["totalCost"], full["totalCost"])
        self.assertEqual(short["status"], "REGRESSION")
        self.assertEqual(short["lostNewCritical"], ["new"])
        self.assertEqual(related["lost"], [])
        self.assertEqual(related["recall"], 1)

    def test_known(self):
        row = evaluate(CASES["known"])["summary"]
        self.assertEqual(row["missedCritical"], ["old"])
        self.assertEqual(row["lostNewCritical"], [])

    def test_clean(self):
        row = evaluate(CASES["clean"])["summary"]
        self.assertEqual(row["falsePositives"], 1)
        self.assertIsNone(row["recall"])

    def test_timeout_counts_retry(self):
        row = evaluate(CASES["timeout"])["summary"]
        self.assertEqual((row["inputTokens"], row["totalCost"]), (8, 19))
        self.assertIsNone(row["lost"])
        self.assertIsNone(row["detected"])
        self.assertEqual(row["status"], "INCONCLUSIVE")

    def test_missing_cost(self):
        row = evaluate(CASES["unknown_cost"])["summary"]
        self.assertIsNone(row["totalCost"])
        self.assertEqual(row["recall"], 1)
        self.assertEqual(row["status"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
