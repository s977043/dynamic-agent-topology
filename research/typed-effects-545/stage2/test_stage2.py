import json
import unittest
from pathlib import Path
from stage2 import run_cases

ROOT = Path(__file__).resolve().parent

class Study(unittest.TestCase):
    def test_frozen_matrix(self):
        cases = json.loads((ROOT / "cases.json").read_text())
        rows = run_cases(cases)
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({r["id"] for r in rows}), 30)
        for row in rows:
            with self.subTest(case=row["id"]):
                self.assertEqual(row["actual"], row["expected"])
                self.assertFalse(row["mayExecute"])
                self.assertFalse(row["maySkip"])
    def test_counts(self):
        rows = run_cases(json.loads((ROOT / "cases.json").read_text()))
        self.assertEqual(sum(r["actual"] == "CONSISTENT" for r in rows), 3)
        self.assertEqual(sum(r["actual"] == "CANDIDATE" for r in rows), 2)
        self.assertEqual(sum(r["actual"] == "HOLD" for r in rows), 25)

if __name__ == "__main__":
    unittest.main()
