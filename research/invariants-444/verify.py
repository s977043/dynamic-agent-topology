import json
from pathlib import Path
from study import trial, execute, model, ROOT, changes

def read(name):
    return json.loads((ROOT/name).read_text())

assert not changes(read('index.json'))
rows = read('results.json')
scores = read('score1')
assert scores == read('score2') and len(scores) == len(rows) == 48
assert set(scores) == {r['id'] for r in rows}
normal = set(map(int,(ROOT/'normal').read_text().split()))
assert normal == {c for c in range(12) if all(
    execute(*divmod(c,3),x) == model(c//3,x) for x in range(16))}
for arm in 'ABCD':
    group = sorted((r for r in rows if r['arm']==arm),key=lambda r:r['case'])
    assert [r['case'] for r in group] == list(range(12))
    hits = set()
    for r in group:
        c = r['case']
        replay = trial(c,arm)
        assert all(r[k]==replay[k] for k in ('inputs','witness'))
        assert scores[r['id']] == int(r['witness'] is not None)
        if scores[r['id']]:
            hits.add(c)
    print(arm,sorted(hits-normal),sorted(hits & normal),
          sum(len(r['inputs']) for r in group),sum(r['cpu_ns'] for r in group))
