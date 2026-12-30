"""Synthetic calibration only, no real trial IDs or model calls."""
import unittest

from host_probe import summarize
from plan import plan
from preflight import validate


def snapshot(thread, **changes):
    total = dict(inputTokens=10, outputTokens=5, cachedInputTokens=0,
                 reasoningOutputTokens=2, totalTokens=15, cacheWriteInputTokens=0)
    total.update(changes)
    return dict(method='thread/tokenUsage/updated',
                params=dict(threadId=thread, turnId='turn', tokenUsage=dict(total=total)))


def end(thread, status='completed'):
    return dict(method='turn/completed',
                params=dict(threadId=thread, turn=dict(id='turn', status=status)))


class HostTests(unittest.TestCase):
    def test_mapping(self):
        rows = list(plan())
        self.assertEqual(validate(rows), 48)
        keys = [(f'F1-{i-1:02}-{a}-1', 1, 'worker')
                for i, *_, order in rows for a in order]
        keys.extend([(keys[0][0], 2, 'worker'), (keys[0][0], 2, 'reviewer')])
        assigned = {k: (str(i), 'turn') for i, k in enumerate(keys)}
        observations = summarize(assigned, [e for i in reversed(range(50))
                                             for e in (snapshot(str(i)), end(str(i)))])
        self.assertEqual(set(observations), set(keys))
        self.assertEqual(sum(v['totalTokens'] for v in observations.values()), 750)
        self.assertTrue(all(v['cost'] is None for v in observations.values()))

    def test_refuse(self):
        key = ('F1-00-A-1', 1, 'worker')
        assignments = {key: ('t', 'turn')}
        for status in ('failed', 'interrupted'):
            result = summarize(assignments, [snapshot('t'), end('t', status)])
            self.assertEqual(result[key]['status'], status)
        for events in [[], [snapshot('t')], [end('t')], [snapshot('t'), end('x')],
                       [snapshot('x'), end('x')], [snapshot('t')]*2 + [end('t')],
                       [snapshot('t', cachedInputTokens=1), end('t')],
                       [snapshot('t', cacheWriteInputTokens=1), end('t')],
                       [snapshot('t', reasoningOutputTokens=6), end('t')],
                       [snapshot('t', outputTokens=-1), end('t')],
                       [snapshot('t', cachedInputTokens=False), end('t')],
                       [snapshot('t', totalTokens=17), end('t')]]:
            with self.assertRaises(ValueError):
                summarize(assignments, events)
        with self.assertRaises(ValueError):
            summarize({key: ('t', 'turn'), (key[0], 2, 'worker'): ('t', 'next')}, [])
