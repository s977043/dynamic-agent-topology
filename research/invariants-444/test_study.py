import unittest
from copy import deepcopy
from study import index, changes

class TestIndex(unittest.TestCase):
    def test_weakening(self):
        for field, value in [('requires',[0]),('forbidden',[]),('exceptions',[1])]:
            candidate = deepcopy(index)
            candidate[0][field] = value
            self.assertIn(field, changes(candidate))

    def test_missing(self):
        self.assertTrue(changes(index[:-1]))
        self.assertFalse(changes(deepcopy(index)))

    def test_invalid(self):
        from study import trial
        for c,a in [(-1,'A'),(12,'B'),(0,''),(0,'AB')]:
            with self.assertRaises(ValueError):
                trial(c,a)
