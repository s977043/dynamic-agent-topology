"""Offline checks only. No model invocation or authorization."""
import unittest

from plan import plan, TASKS
from preflight import grade, validate


class Checks(unittest.TestCase):
    def test_allocation(self):
        rows = list(plan())
        self.assertEqual(validate(rows), 48)
        for bad in [rows[:-1], rows + rows[:1], rows[::-1],
                    [(*r[:-1], rows[1-i][-1]) if i < 2 else r for i,r in enumerate(rows)],
                    [(*r[:-1], rows[(i+1)%12][-1]) for i,r in enumerate(rows)],
                    [(*r[:-1], 'ABCD') for r in rows],
                    [(*r[:-1], ('ABCD','BCDA','CDAB','DABC')[i%4])
                     for i,r in enumerate(rows)]]:
            with self.assertRaises(ValueError):
                validate(bad)

    def test_examples(self):
        count = 0
        for _, examples in TASKS:
            for original, expected in examples:
                self.assertTrue(grade(original, original, expected, expected))
                self.assertFalse(grade(original, original, expected, None if expected is not None else 0))
                count += 1
        self.assertEqual(count, 28)

    def test_type_and_mutation(self):
        for expected, actual in [(True, 1), (0, False), ([1], [True]),
                                 ({'id': 0}, {'id': False}), ([1], (1,))]:
            self.assertFalse(grade([], [], expected, actual))
        self.assertFalse(grade([True], [1], True, True))
