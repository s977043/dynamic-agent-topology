import unittest

from score_integrated import score


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.oracle = {"x": ["implementation"]}
        self.row = dict(id="x", current=dict(status="FAIL", verified=False),
                        reference=[], shadow=["implementation"])
        self.report = dict(historical=dict(verified=False, status="NOT_RUN"), rows=[self.row])

    def test_signal_without_diagnosis(self):
        result = score(self.report, self.oracle)
        self.assertEqual(result["signals"]["current"]["hits"], ["x"])
        self.assertEqual(result["diagnosis"]["reference"]["matched"], 0)

    def test_control(self):
        self.row["current"]["status"] = "PASS"
        result = score(self.report, {"x": []})
        self.assertEqual(result["signals"]["current"]["false_alarms"], [])
        self.assertEqual(result["signals"]["integrated"]["false_alarms"], ["x"])

    def test_missing_and_promotion(self):
        with self.assertRaises(ValueError):
            score(self.report, {"x": [], "y": []})
        for target in [self.report["historical"], self.row["current"]]:
            target["verified"] = True
            with self.assertRaises(ValueError):
                score(self.report, self.oracle)
            target["verified"] = False
