import json
import unittest
from prospective import ALL, NORMAL, EXTRA, REPO, allocate, score, unique


def sample(number=1):
    return dict(number=number, repo=REPO, opened="2027-01-01T00:00:00Z",
                base="a"*40, head="b"*40, before=dict.fromkeys(ALL, True),
                after=dict.fromkeys(ALL, True), truth=[])


class Protocol(unittest.TestCase):
    def test_cycle(self):
        arms = [allocate(i) for i in range(1, 21)]
        for row in arms:
            self.assertEqual(row["A"], ())
            self.assertEqual(row["D"], EXTRA)
            for arm in "BC":
                self.assertEqual(len(row[arm]), 2)
                self.assertEqual(len(set(row[arm])), 2)
                self.assertFalse(set(row[arm]) & set(NORMAL))
        for k in EXTRA:
            self.assertEqual(sum(k in x["C"] for x in arms), 8)
            self.assertEqual(sum(k in x["B"] for x in arms), 20 if k == "empty" else 5)

    def test_mandatory_and_reverse(self):
        row = sample()
        row["truth"] = ["bucket", "empty"]
        row["after"]["bucket"] = False
        row["before"]["empty"] = False
        result = score([1], [row])["arms"]
        for stats in result.values():
            self.assertEqual(stats["mandatory"], 10)
            self.assertEqual(stats["hits"], [1])
        self.assertEqual([s["missing_labels"] for s in result.values()], [1, 0, 1, 0])

    def test_negative_and_extra_alarm(self):
        row = sample()
        self.assertEqual(score([1], [row])["negatives"], 1)
        row["before"]["empty"] = False
        row["before"]["key"] = False
        row["truth"] = ["key"]
        b = score([1], [row])["arms"]["B"]
        self.assertEqual(b["false_prs"], [1])
        self.assertEqual(b["details"], [dict(number=1, hit=["key"], false=["empty"], missed=[])])

    def test_paired(self):
        first, second = sample(), sample(2)
        for row, label in [(first, "empty"), (second, "large")]:
            row["truth"] = [label]
            row["after"][label] = False
        result = score([1, 2], [first, second])
        self.assertEqual(result["only_B"], [1])
        self.assertEqual(result["only_C"], [2])

    def test_census(self):
        for ids, rows in [([], []), ([1], []), ([1, 1], [sample()]),
                          ([1], [sample(), sample()]), ([1], [sample(2)])]:
            with self.assertRaises(ValueError):
                score(ids, rows)

    def test_input(self):
        for k, v in [("repo", "other"), ("opened", "2027-02-01T00:00:00Z"),
                     ("opened", "2026-12-31T23:59:59Z"), ("head", "a"*40),
                     ("truth", ["stale"]), ("number", True), ("before", {}),
                     ("after", dict.fromkeys(ALL, 1))]:
            with self.assertRaises(ValueError):
                score([1], [dict(sample(), **{k:v})])
        with self.assertRaises(ValueError):
            json.loads('{"x":1,"x":2}', object_pairs_hook=unique)
