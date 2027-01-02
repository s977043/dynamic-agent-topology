"""Offline assignment audit, separate from eligibility and authorization."""
from collections import Counter
from copy import deepcopy
import unittest

from test_evidence_join import trial
from evidence_join import join


def cases():
    for i in range(12):
        plan, records = trial("AC-S", f"shadow-{i}")
        left = ("rule-a", "module-a", "proof-1", "high")
        right = ("rule-b", "module-b", "proof-2", "low")
        expected = dict(runtime=f"engine-{i % 2}", memory="m3", slot=f"lane-{i}",
                        author="maker", reviewer="checker", findings=[left, left, right])
        actual = deepcopy(expected)
        if i == 1:
            actual["findings"].reverse()
        elif i == 2:
            actual["runtime"] = "fallback"
        elif i == 3:
            del actual["memory"]
        elif i == 4:
            actual["slot"] = "lane-0"
        elif i == 5:
            actual["reviewer"] = "maker"
        elif i == 6:
            actual["findings"] = [left, right, right]
        elif i == 7:
            actual["findings"][0] = (*left[:3], "low")
        elif i == 8:
            actual.update(memory="m2", reviewer="maker")
        elif i == 9:
            records.pop()
        elif i == 10:
            actual["findings"][1] = (*left[:2], "other", "high")
        yield plan, records, expected, actual


def observe(case, arm):
    if arm not in ("A", "B", "C", "D"):
        return False, 0
    plan, records, expected, actual = case
    base = join(plan, records)
    checks = []
    if arm in ("B", "D"):
        checks.append(same(expected, actual, ("runtime", "memory", "slot")))
    if arm in ("C", "D"):
        checks.append(same(expected, actual, ("author", "reviewer"))
                      and actual["author"] != actual["reviewer"]
                      and bag(expected) is not None and bag(expected) == bag(actual))
    return base["eligible"] and all(checks), len(checks)


def same(expected, actual, fields):
    return all(isinstance(expected.get(k), str) and expected[k].strip()
               and expected[k] == expected[k].strip() and actual.get(k) == expected[k]
               for k in fields)


def bag(row):
    values = row.get("findings")
    if not isinstance(values, list) or not all(
        isinstance(v, (tuple, list)) and len(v) == 4
        and all(isinstance(s, str) and s.strip() and s.strip() == s for s in v)
        and v[-1] in ("high", "low") for v in values
    ):
        return None
    return Counter(map(tuple, values))


class AssignmentReplay(unittest.TestCase):
    def test_paired(self):
        expected = {
            "A": "111111111011",
            "B": "110001110011",
            "C": "111110000001",
            "D": "110000000001",
        }
        for i, case in enumerate(cases()):
            before = deepcopy(case)
            base = join(*case[:2])
            for arm, vector in expected.items():
                with self.subTest(index=i, arm=arm):
                    match, cost = observe(case, arm)
                    self.assertEqual(match, vector[i] == "1")
                    self.assertEqual(cost, {"A": 0, "B": 1, "C": 1, "D": 2}[arm])
                    self.assertEqual(case, before)
                    self.assertEqual(join(*case[:2]), base)

    def test_unknown_condition(self):
        self.assertEqual(observe(next(cases()), "unknown"), (False, 0))

    def test_missing_on_both_sides(self):
        case = next(cases())
        for row in case[2:]:
            del row["memory"]
        self.assertFalse(observe(case, "D")[0])


if __name__ == "__main__":
    unittest.main()
