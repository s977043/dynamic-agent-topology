"""#93. Synthetic costs only. Every arm starts after the same stalled probe."""
import json
import sys
import unittest

from test_search_order_shadow import replay

ARMS = ("simple", "trust", "return", "blind")
# Bounded mock history: (source, observed tick, success). Clock=100.
GOOD = (("a", 99, True), ("b", 95, True))
CONFLICT = GOOD + (("c", 94, False),)
# Scores for R and BC, unavailable until that probe is paid for.
GROUPS = {
    "parser": [(GOOD, 0, 3), (GOOD, 3, 0), (CONFLICT, 3, -1)],
    "cache": [(GOOD, 3, -1), (GOOD[:1], 3, 0), ((), 0, 3)],
    "retry": [(GOOD, 0, 0), (GOOD, 0, 3), (CONFLICT, 0, 3)],
}


def trusted(history):
    # Caller supplies records scoped to this fixture and revision.
    sources = set()
    for source, tick, success in history:
        if type(tick) is not int or not 90 < tick <= 100:
            continue
        if success is not True or not source or source in sources:
            return False
        sources.add(source)
    return len(sources) >= 2


def run(arm, case, limit=34):
    history, r, bc = case
    costs = dict(probe=0, lookup=0, check=0, switch=0)
    trace = []

    def pay(kind, units):
        if sum(costs.values()) + units > limit:
            return False
        costs[kind] += units
        return True

    def probe(key, value):
        if not pay("probe", 10):
            return "budget"
        trace.append(key)
        return replay("B0", {"A": value}, budget=1)[0]

    status = probe("A", 0)
    if status == "exhausted":
        key = "R"
        if arm in ("trust", "return"):
            if not pay("lookup", 1) or not pay("check", len(history)):
                return "budget", costs, trace
            if trusted(history):
                key = "BC"
        value = bc if key == "BC" else r
        status = probe(key, value)
        if status == "exhausted" and value == 0 and arm in ("return", "blind"):
            if not pay("switch", 1):
                return "budget", costs, trace
            status = probe("R" if key == "BC" else "BC", r if key == "BC" else bc)
    return status, costs, trace


def report():
    return {group: [{arm: run(arm, case) for arm in ARMS} for case in cases]
            for group, cases in GROUPS.items()}


class Tests(unittest.TestCase):
    def test_veto(self):
        self.assertTrue(trusted(GOOD))
        for records in (CONFLICT, GOOD[:1], GOOD[:1]*2, GOOD + (("a", 99, False),),
                        GOOD[:1] + (("b", 90, True),), GOOD[:1] + (("b", 101, True),)):
            self.assertFalse(trusted(records))

    def test_return(self):
        case = (GOOD, 3, 0)
        self.assertEqual(run("return", case), ("success",
                         dict(probe=30, lookup=1, check=2, switch=1), ["A", "BC", "R"]))
        for score, status in ((-1, "regression"), (None, "missing"), (1, "exhausted")):
            self.assertEqual(run("return", (GOOD, 3, score))[::2], (status, ["A", "BC"]))
        self.assertEqual(run("return", case, 33)[0], "budget")

    def test_cap(self):
        for cases in GROUPS.values():
            for case in cases:
                for arm in ARMS:
                    for limit in range(36):
                        _, costs, trace = run(arm, case, limit)
                        self.assertLessEqual(sum(costs.values()), limit)
                        self.assertEqual(costs["probe"], 10 * len(trace))


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
