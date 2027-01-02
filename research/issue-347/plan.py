"""#347 offline calibration. No model calls, run records or policy writes."""
from itertools import product
from pathlib import Path
import yaml

# Implement solve(x). Each pair is an input and expected output, for QA only.
TASKS = [
    ("Keep nonempty strings after stripping whitespace, preserving repeats.",
     [([" a ", " ", "a"], ["a", "a"]), ([], [])]),
    ("Count distinct nonempty casefolded strings. Do not strip.",
     [(["SS", "ß", "", " "], 2), ([], 0)]),
    ("Return the last non-None item or None.",
     [([1, 0, None], 0), ([], None)]),
    ("Approve only literal True, rejecting integer 1.",
     [(True, True), (1, False), (None, False)]),
    ("Release only nonempty lists of literal True values.",
     [([], False), ([True], True), ([True, 1], False)]),
    ("Return a copy dropping the exact key private, retaining all other keys.",
     [({"private": 2, "id": 0}, {"id": 0}), ({"Private": 3}, {"Private": 3})]),
    ("Merge unordered touching or overlapping closed integer intervals, sorted as lists.",
     [([[4, 5], [1, 3], [3, 4]], [[1, 5]]), ([[1, 1], [2, 3]], [[1, 1], [2, 3]])]),
    ("Return sorted nodes reachable from 0 including 0 given directed edge pairs.",
     [([[0, 2], [2, 0], [3, 4]], [0, 2]), ([], [0])]),
    ("Return sorted keys whose final value is positive from ordered key/value pairs.",
     [([['a', 2], ['b', 1], ['a', 0]], ['b']), ([], [])]),
    ("For ordered [event_id,delta] integer pairs apply only first occurrence per id. "
     "Return False if balance ever drops below zero starting at zero, else True.",
     [([[1, 2], [1, 2], [2, -3]], False), ([[1, -1], [2, 3]], False), ([], True)]),
    ("Return sorted users with final grant from [user,epoch,grant] rows. "
     "Highest epoch wins, deny wins ties. grant is boolean.",
     [([['a', 1, False], ['a', 1, True], ['b', 2, True], ['b', 1, False]], ['b']),
      ([['a', 1, True], ['a', 1, False]], [])]),
    ("Return True iff every prerequisite is defined and the dependency graph is acyclic. "
     "Input maps strings to lists of prerequisite strings.",
     [({'a': ['b']}, False), ({'a': ['a']}, False), ({'a': ['b'], 'b': []}, True)]),
]


def candidate(difficulty, risk, evidence):
    if difficulty not in ('low', 'high') or risk not in ('medium', 'high'):
        return 'HOLD'
    if evidence != 'fresh-independent':
        return 'HOLD'
    if risk == 'high':
        return 'T2'
    return 'T0' if difficulty == 'low' else 'T1'


def plan():
    root = Path(__file__).resolve().parents[2]
    rules = yaml.safe_load((root / 'policies/routing/R0_dynamic.yaml').read_text())['rules']
    for i, (difficulty, risk, rep) in enumerate(product(
            ('low', 'high'), ('medium', 'high'), range(3))):
        meta = dict(complexity=difficulty, ambiguity='low', risk=risk, existingEvidence='strong')
        current = next((r['topology'].split('-')[0] for r in rules
                        if meta.items() >= r['when'].items()), 'HOLD')
        proposed = candidate(difficulty, risk, 'fresh-independent')
        order = ('ABDC', 'BCAD', 'CDBA', 'DACB')[i % 4]
        yield i + 1, difficulty, risk, current, proposed, order


if __name__ == '__main__':
    rows = list(plan())
    assert len(rows) == len(TASKS) == len(set(t[0] for t in TASKS)) == 12
    assert [(r[3], r[4]) for r in rows] == [
        pair for pair in [('T0', 'T0'), ('T0', 'T2'), ('T1', 'T1'), ('T2', 'T2')]
        for _ in range(3)]
    for d, r, e in product(('low', 'high', None), ('medium', 'high', None),
                           ('unknown', 'stale', 'self', None, 'fresh-independent')):
        if None in (d, r) or e != 'fresh-independent':
            assert candidate(d, r, e) == 'HOLD'
    for row in rows:
        print(*row)
