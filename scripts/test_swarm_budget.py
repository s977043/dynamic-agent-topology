"""#527: offline accounting for one synthetic block. No live execution."""
import unittest

ARMS = {"A": ("X",), "B": ("X", "X"), "C": ("X", "Y"), "D": ("X", "Y", "V")}
METRICS = ("tokens", "micros", "elapsed_ms")


def audit(rows, caps, snapshot, models):
    """X/Y are counterbalanced by the caller. V is the verification leg.
    Charge all attempts. Elapsed is cumulative work, not parallel wall time.
    """
    if (not isinstance(snapshot, str) or not snapshot.strip()
            or set(models) != {"X", "Y", "V"} or models["X"] == models["Y"]
            or not all(isinstance(x, str) and x.strip() == x and x for x in models.values())
            or set(caps) != set(METRICS)
            or any(type(v) is not int or v <= 0 for v in caps.values())):
        raise ValueError("invalid controls")
    slots = {(arm, i): [] for arm, roles in ARMS.items() for i in range(len(roles))}
    seen = set()
    for row in rows:
        arm, index, attempt, ref = (row[k] for k in ("arm", "slot", "attempt", "ref"))
        if (type(index) is not int or (arm, index) not in slots
                or type(attempt) is not int or attempt < 1
                or not isinstance(ref, str) or not ref or ref.strip() != ref or ref in seen
                or row["snapshot"] != snapshot
                or row["model"] != models[ARMS[arm][index]]
                or row["status"] not in ("ok", "failed", "timeout")):
            raise ValueError("invalid attempt")
        seen.add(ref)
        slots[arm, index].append(row)
    result = {}
    for arm, roles in ARMS.items():
        totals = dict.fromkeys(METRICS, 0)
        complete = True
        for i in range(len(roles)):
            attempts = sorted(slots[arm, i], key=lambda r: r["attempt"])
            if not attempts:
                complete = False
                totals = dict.fromkeys(METRICS)
                continue
            for j, row in enumerate(attempts, 1):
                if row["attempt"] != j or (j < len(attempts) and row["status"] == "ok"):
                    raise ValueError("invalid retry history")
                for key in METRICS:
                    value = row.get(key)
                    if value is not None and (type(value) is not int or value < 0):
                        raise ValueError("invalid usage")
                    if value is None or totals[key] is None:
                        totals[key] = None
                    else:
                        totals[key] += value
            complete &= attempts[-1]["status"] == "ok"
        exceeded = [k for k in METRICS if totals[k] is not None and totals[k] > caps[k]]
        eligible = complete and not exceeded and None not in totals.values()
        result[arm] = dict(usage=totals, exceeded=exceeded, eligible=eligible)
    return result


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.models = dict(X="first", Y="second", V="verifier")
        self.rows = [dict(arm=a, slot=i, ref=a+str(i), attempt=1, snapshot="dev",
                          model=self.models[m], status="ok", **dict.fromkeys(METRICS, 1))
                     for a, roles in ARMS.items() for i, m in enumerate(roles)]

    def report(self):
        return audit(self.rows, dict.fromkeys(METRICS, 3), "dev", self.models)

    def test_four_arms(self):
        result = self.report()
        self.assertEqual([r["usage"]["tokens"] for r in result.values()], [1, 2, 2, 3])
        self.assertTrue(all(r["eligible"] for r in result.values()))
        self.rows.reverse()
        self.assertEqual(result, self.report())

    def test_missing_verifier(self):
        self.rows.pop()
        self.assertFalse(self.report()["D"]["eligible"])
        self.assertIsNone(self.report()["D"]["usage"]["micros"])

    def test_retry_charged(self):
        first = self.rows[-1]
        self.rows.append(dict(first, ref="retry", attempt=2))
        first["status"] = "timeout"
        self.assertEqual(self.report()["D"]["exceeded"], list(METRICS))
        self.assertFalse(self.report()["D"]["eligible"])

    def test_unknown_usage(self):
        del self.rows[0]["tokens"]
        self.assertFalse(self.report()["A"]["eligible"])
        self.assertIsNone(self.report()["A"]["usage"]["tokens"])

    def test_invalid(self):
        for key, value in dict(tokens=True, micros=-1, model="fallback", snapshot="old",
                               ref="B0", attempt=2, slot=False).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit([dict(self.rows[0], **{key: value})] + self.rows[1:],
                      dict.fromkeys(METRICS, 3), "dev", self.models)


if __name__ == "__main__":
    unittest.main()
