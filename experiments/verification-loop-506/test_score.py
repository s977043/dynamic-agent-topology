import unittest
from score import score, mcnemar

class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.plan = [(str(n), a, n < 8) for n in range(12) for a in 'ABCD']
        self.cap = dict(tokens=10, seconds=10, cost=10, cpu_seconds=10, rss_bytes=10)
        self.rows = [dict(case=c, arm=a, status='ok', flagged=d and a=='D',
                          usage=self.cap.copy()) for c,a,d in self.plan]

    def run_score(self):
        return score(self.plan,self.rows,self.cap)

    def test_paired(self):
        result = self.run_score()
        self.assertEqual(result['p_exact'], 2/256)
        self.assertEqual(mcnemar(0,0), 1)
        self.assertEqual(mcnemar(1,4), 12/32)
        self.assertTrue(result['complete'])

    def test_partial(self):
        self.rows.pop()
        self.rows[3].update(status='timeout', flagged=None)
        result = self.run_score()
        self.assertFalse(result['complete'])
        self.assertEqual(result['arms']['D']['miss_upper'],1)
        self.assertEqual(result['arms']['D']['fp_upper'],1)
        self.assertEqual(result['p_exact'], 2/128)
        self.assertEqual(result['sensitivity']['n'], 7)
        self.assertAlmostEqual(result['arms']['A']['ci95'][0], .025**(1/8))

    def test_plan(self):
        self.plan[-1]=self.plan[0]
        with self.assertRaises(ValueError): self.run_score()

    def test_invalid(self):
        for patch in [dict(usage=dict(self.cap,tokens=v)) for v in (-1,True,float('nan'),11)] + [
            dict(case='alien'),dict(arm='B'),dict(flagged=1),dict(usage={}),dict(status='skip')]:
            self.setUp()
            self.rows[0].update(patch)
            with self.assertRaises(ValueError): self.run_score()

    def test_incomplete_budget(self):
        with self.assertRaises(ValueError):
            score(self.plan, [], {'tokens':10})
