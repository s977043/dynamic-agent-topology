"""Public calibration helpers. No trial execution, scoring policy or authorization.

grade compares independent before/after snapshots of acyclic JSON-like
Python values (string keys only). It cannot detect restored mutations.
validate checks the fixed #347 plan, never a run ledger or a host.
"""
from collections import Counter
from itertools import permutations


def same(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is list:
        return len(left) == len(right) and all(
            same(a, b) for a, b in zip(left, right))
    if type(left) is dict:
        return (all(type(k) is str for k in (*left, *right))
                and left.keys() == right.keys()
                and all(same(left[k], right[k]) for k in left))
    return type(left) in (str, int, bool, type(None)) and left == right


def grade(before, after, expected, actual):
    return same(before, after) and same(expected, actual)


def validate(rows):
    if len(rows) != 12:
        raise ValueError('expected 12 tasks')
    orders = []
    for i, (number, difficulty, risk, current, proposed, order) in enumerate(rows):
        group = i // 3
        expected = (('low', 'medium', 'T0', 'T0'),
                    ('low', 'high', 'T0', 'T2'),
                    ('high', 'medium', 'T1', 'T1'),
                    ('high', 'high', 'T2', 'T2'))[group]
        if (type(number) is not int or number != i + 1
                or (difficulty, risk, current, proposed) != expected
                or type(order) is not str or sorted(order) != list('ABCD')):
            raise ValueError(f'invalid task {i + 1}')
        orders.append(order)
    if any(Counter(col) != Counter('ABCD' * 3) for col in zip(*orders)):
        raise ValueError('position imbalance')
    pairs = Counter(pair for order in orders for pair in zip(order, order[1:]))
    if any(pairs[p] != 3 for p in permutations('ABCD', 2)):
        raise ValueError('carryover imbalance')
    if orders != ["ABDC", "BCAD", "CDBA", "DACB"] * 3:
        raise ValueError("assignment drift")
    return sum(map(len, orders))
