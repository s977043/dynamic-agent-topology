"""Development-only replay of synthetic assignments. No experiment launch."""
import random
import unittest

from test_swarm_budget import ARMS, METRICS, audit


def schedule(seed):
    """Balance baseline model and arm position within each four-block group."""
    rng = random.Random(seed)
    result = {}
    for group in range(3):
        order = list(ARMS)
        rng.shuffle(order)
        pairs = [("m1", "m2"), ("m2", "m1")] * 2
        rng.shuffle(pairs)
        for offset, (first, second) in enumerate(pairs):
            key = f"dev-{4 * group + offset}"
            result[key] = (order[offset:] + order[:offset],
                           dict(X=first, Y=second, V="check"))
    return result


def reconcile(rows, seed, caps):
    """Return paired eligibility only. Keep incomplete blocks in the denominator."""
    planned = schedule(seed)
    grouped = {key: [] for key in planned}
    seen = set()
    for row in rows:
        key = row["snapshot"]
        if key not in planned or row["ref"] in seen:
            raise ValueError("unknown block or reused attempt")
        if (type(row["position"]) is not int
                or row["position"] != planned[key][0].index(row["arm"])):
            raise ValueError("unexpected arm position")
        seen.add(row["ref"])
        grouped[key].append(row)
    reports = {key: audit(grouped[key], caps, key, models)
               for key, (_, models) in planned.items()}
    paired = [key for key, arms in reports.items()
              if all(result["eligible"] for result in arms.values())]
    return reports, paired


class BlockTest(unittest.TestCase):
    def setUp(self):
        self.rows = []
        self.caps = dict.fromkeys(METRICS, 3)
        for key, (order, models) in schedule(527).items():
            for pos, arm in enumerate(order):
                for slot, role in enumerate(ARMS[arm]):
                    self.rows.append(dict(snapshot=key, arm=arm, position=pos,
                                          ref=f"{key}-{arm}-{slot}", attempt=1,
                                          slot=slot, status="ok", model=models[role],
                                          **dict.fromkeys(METRICS, 1)))

    def test_balanced(self):
        plan = schedule(527)
        self.assertEqual(sum(m["X"] == "m1" for _, m in plan.values()), 6)
        for arm in ARMS:
            for i in range(4):
                self.assertEqual(sum(order[i] == arm for order, _ in plan.values()), 3)
        self.assertEqual(len(self.rows), 96)  # 84 review slots + 12 checks
        result, paired = reconcile(self.rows, 527, self.caps)
        self.assertEqual(sum(map(len, result.values())), 48)
        self.assertEqual(len(paired), 12)
        self.assertEqual(reconcile(reversed(self.rows), 527, self.caps), (result, paired))

    def test_missing(self):
        result, paired = reconcile(self.rows[8:], 527, self.caps)
        self.assertEqual(len(result), 12)
        self.assertEqual(len(paired), 11)
        self.assertFalse(result["dev-0"]["D"]["eligible"])

    def test_mismatch(self):
        for field, value in [("position", 1), ("snapshot", "foreign"),
                             ("model", "fallback"), ("ref", self.rows[-1]["ref"])]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                reconcile([dict(self.rows[0], **{field: value})] + self.rows[1:],
                          527, self.caps)


if __name__ == "__main__":
    unittest.main()
