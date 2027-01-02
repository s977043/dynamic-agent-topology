import unittest
from dataclasses import replace

from shadow import Event, Replay


def event(n, kind="claim", actor=1, **kwargs):
    return Event(1, 2, 3, n, actor, kind, **kwargs)


class TestReplay(unittest.TestCase):
    def setUp(self):
        self.s = Replay(1, 2, 3, "D")

    def test_isolation(self):
        for field in ("run", "attempt", "task", "epoch", "seq"):
            self.assertFalse(self.s.append(replace(event(1), **{field: 5})))
        self.assertFalse(self.s.append(event(1, target=None)))
        self.assertFalse(self.s.append(event(1, actor=True)))
        self.assertFalse(self.s.append(event(1, "approve")))
        self.assertFalse(self.s.append(event(1, evidence="free text")))
        self.assertEqual(self.s.log, ())

    def test_delivery(self):
        self.assertFalse(self.s.append(event(2)))
        self.assertTrue(self.s.append(event(1)))
        self.assertFalse(self.s.append(event(1)))
        self.assertFalse(self.s.append(event(1, actor=2)))
        self.assertTrue(self.s.append(event(2, actor=2)))
        self.assertEqual(self.s.read(1), ((event(2, actor=2),), 2))
        with self.assertRaises(ValueError):
            self.s.read(3)

    def test_collision(self):
        for e in (event(1), event(2, actor=2), event(3, "release")):
            self.assertTrue(self.s.append(e))
        self.assertEqual(self.s.owners[1], {2})
        self.assertFalse(self.s.append(event(4, "expire")))
        self.assertTrue(self.s.append(event(4, "expire", 0)))
        self.assertTrue(self.s.append(event(5, actor=3, epoch=2)))
        self.assertFalse(self.s.append(event(6, "release", 2)))
        self.assertEqual(self.s.owners[1], {3})

    def test_progress(self):
        for arm in "ABCD":
            s = Replay(1, 2, 3, arm)
            self.assertFalse(s.append(event(1, "midpoint", 1)))
            self.assertFalse(s.append(event(1, "midpoint", 0, evidence=9)))
            self.assertTrue(s.append(event(1, "midpoint", 0)))
            self.assertEqual(s.notice, (1, 2) if arm == "D" else ())
            restored = Replay(1, 2, 3, arm, s.checkpoint())
            self.assertFalse(restored.append(event(2, "midpoint", 0)))
            self.assertEqual(restored.notice, s.notice)

    def test_fixed(self):
        for arm in "AB":
            self.assertFalse(Replay(1, 2, 3, arm).append(event(1)))

    def test_lineage(self):
        for e in (event(1, "report"), event(2, "forward", 2, parent=1),
                  event(3, "adopt", 3, parent=2), event(4, "correct", 1, parent=1),
                  event(5, "adopt", 4, parent=2)):
            self.assertTrue(self.s.append(e))
        self.assertEqual(self.s.audit({1}), ({1}, {1}))
        self.assertEqual(self.s.audit(set()), (set(), set()))
        self.assertFalse(self.s.append(event(6, "forward", parent=6)))
        self.assertFalse(self.s.append(event(6, "forward", parent=2, target=2)))
        self.assertFalse(self.s.append(event(6, "forward", parent=2, evidence=2)))
        self.assertEqual(Replay(1, 2, 3, "D", self.s.checkpoint()).audit({1}), ({1}, {1}))

    def test_midpoint_independent_of_lease(self):
        self.assertTrue(self.s.append(event(1)))
        self.assertTrue(self.s.append(event(2, "release")))
        self.assertTrue(self.s.append(event(3, "midpoint", 0)))
        self.assertFalse(self.s.append(event(4, "claim")))
        self.assertTrue(self.s.append(event(4, "claim", epoch=2)))

    def test_correction_without_reuse(self):
        for e in (event(1, "report"), event(2, "adopt", 2, parent=1),
                  event(3, "correct", parent=1)):
            self.assertTrue(self.s.append(e))
        self.assertEqual(self.s.audit({1}), ({1}, set()))
        with self.assertRaises(ValueError):
            self.s.audit({2})

    def test_resume_binding(self):
        self.s.append(event(1, "midpoint", 0))
        saved = self.s.checkpoint()
        for args in [(1, 2, 3, "C"), (9, 2, 3, "D"), (1, 3, 3, "D"), (1, 2, 4, "D")]:
            with self.assertRaises(ValueError):
                Replay(*args, saved)
        for changed in [(False, None, True), (True,), (1, None, False)]:
            with self.assertRaises(ValueError):
                Replay(1, 2, 3, "D", saved, checks=changed)
        with self.assertRaises(ValueError):
            Replay(1, 2, 3, "D", self.s.log)
        self.assertEqual(Replay(1, 2, 3, "D", saved).notice, (1, 2))

    def test_empty_resume_binding(self):
        with self.assertRaises(ValueError):
            Replay(1, 2, 3, "C", self.s.checkpoint())

    def test_scope_types(self):
        for value in (True, 1.0):
            saved = replace(self.s.checkpoint(), scope=(value, 2, 3))
            with self.assertRaises(ValueError):
                Replay(1, 2, 3, "D", saved)

    def test_label_types_before_deduplication(self):
        self.s.append(event(1, "report"))
        for labels in ([1, True], [True, 1], [1, 1.0], [1.0, 1]):
            with self.assertRaises(ValueError):
                self.s.audit(iter(labels))
        self.assertEqual(self.s.audit([1, 1]), (set(), set()))

    def test_bad_restore(self):
        with self.assertRaises(ValueError):
            Replay(1, 2, 3, "D", replace(self.s.checkpoint(), events=(event(2),)))


if __name__ == "__main__":
    unittest.main()
