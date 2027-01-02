import unittest
from bridge import measure, probe


def pair(n, ms, session="mock"):
    return [dict(session=session,type="token_count", info=dict(total_token_usage=dict(total_tokens=n))),
            dict(session=session,type="task_complete", duration_ms=ms)]


class Shadow(unittest.TestCase):
    def test_domains(self):
        for domain in ("review", "blog"):
            for arm in "ABCD":
                total, active, missing = probe(domain, arm, pair(100,1300)+pair(170,700))
                self.assertEqual((total,active),(170,2000))
                self.assertIn("model",missing)

    def test_reject(self):
        for events in [[],pair(1,1)[:1],pair(1,1)[::-1],pair(3,1)+pair(2,1),
                       pair(2,1)*2,pair(True,1),pair(1,0),pair(1,None)]:
            with self.assertRaises(ValueError):
                measure(events)

    def test_missing_and_mixed(self):
        events = pair(1,1)
        del events[0]["info"]
        for bad in [events,pair(1,1)+pair(2,1,"other")]:
            with self.assertRaises(ValueError):
                measure(bad)
