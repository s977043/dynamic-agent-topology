"""Standalone offline tests. All socket creation and DNS are prohibited during the suite."""
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pilot as p
import evaluate as e


def response(findings=None, **extra):
    return {'model':p.MODEL,'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'findings':findings or []}), 'reasoning':'NEVER_SAVE_REASONING'}}],**extra}


def finding():
    return dict(file='src/module.py',line=2,severity='high',issue='contract violation',evidence='line two',impact='wrong output')


class Offline(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'ledger.sqlite'

    def run_fake(self,events=None,cap=18,split='train'):
        transport=p.FakeTransport(events)
        data=p.run(self.path,split,339,cap,transport)
        return data,transport

    def test_oracles_and_manifest(self):
        self.assertEqual(len(p.validate_oracles()),15)
        cs=p.cases();self.assertEqual(sum(c['split']=='train' for c in cs),3)
        self.assertEqual(sum(c['split']=='test' and c['defectCount']>0 for c in cs),8)
        self.assertEqual(sum(c['split']=='test' and c['defectCount']==0 for c in cs),4)
        self.assertEqual(len({c['inputHash'] for c in cs}),15)
        rows=p.load(p.ROOT/'rr-inventory.json')
        self.assertEqual(len(rows),17);self.assertEqual(len({r['sourceHash'] for r in rows}),16)
        self.assertEqual(rows[9]['sourceHash'],rows[11]['sourceHash'])

    def test_matrix_and_isolation(self):
        m=p.matrix('test',339);self.assertEqual(m,p.matrix('test',339));self.assertEqual(len(m),36)
        self.assertEqual(sum(b['order'][1]=='B' for b in m),18)
        self.assertNotEqual(m,p.matrix('test',340))
        primary={'findings':[finding()]}
        for b in m:
            a=p.request(b['caseId'],'A');br=p.request(b['caseId'],'B',primary);cr=p.request(b['caseId'],'C',primary)
            self.assertEqual(br['messages'][1],cr['messages'][1])
            self.assertEqual(br['messages'][0]['content'].split('\n\n')[0],cr['messages'][0]['content'].split('\n\n')[0])
            self.assertEqual({k:v for k,v in br.items() if k!='messages'},{k:v for k,v in cr.items() if k!='messages'})
            user=json.loads(br['messages'][1]['content']);self.assertEqual(set(user),{'input','primary'})
            self.assertEqual(user['primary'],primary)
            self.assertEqual(set(user['input']),{'specification','files','diff'})
            self.assertNotIn('oracle',a['messages'][1]['content'])
            self.assertNotIn('-D1',a['messages'][1]['content'])
            self.assertNotIn(b['caseId'],a['messages'][1]['content'])

    def test_success_empty_and_no_replay(self):
        data,t=self.run_fake();self.assertEqual(len(t.requests),18)
        self.assertTrue(all(r['state']=='ok' and r['result']=={'findings':[]} for r in data['calls']))
        again,t2=self.run_fake();self.assertEqual(t2.requests,[])
        for i in range(0,18,3):self.assertEqual(t.requests[i+1]['messages'][1],t.requests[i+2]['messages'][1])
        out=e.summarize(data,{})
        self.assertEqual(out['verdict'],'INCONCLUSIVE')
        self.assertIsNone(out['allPlanned']['A']['knownPrecision'])
        self.assertEqual(out['physicalAttempts'],18)
        self.assertEqual(out['logicalCost']['B']['missingLogicalUsage'],6)

    def test_invalid_and_upstream_failure(self):
        for mutation in ('json','length','file','line','boolean','severity','empty','extra'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as td:
                r=response([finding()])
                if mutation=='json':r['choices'][0]['message']['content']='{'
                elif mutation=='length':r['choices'][0]['finish_reason']='length'
                else:
                    f=finding()
                    if mutation=='file':f['file']='../oracle.json'
                    if mutation=='line':f['line']=999
                    if mutation=='boolean':f['line']=True
                    if mutation=='severity':f['severity']='blocker'
                    if mutation=='empty':f['issue']=' '
                    if mutation=='extra':f['answer']='secret'
                    r=response([f])
                data=p.run(Path(td)/'l.sqlite','train',339,18,p.FakeTransport([r]))
                first=p.matrix('train',339)[0]['block']
                state={x['id']:x['state'] for x in data['calls']}
                self.assertEqual(state[first+':A'],'format-failure')
                self.assertEqual(state[first+':B'],'upstream-failure');self.assertEqual(state[first+':C'],'upstream-failure')
                self.assertEqual(e.summarize(data,{})['allPlanned']['A']['failures'],1)

    def test_http_failures_and_timeout(self):
        for event in (401,403,301,400,429,500,503,TimeoutError('SECRET_NOT_LOGGED')):
            with self.subTest(event=type(event).__name__),tempfile.TemporaryDirectory() as td:
                path=Path(td)/'l.sqlite';transport=p.FakeTransport([event])
                if event in (429,500,503):
                    data=p.run(path,'train',339,18,transport)
                    state={r['id']:r['state'] for r in data['calls']}
                    self.assertIn('http-429' if event==429 else 'http-5xx',state.values())
                    self.assertEqual(len(transport.requests),16)
                else:
                    with self.assertRaises(p.Stop):p.run(path,'train',339,18,transport)
                    with self.assertRaises(p.Stop):p.run(path,'train',339,18,p.FakeTransport())
                    self.assertEqual(len(transport.requests),1)
                self.assertNotIn(b'SECRET_NOT_LOGGED',path.read_bytes())

    def test_budget_reserved_before_send_and_resume(self):
        original=p.FakeTransport.send
        observed=[]
        def inspect(t,payload):
            with sqlite3.connect(self.path) as db:
                observed.append(db.execute("SELECT COUNT(*) FROM calls WHERE state='in-flight'").fetchone()[0])
            return original(t,payload)
        t=p.FakeTransport()
        with patch.object(p.FakeTransport,'send',inspect):
            with self.assertRaises(p.Stop):p.run(self.path,'train',339,2,t)
        self.assertEqual(observed,[1,1]);self.assertEqual(len(t.requests),2)
        t2=p.FakeTransport()
        with self.assertRaises(p.Stop):p.run(self.path,'train',339,2,t2)
        self.assertEqual(t2.requests,[])
        with self.assertRaises(p.Stop):p.run(self.path,'train',339,18,t2)
        self.assertEqual(t2.requests,[])
        for cap in (-1,201,True):
            with self.assertRaises(p.Stop):p.run(self.path,'train',339,cap,t2)

    def test_crash_unknown_and_concurrency(self):
        with patch.object(p.FakeTransport,'send',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):self.run_fake()
        with self.assertRaises(p.Stop):self.run_fake()
        with p.session(self.path):
            with self.assertRaises(p.Stop):
                with p.session(self.path):pass

    def test_inflight_recovery(self):
        self.run_fake()
        with sqlite3.connect(self.path) as db:db.execute("UPDATE calls SET state='in-flight',result=NULL,usage=NULL WHERE id=(SELECT MIN(id) FROM calls WHERE state='ok')")
        with self.assertRaises(p.Stop):self.run_fake()
        self.assertIn('unknown',{r['state'] for r in p.snapshot(self.path)['calls']})

    def test_corrupt_database(self):
        self.path.write_bytes(b'not a database')
        with self.assertRaises(p.Stop):self.run_fake()
        self.assertEqual(self.path.read_bytes(),b'not a database')

    def test_freeze_start_and_resume(self):
        root=Path(self.tmp.name)/'copy';shutil.copytree(p.ROOT,root,ignore=shutil.ignore_patterns('__pycache__'))
        (root/'prompts/primary.txt').write_text('changed')
        with self.assertRaises(p.Stop):p.run(self.path,'train',339,18,p.FakeTransport(),root)
        self.assertFalse(self.path.exists())
        self.run_fake()
        with self.assertRaises(p.Stop):p.run(self.path,'train',339,18,p.FakeTransport(),root)

    def test_secret_allowlist_and_model_stop(self):
        data,t=self.run_fake([response(usage={'total_tokens':3,'prompt_tokens':1,'completion_tokens':2,'private':'DO_NOT_SAVE'},headers={'Authorization':'DO_NOT_SAVE'})])
        contents=self.path.read_bytes()
        for secret in (b'DO_NOT_SAVE',b'NEVER_SAVE_REASONING',b'Authorization'):self.assertNotIn(secret,contents)
        self.assertIn(3,[r['usage']['total_tokens'] for r in data['calls'] if r['usage']])
        for text in ('Authorization: EXAMPLE','Bearer EXAMPLE','reasoning: EXAMPLE'):
            f=finding();f['issue']=text
            with self.assertRaises(p.Stop):p.parse_response(response([f]),p.read_input('Q01'))
        r=response();r['model']='other'
        with self.assertRaises(p.Stop):p.parse_response(r,p.read_input('Q01'))
        with self.assertRaises(p.Stop):p.run(self.path,'train',339,18,object())

    def test_scorer_duplicates_unknown_na(self):
        oracle=[{'defectId':'d','severity':'high'}]
        g=e.grade([finding()]*4,oracle,[{'findingIndex':0,'label':'tp','defectId':'d','reason':'match'},
            {'findingIndex':1,'label':'tp','defectId':'d','reason':'duplicate'},
            {'findingIndex':2,'label':'additional','reason':'independently reproduced'}])
        self.assertEqual((g['tp'],g['fp'],g['duplicates'],g['additional'],g['pending']),(1,1,1,1,1))
        for j in ([{'findingIndex':0,'label':'tp','defectId':'unknown','reason':'no'}],
                  [{'findingIndex':2,'label':'fp','reason':'no'}]):
            with self.assertRaises(p.Stop):e.grade([finding()],oracle,j)
        data,_=self.run_fake();materials,key=e.blind(data)
        self.assertEqual(len(materials),18);self.assertEqual(len(set(key['mapping'].values())),18)
        self.assertNotIn('arm',p.encode(materials));self.assertNotIn('-r1',p.encode(materials))
        out=e.summarize(data,{})
        self.assertEqual(out['pairedBlocks'],6)
        self.assertEqual(out['allPlanned']['A']['knownRecall'],0)
        clean=e.metrics([dict(state='ok',**e.grade([],[],[]))])
        self.assertIsNone(clean['knownRecall']);self.assertIsNone(clean['knownPrecision']);self.assertEqual(clean['cleanFalsePositiveRate'],0)
        broken=dict(data);broken['calls']=data['calls'][:-1]
        with self.assertRaises(p.Stop):e.summarize(broken,{})

    def test_test_matrix_end_to_end(self):
        data,t=self.run_fake(cap=108,split='test')
        self.assertEqual(len(data['calls']),108);self.assertEqual(len(t.requests),108)
        self.assertEqual(e.summarize(data,{})['pairedBlocks'],36)

    def test_cumulative_budget_across_stages(self):
        train=p.run(self.path,'train',339,126,p.FakeTransport())
        self.assertEqual(train['meta']['cumulativeAttempts'],18)
        test=p.run(self.path,'test',339,126,p.FakeTransport())
        self.assertEqual(test['meta']['cumulativeAttempts'],126)
        t=p.FakeTransport()
        p.run(self.path,'train',339,126,t)
        self.assertEqual(t.requests,[])
        other=Path(self.tmp.name)/'limited.sqlite'
        p.run(other,'train',339,20,p.FakeTransport())
        t=p.FakeTransport()
        with self.assertRaises(p.Stop):p.run(other,'test',339,20,t)
        self.assertEqual(len(t.requests),2)
        self.assertEqual(p.snapshot(other,'test')['meta']['cumulativeAttempts'],20)

    def test_corrupt_result_refuses_resume(self):
        self.run_fake()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE calls SET result='{}' WHERE state='ok'")
        with self.assertRaises(p.Stop):self.run_fake()

    def test_scoring_freeze_bound_to_execution(self):
        data,_=self.run_fake()
        for name in ('oracle/Q13.json','cases/Q13.json','prompts/common.txt','scripts/evaluate.py'):
            with self.subTest(name=name),tempfile.TemporaryDirectory() as td:
                root=Path(td)/'candidate';shutil.copytree(p.ROOT,root,ignore=shutil.ignore_patterns('__pycache__'))
                with (root/name).open('a') as f:f.write(' ')
                for scorer in (lambda:e.blind(data,root=root),lambda:e.summarize(data,{},root=root)):
                    with self.assertRaises(p.Stop):scorer()
                # A legitimately rehashed new candidate still cannot score an older execution implicitly.
                (root/'freeze.json').write_text(json.dumps(p.freeze(root)))
                with self.assertRaises(p.Stop):e.summarize(data,{},root=root)

    def test_observed_usage_survives_failed_output(self):
        for kind in ('truncated','json','location','model'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
                path=Path(td)/'l.sqlite'
                r=response(usage={'prompt_tokens':20,'completion_tokens':40,'total_tokens':60})
                if kind=='truncated':r['choices'][0]['finish_reason']='length'
                elif kind=='json':r['choices'][0]['message']['content']='{'
                elif kind=='location':
                    f=finding();f['line']=999;r['choices'][0]['message']['content']=json.dumps({'findings':[f]})
                else:r['model']='other'
                try:p.run(path,'train',339,18,p.FakeTransport([r]))
                except p.Stop:
                    if kind!='model':raise
                data=p.snapshot(path)
                first=p.matrix('train',339)[0]['block']+':A'
                row=next(x for x in data['calls'] if x['id']==first)
                self.assertEqual(row['usage']['total_tokens'],60)
                self.assertEqual(row['audit']['httpStatus'],200)
                self.assertIsNotNone(row['audit']['failureReason'])
                self.assertIsNotNone(row['audit']['startedAt']);self.assertIsNotNone(row['audit']['endedAt'])
                out=e.summarize(data,{})
                self.assertEqual(out['physicalKnownTokens'],60)
                for a in 'ABC':self.assertEqual(out['logicalCost'][a]['knownLogicalTokens'],60)

    def test_blind_key_bound_to_snapshot(self):
        data,_=self.run_fake();materials,key=e.blind(data)
        self.assertEqual(key['snapshotHash'],e.identity(data))
        changed=json.loads(json.dumps(data));changed['calls'][0]['seconds']=999
        self.assertNotEqual(key['snapshotHash'],e.identity(changed))

    def test_case_order_counterbalance(self):
        blocks=p.matrix('test',339)
        for cid in {b['caseId'] for b in blocks}:
            self.assertIn(sum(b['order'][1]=='B' for b in blocks if b['caseId']==cid),(1,2))
        self.assertTrue(all(blocks[i]['order'][1] != blocks[i+1]['order'][1] for i in range(35)))

    def test_decision_worksheet_case_weighting_and_cost_ratios(self):
        rows=[]
        for cid,known,a_tp in [('one',1,0),('three',3,2)]:
            for rep in range(3):
                for arm in 'ABC':
                    tp=a_tp if arm=='A' else known
                    g=dict(tp=tp,fp=0,fn=known-tp,known=known,serious=known,seriousTP=tp,
                           duplicates=0,pending=0,additional=0)
                    rows.append(dict(**g,caseId=cid,block=f'{cid}-r{rep}',arm=arm,state='ok',
                                     logicalTokens=10 if arm=='A' else 20,logicalSeconds=1 if arm=='A' else 2))
        w=e.decision_worksheet(rows,'test')
        self.assertAlmostEqual(w['caseMeanKnownRecall']['A'],1/3)
        self.assertAlmostEqual(w['comparisons']['A->C']['caseMeanKnownRecallDifference'],2/3)
        self.assertEqual(w['medianCaseCostRatios']['C/A']['logicalTokens']['median'],2)
        self.assertEqual(w['medianCaseCostRatios']['C/B']['logicalSeconds']['median'],1)
        self.assertFalse(w['automaticAdoption'])
        rows[0]['logicalTokens']=None
        self.assertIsNone(e.decision_worksheet(rows,'test')['medianCaseCostRatios']['C/A']['logicalTokens']['median'])
        self.assertEqual(e.decision_worksheet(rows,'train')['status'],'NOT_APPLICABLE_TO_TRAIN')

    def test_cli_end_to_end(self):
        # subprocess remains offline by code structure; socket patch covers this process.
        env={k:v for k,v in os.environ.items() if k not in ('SAKURA_AI_TOKEN','OPENAI_API_KEY')}
        env['PYTHONDONTWRITEBYTECODE']='1'
        for command in ([sys.executable,str(p.ROOT/'scripts/pilot.py'),'run-offline','--split','train','--cap','18','--ledger',str(self.path)],
                        [sys.executable,str(p.ROOT/'scripts/evaluate.py'),'summarize','--ledger',str(self.path)]):
            r=subprocess.run(command,capture_output=True,text=True,env=env)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn('SYNTHETIC_OFFLINE',r.stdout)


if __name__=='__main__':
    original_socket=socket.socket
    class LocalSocket(original_socket):
        def __init__(self,family=socket.AF_INET,*args,**kwargs):
            if family != socket.AF_UNIX: raise AssertionError('network forbidden')
            super().__init__(family,*args,**kwargs)
    with patch.object(socket,'socket',LocalSocket),patch.object(socket,'getaddrinfo',side_effect=AssertionError('DNS forbidden')):
        unittest.main()
