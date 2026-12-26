import unittest
from shadow import holm, run, audit, plan, sample

class TestShadow(unittest.TestCase):
    def test_holm(self):
        self.assertEqual(holm([.05/3,.025,.05]),[True]*3)
        self.assertEqual(holm([.02,.02,.001]),[True]*3)
        self.assertEqual(holm([.03,.03,.001]),[False,False,True])
        self.assertRaises(ValueError,holm,[float('nan')])

    def test_history(self):
        rows=sample()
        self.assertEqual(len(plan()),48)
        self.assertTrue(audit(rows))
        for bad in (rows[:-1],rows+rows[:1],rows[::-1],[dict(rows[0],attempt='x')]+rows[1:]):
            self.assertFalse(audit(bad))
        self.assertEqual(run(rows)['status'],'complete')
        self.assertEqual(run(rows[:-1])['status'],'insufficient')

    def test_known(self):
        from shadow import paired, simulate
        self.assertEqual(paired([0]*12)["p"],1)
        self.assertEqual(paired([-1]*12)["p"],2/4096)
        self.assertEqual([x["reject_null"] for x in run(sample())["tests"]],[True,False,False])
        for key in ("score","candidate","evidence","parent","cost"):
            rows = sample()
            rows[1][key] = "changed"
            self.assertFalse(audit(rows))
        checks = simulate()
        self.assertLess(checks["independent"],checks["raw"])
        self.assertGreater(checks["power"],.3)

    def test_audit_reasons(self):
        from shadow import problems
        rows = sample()
        self.assertIn("missing",problems(rows[:-2]))
        self.assertIn("duplicate",problems(rows+rows[-2:]))
        self.assertIn("lineage",problems([dict(rows[0],parent="x")]+rows[1:]))
        self.assertIn("unknown",problems([dict(rows[0],slot="x")]+rows[1:]))

    def test_event_removal_and_relabel(self):
        for i in range(102):
            rows = sample()
            del rows[i]
            self.assertFalse(audit(rows))
        rows = sample()
        rows[2]["attempt"] = rows[0]["attempt"]
        self.assertFalse(audit(rows))
