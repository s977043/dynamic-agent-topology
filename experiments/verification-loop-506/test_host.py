import unittest
if __package__:
    from .host import context, Trial, native_usage
else:
    from host import context, Trial, native_usage


class HostTest(unittest.TestCase):
    def setUp(self):
        self.ctx = context("model","high","instructions",["read"],"fixture")
        self.cap = dict(tokens=100, seconds=20, cpu_seconds=10, rss_bytes=1000)
        self.run = Trial("t1", self.ctx, self.cap)

    def reserve(self, role="a", **changes):
        self.run.reserve(role, self.ctx, dict(self.cap, **changes))

    def test_budget(self):
        self.reserve(tokens=60)
        with self.assertRaises(ValueError):
            self.reserve("b", tokens=41, seconds=1, cpu_seconds=1, rss_bytes=1)
        with self.assertRaises(ValueError):
            self.reserve("a")

    def test_context(self):
        with self.assertRaises(ValueError):
            self.run.reserve("a",context("model","high","other",["read"],"fixture"), self.cap)

    def test_receipt(self):
        self.reserve()
        self.assertIsNone(self.run.summary()["cost"])
        with self.assertRaises(ValueError):
            self.run.record("t1","a",self.cap,1)
        with self.assertRaises(ValueError):
            self.run.record("t1","a",self.cap,0)
        self.assertIsNone(self.run.summary()["cost"])

    def test_valid(self):
        self.reserve()
        self.run.record("t1","a",self.cap,0)
        self.assertEqual(self.run.summary()["cost"],0)
        with self.assertRaises(ValueError):
            self.run.record("t1","a",self.cap,0)

    def test_thread(self):
        row = {"threadId":"x", "estimatedUsageUsdMicros":5}
        response = {"threadUsage":row}
        self.assertIsNone(native_usage(response,"x"))
        row["nativeUsageUsdMicros"] = 7
        self.assertEqual(native_usage(response,"x"),7)
        with self.assertRaises(ValueError):
            native_usage(response,"y")

    def test_hold(self):
        for trial, amount in [("t2",100), ("t1",101)]:
            self.setUp()
            self.reserve()
            with self.assertRaises(ValueError):
                self.run.record(trial,"a",dict(self.cap,tokens=amount),0)
            self.assertTrue(self.run.summary()["held"])
            with self.assertRaises(ValueError):
                self.run.record("t1","a",self.cap,0)
