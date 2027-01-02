"""Recheck exact matches and cost counters without model access."""
import json
from pathlib import Path

def read(name):
    return json.loads(Path(name+'.json').read_text())

rows = read('frozen')
log = read('measurements')
data = {x['id']:x for x in log}
scores = read('scores')
assert len(log)==len(rows)==len(data)==len(set(x['session'] for x in log))==48
assert set(data)==set(scores)=={r[0] for r in rows}
for arm in 'ABCD':
    selected = [(data[uid],truth) for uid,i,g,_,truth in rows if arm==g]
    assert len(selected)==12
    for x,truth in selected:
        assert scores[x['id']]==(x['output']==truth)
    def total(k):
        return sum(x['usage'][k] for x,_ in selected)
    bad = [x for x,t in selected if len(x['output'])!=4 or
           any(a=='1' and b!='1' for a,b in zip(t,x['output']))]
    print(arm,sum(scores[x['id']] for x,_ in selected),len(bad),
          total('input_tokens'),total('cached_input_tokens'),
          total('input_tokens')-total('cached_input_tokens'),
          total('output_tokens'),round(sum(x['seconds'] for x,_ in selected),2))
