import subprocess as sp,time,json,hashlib,concurrent.futures as cf,sys,os,uuid
from pathlib import Path
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def call(t):
 i,a,q,s=t
 p="No tools. Review synthetic specimen only. "+s+" Report one decisive defect with concrete witness or OK if compliant, HOLD if insufficient. One English line <=35 words." + (" Check boundaries, counterexamples and evidence alignment." if a in 'BD' and not q else "")+(" Independent QA." if q else "")
 start=time.monotonic()
 r=sp.run(['codex','exec','--ephemeral','--skip-git-repo-check','-s','read-only','-c','project_doc_max_bytes=0','--disable','shell_tool','--json',p],capture_output=True,text=True,timeout=100,stdin=sp.DEVNULL)
 events=[json.loads(x) for x in r.stdout.splitlines() if x.startswith('{')]
 items=[x['item'] for x in events if x['type']=='item.completed']
 assert len(items)==1 and items[0]['type']=='agent_message' and events[-1]['type']=='turn.completed',r.stderr[-150:]
 out=items[0]['text']
 rec=dict(case=i,arm=a,qa=q,run=sha(events[0]['thread_id']),attempt=uuid.uuid4().hex,prompt=sha(p),output=out,digest=sha(out),seconds=round(time.monotonic()-start,3),usage=events[-1]['usage'])
 Path(f'{i}-{a}-{q}.json').write_text(json.dumps(rec))
 return rec
if __name__=='__main__':
 cases=json.load(open('cases.json')) if len(sys.argv)>1 else [['P','Orders of up to 3 units allowed. accepts(n)=n<3. Required test n=2 passes.']]
 jobs=[(i,a,q,s) for j,(i,s) in enumerate(cases) for a in ('ABDC','BCAD','CDBA','DACB')[j%4] for q in range(1+(a in 'CD'))]
 with cf.ThreadPoolExecutor(6) as pool:
  for x in pool.map(call,jobs): print(x['case'],x['arm'],x['output'],flush=True)
