import json,glob,random,collections,hashlib
from pathlib import Path
h=lambda x:hashlib.sha256(x.encode()).hexdigest()
rows=[json.load(open(f)) for f in sorted(glob.glob('[VP]*-?-?.json'))]
cases=dict(json.load(open('cases.json')))
assert len(rows)==len({x['run'] for x in rows})==len({x['attempt'] for x in rows})==78
assert all(h(x['output'])==x['digest'] and x['seconds']>0 for x in rows)
pairs={(x['case'],x['arm'],x['qa']) for x in rows}
assert pairs=={(i,a,q) for i in [*cases,'P'] for a in 'ABCD' for q in range(1+(a in 'CD'))}
random.Random(454).shuffle(rows)
blind={}
for j,x in enumerate(rows):
 x['id']=str(j)
 if x['case']!='P':blind[str(j)]=[x['case'],x['output']]
Path('blind.json').write_text(json.dumps(blind))
Path('evidence.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
for a in 'ABCD':
 group=[x for x in rows if x['arm']==a and x['case']!='P']
 print(a,len(group),sum(x['usage']['input_tokens']+x['usage']['output_tokens'] for x in group),round(sum(x['seconds'] for x in group),2))
