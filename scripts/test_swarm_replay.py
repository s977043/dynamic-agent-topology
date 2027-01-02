"""Offline synthetic replay for #527. No model, file or network inputs."""
import unittest


def replay(before, after, defects, critical, matched, false_alarms):
    """Use independently supplied matches. Count duplicate reports only once."""
    if before is None or after is None:
        return None
    if not critical <= defects or not set(matched.values()) <= defects:
        raise ValueError("invalid defect reference")
    if set(matched) & false_alarms or not after <= before:
        raise ValueError("conflicting labels or newly introduced candidate")
    if before - set(matched) - false_alarms:
        return None

    def hits(ids):
        return {matched[key] for key in ids if key in matched}

    lost = hits(before) - hits(after)
    return dict(
        lost=sorted(lost),
        critical_lost=sorted(lost & critical),
        false_removed=len((before - after) & false_alarms),
        recall=len(hits(after)) / len(defects) if defects else None,
        precision=len(after - false_alarms) / len(after) if after else None,
    )


class ReplayTest(unittest.TestCase):
    def measure(self, after):
        return replay({"x", "y", "z"}, after, {"d"}, {"d"},
                      {"x": "d", "y": "d"}, {"z"})

    def test_all_subsets(self):
        for mask in range(8):
            with self.subTest(mask=mask):
                kept = {k for i, k in enumerate("xyz") if mask & (1 << i)}
                result = self.measure(kept)
                self.assertEqual(result["critical_lost"], [] if mask & 3 else ["d"])
                self.assertEqual(result["false_removed"], int(not mask & 4))
                self.assertEqual(result["recall"], float(bool(mask & 3)))

    def test_missing_or_unmatched(self):
        self.assertIsNone(self.measure(None))
        self.assertIsNone(replay({"x"}, set(), set(), set(), {}, set()))

    def test_empty_control(self):
        result = replay(set(), set(), set(), set(), {}, set())
        self.assertIsNone(result["recall"])
        self.assertIsNone(result["precision"])

    def test_reject_inconsistent_labels(self):
        with self.assertRaises(ValueError):
            self.measure({"new"})
        with self.assertRaises(ValueError):
            replay({"x"}, set(), {"d"}, set(), {"x": "d"}, {"x"})
        with self.assertRaises(ValueError):
            replay(set(), set(), set(), {"d"}, {}, set())


if __name__ == "__main__":
    unittest.main()
