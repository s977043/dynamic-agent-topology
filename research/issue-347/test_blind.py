import unittest
from blind import _score, score, reconcile


class Blind(unittest.TestCase):
    def test_blind(self):
        packet = dict(id='a'*32, case=4, outputs=[(1, 0)])
        with self.assertRaises(ValueError):
            score(packet, b"[]")
        self.assertFalse(_score(packet, [(1, False)])[2])
        with self.assertRaises(ValueError):
            _score(dict(packet, arm='A'), [(1, False)])
        with self.assertRaises(ValueError):
            _score(packet, [])

    def test_pairs(self):
        key = {f'{4*i+j:032x}': (i, a) for i in range(1, 13) for j,a in enumerate('ABCD')}
        rows = [(uid, i, arm == 'D') for uid,(i,arm) in key.items()]
        self.assertEqual(reconcile(rows, rows[::-1], key)['D'], [1]*12)
        for bad in (rows[:-1], rows + rows[:1], [(*rows[0][:2], True)] + rows[1:],
                    [(rows[0][0], 2, False)] + rows[1:]):
            with self.assertRaises(ValueError):
                reconcile(rows, bad, key)
