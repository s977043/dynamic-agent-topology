"""Offline #347. Trusted isolated runner supplies snapshots, never import submissions."""
import hashlib
import json
from preflight import grade
from itertools import product
import re


def _score(packet, tests):
    if set(packet) != {'id', 'case', 'outputs'}:
        raise ValueError('unexpected metadata')
    uid, case, outputs = packet['id'], packet['case'], packet['outputs']
    if not re.fullmatch('[a-f0-9]{32}', uid) or type(case) != int or not 1 <= case <= 12:
        raise ValueError('identity')
    if (not tests or type(outputs) is not list or len(outputs) != len(tests)
            or any(type(x) not in (list, tuple) or len(x) != 2 for x in outputs)):
        raise ValueError('incomplete')
    checks = [grade(before, after, expected, actual)
              for (before, expected), (after, actual) in zip(tests, outputs)]
    return uid, case, all(checks)


def reconcile(first, second, key):
    """Only after independent scores are locked. Key maps opaque ID to (case, arm)."""
    expected = set(product(range(1, 13), 'ABCD'))
    if (len(key) != 48 or set(key.values()) != expected
            or any(not re.fullmatch('[a-f0-9]{32}', u) or type(v[0]) != int
                   for u, v in key.items())):
        raise ValueError('allocation')
    results = []
    for rows in (first, second):
        table = {}
        for uid, case, passed in rows:
            if (uid not in key or type(case) != int or key[uid][0] != case
                    or key[uid] in table or type(passed) != bool):
                raise ValueError('invalid row')
            table[key[uid]] = passed
        if set(table) != expected:
            raise ValueError('missing')
        results.append(table)
    if results[0] != results[1]:
        raise ValueError('QA disagreement')
    table = results[0]
    return {arm: [table[i, arm] - table[i, 'A'] for i in range(1, 13)]
            for arm in 'BCD'}


def score(packet, raw):
    """Bind the case to the complete private calibration set."""
    if hashlib.sha256(raw).hexdigest() != (
            'b15c8bc098e0cf6628828b873f545ab4dd51bdef2ee38f0ca0be4d1408978989'):
        raise ValueError('wrong calibration set')
    case = packet['case']
    if type(case) != int or not 1 <= case <= 12:
        raise ValueError('case')
    return _score(packet, json.loads(raw)[case-1])
