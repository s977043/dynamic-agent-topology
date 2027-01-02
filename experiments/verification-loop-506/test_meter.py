import unittest
from meter import usage, totals


class MeterTest(unittest.TestCase):
    def setUp(self):
        self.events = [{"type":"turn.started"}, {"type":"turn.completed", "usage":{
            "input_tokens":80,"output_tokens":20,"cached_input_tokens":40,
            "reasoning_output_tokens":10}}]

    def test_no_double_count_or_cost_inference(self):
        self.assertEqual(usage(self.events), 100)
        self.assertIsNone(totals({"host":self.events}, {"host"}, {})["cost"])

    def test_missing_or_replayed(self):
        for events in ([], self.events[:1], self.events*2, self.events[::-1]):
            with self.assertRaises(ValueError):
                usage(events)

    def test_invalid(self):
        for x in (True, -1, 81):
            self.events[1]["usage"]["cached_input_tokens"] = x
            with self.assertRaises(ValueError):
                usage(self.events)

    def test_roles(self):
        roles = {"host","qa"}
        with self.assertRaises(ValueError):
            totals({"host":self.events}, roles, {})
        self.assertEqual(totals(dict.fromkeys(roles,self.events), roles,
                                {"host":0,"qa":5}), {"tokens":200,"cost":5})

    def test_duplicate_and_unrecognized(self):
        with self.assertRaises(ValueError):
            totals({"x":self.events}, ["x","x"], {})
        self.events[1]["usage"]["cache_creation_input_tokens"] = 40
        with self.assertRaises(ValueError):
            usage(self.events)
