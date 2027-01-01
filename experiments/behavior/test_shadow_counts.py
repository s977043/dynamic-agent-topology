import unittest
from shadow_counts import summarize


class CountsTest(unittest.TestCase):
    def test_link_does_not_prove_success(self):
        row = dict(id="A", current=dict(verified=False), link="linked", shadow=["expired"])
        result = summarize([row, dict(id="B", current={})])
        self.assertEqual(result["verification"], {"unverified": 2})
        self.assertEqual(result["held"], 1)
        self.assertEqual(result["detection"], {"signal": 1, "missing": 1})
        self.assertEqual(result["links"], {"linked": 1, "unknown": 1})
        with self.assertRaises(ValueError):
            summarize([row, row])
