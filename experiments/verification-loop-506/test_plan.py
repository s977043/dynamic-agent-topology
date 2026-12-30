import unittest
from plan import allocate, ready


class PlanTest(unittest.TestCase):
    def test_balance(self):
        rows = allocate({str(i): {"defect": i < 8} for i in range(12)})
        self.assertEqual(len(rows), 48)
        for arm in 'ABCD':
            self.assertEqual(sum(r[1] == arm and r[2] for r in rows), 8)
        for i in range(4):
            self.assertEqual(sorted(r[1] for r in rows[i::4] if not r[2]), list('ABCD'))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            allocate({})
        self.assertFalse(ready({}, {}))
