"""Offline-only HTTP and authorization tests. All credentials and grants below are fabricated QA data."""
import copy
import datetime as dt
import http.client
import json
import contextlib
import io
from pathlib import Path
import shutil
import socket
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch,MagicMock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pilot as p
import live as l
import evaluate as e

HEAD='1'*40
NOW=dt.datetime(2026,12,1,1,tzinfo=dt.timezone.utc)


def reply(findings=None):
    return {'model':p.MODEL,'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'findings':findings or []}),'reasoning':'DROP_INTERNAL_TEXT'}}],
            'usage':{'prompt_tokens':1,'completion_tokens':2,'total_tokens':3}}


class PreparedLive(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name).resolve()/'execution.sqlite'
        clock=patch.object(l,'utc_now',lambda:(NOW-dt.timedelta(minutes=1)).isoformat());clock.start();self.addCleanup(clock.stop)
        self.grant=l.template(self.path,339,HEAD)
        self.grant.update(approvalRef='QA-G3',operator='QA_ONLY',environment='QA_FAKE',executionId='QA_EXECUTION',
            independentReviewRef='QA_ONLY_REVIEW',caseAcceptanceRef='QA_ONLY_CASES',ciPassed=True,remainingRequests=200,
            quotaReliable=True,quotaEvidenceRef='QA_ONLY_QUOTA',freePlanConfirmed=True,billingConditionsKnown=True,
            expectedCostJPY=0,quotaCheckedAt=NOW.isoformat(),approvedAt=NOW.isoformat(),validUntil=(NOW+dt.timedelta(minutes=50)).isoformat())

    def run_fake(self,stage='preflight',events=None,approval=None):
        transport=p.FakeTransport([reply() for _ in range(6)] if events is None and stage=='preflight' else events)
        result=l.run_gated(approval or self.grant,stage,self.path,339,HEAD,transport,now=NOW)
        return result,transport

    def test_default_template_denies_without_credential_access(self):
        self.assertIsNone(l.template(self.path,339,HEAD)['remainingRequests'])
        with self.assertRaises(p.Stop):l.validate_approval(l.template(self.path,339,HEAD),'preflight',self.path,339,HEAD,NOW)
        self.assertFalse(self.path.exists())
        self.assertEqual(l.validate_approval(self.grant,'preflight',self.path,339,HEAD,NOW)['parameters'],p.PARAMS)

    def test_invalid_grants_before_reservation(self):
        variants={'quotaReliable':False,'ciPassed':False,'freePlanConfirmed':False,'billingConditionsKnown':False,
            'publicSyntheticDataOnly':False,'expectedCostJPY':1,'reviewedHead':'2'*40,'planHash':'bad',
            'remainingRequests':None,'maxTotalAttempts':201,'validUntil':NOW.isoformat(),
            'quotaCheckedAt':(NOW-dt.timedelta(hours=2)).isoformat(),'operator':'','caseAcceptanceRef':None,
            'ledgerPath':'/tmp/unapproved.sqlite','allowedStages':['test']}
        for k,v in variants.items():
            with self.subTest(k=k):
                a=copy.deepcopy(self.grant);a[k]=v
                t=p.FakeTransport()
                with self.assertRaises(p.Stop):l.run_gated(a,'preflight',self.path,339,HEAD,t,now=NOW)
                self.assertEqual(t.requests,[]);self.assertFalse(self.path.exists())
        for stage in ('test',):
            with self.assertRaises(p.Stop):self.run_fake(stage)

    def test_g3_preflight_train_single_budget_and_no_replay(self):
        pref,t=self.run_fake();self.assertEqual(len(t.requests),6)
        for payload in t.requests:
            serialized=p.encode(payload)
            self.assertNotIn('oracle',serialized);self.assertNotIn('-D1',serialized)
            self.assertNotIn('quantity(value)',serialized)
        train,t=self.run_fake('train');self.assertEqual(len(t.requests),18)
        self.assertEqual(train['cumulativeAttempts'],24)
        self.assertEqual(train['mode'],'SYNTHETIC_GATED_OFFLINE')
        _,t=self.run_fake('preflight');self.assertEqual(t.requests,[])
        _,t=self.run_fake('train');self.assertEqual(t.requests,[])
        self.assertEqual(p.snapshot(self.path)['meta']['cumulativeAttempts'],24)

    def g5(self):
        a=copy.deepcopy(self.grant)
        a.update(gate='G5',approvalRef='QA-G5',g3ApprovalRef='QA-G3',allowedStages=['test'],stageLimits={'test':108},
                 maxTotalAttempts=132,attemptsAtQuotaCheck=24,remainingRequests=176,
                 trainReviewRef='QA_TRAIN_REVIEW',burdenRuleRef='QA_BURDEN')
        return a

    def test_g5_separate_approval_and_132_cumulative(self):
        self.run_fake();self.run_fake('train');a=self.g5()
        out,t=self.run_fake('test',approval=a)
        self.assertEqual(len(t.requests),108);self.assertEqual(out['cumulativeAttempts'],132)
        self.assertEqual(out['attemptsByStage'],{'preflight':6,'train':18,'test':108})
        for i in range(0,108,3):self.assertEqual(t.requests[i+1]['messages'][1],t.requests[i+2]['messages'][1])
        data=p.snapshot(self.path,'test');self.assertEqual(e.summarize(data,{})['cumulativeAttempts'],132)
        _,t=self.run_fake('test',approval=a);self.assertEqual(t.requests,[])

    def test_test_requires_preflight_train_and_g3_reference(self):
        a=self.g5()
        with self.assertRaises(p.Stop):self.run_fake('test',approval=a)
        # Failed initialization is preserved and no model send occurred; use another fresh QA workspace.
        self.path=Path(self.tmp.name).resolve()/'second.sqlite';self.grant['ledgerPath']=str(self.path)
        self.run_fake()
        a=self.g5();a['attemptsAtQuotaCheck']=6
        with self.assertRaises(p.Stop):self.run_fake('test',approval=a)
        self.run_fake('train');a=self.g5();a['g3ApprovalRef']='UNKNOWN'
        with self.assertRaises(p.Stop):self.run_fake('test',approval=a)

    def test_superseded_quota_attestation_cannot_reserve(self):
        self.run_fake()
        newer=copy.deepcopy(self.grant);newer.update(approvalRef='QA-G3-NEWER',attemptsAtQuotaCheck=6,remainingRequests=1)
        with self.assertRaises(p.Stop):self.run_fake('train',events=[reply() for _ in range(18)],approval=newer)
        t=p.FakeTransport([reply() for _ in range(18)])
        with self.assertRaises(p.Stop):l.run_gated(self.grant,'train',self.path,339,HEAD,t,now=NOW)
        self.assertEqual(t.requests,[])
        self.assertEqual(p.snapshot(self.path)['meta']['cumulativeAttempts'],7)

    def test_g5_must_follow_the_g3_that_completed_train(self):
        for variant in ('early','other','quota','corrupt-json','corrupt-key'):
            with self.subTest(variant=variant):
                self.path=Path(self.tmp.name).resolve()/(variant+'.sqlite');self.grant['ledgerPath']=str(self.path)
                self.run_fake();self.run_fake('train')
                a=self.g5();a['ledgerPath']=str(self.path)
                if variant=='early':
                    a['approvedAt']=(NOW-dt.timedelta(minutes=2)).isoformat();a['quotaCheckedAt']=a['approvedAt']
                elif variant=='quota':
                    a['quotaCheckedAt']=(NOW-dt.timedelta(minutes=1)).isoformat()
                elif variant.startswith('corrupt'):
                    audit='{' if variant=='corrupt-json' else '{}'
                    with sqlite3.connect(self.path) as db:
                        db.execute("UPDATE calls SET audit=? WHERE id=(SELECT id FROM calls WHERE id LIKE 'Q13-%' AND state='ok' LIMIT 1)",(audit,))
                else:
                    renewed=copy.deepcopy(self.grant);renewed.update(approvalRef='QA-G3-OTHER',attemptsAtQuotaCheck=24)
                    l.run_gated(renewed,'train',self.path,339,HEAD,p.FakeTransport(),now=NOW)
                    a['g3ApprovalRef']='QA-G3-OTHER'
                t=p.FakeTransport()
                with self.assertRaises(p.Stop):l.run_gated(a,'test',self.path,339,HEAD,t,now=NOW)
                self.assertEqual(t.requests,[])

    def test_marker_rejects_replaced_empty_ledger(self):
        self.run_fake()
        for suffix in ('','-wal','-shm','-journal'):
            Path(str(self.path)+suffix).unlink(missing_ok=True)
        self.path.write_bytes(b'')
        t=p.FakeTransport([reply() for _ in range(6)])
        with self.assertRaises(p.Stop):l.run_gated(self.grant,'preflight',self.path,339,HEAD,t,now=NOW)
        self.assertEqual(t.requests,[])

    def test_quota_and_cumulative_caps_before_send(self):
        self.grant['maxTotalAttempts']=2
        t=p.FakeTransport([reply() for _ in range(6)])
        with self.assertRaises(p.Stop):l.run_gated(self.grant,'preflight',self.path,339,HEAD,t,now=NOW)
        self.assertEqual(len(t.requests),2)
        t=p.FakeTransport()
        with self.assertRaises(p.Stop):l.run_gated(self.grant,'preflight',self.path,339,HEAD,t,now=NOW)
        self.assertEqual(t.requests,[])
        with tempfile.TemporaryDirectory() as td:
            path=Path(td).resolve()/'quota.sqlite';a=copy.deepcopy(self.grant);a.update(ledgerPath=str(path),remainingRequests=1,maxTotalAttempts=24)
            t=p.FakeTransport([reply() for _ in range(6)])
            with self.assertRaises(p.Stop):l.run_gated(a,'preflight',path,339,HEAD,t,now=NOW)
            self.assertEqual(len(t.requests),1)

    def test_reservation_committed_before_send(self):
        original=p.FakeTransport.send;seen=[]
        def checked(transport,payload):
            with sqlite3.connect(self.path) as db:
                seen.append(db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0])
                self.assertEqual(db.execute("SELECT COUNT(*) FROM preflight WHERE state='in-flight'").fetchone()[0],1)
            return original(transport,payload)
        with patch.object(p.FakeTransport,'send',checked):self.run_fake()
        self.assertEqual(seen,list(range(1,7)))

    def test_failure_unknown_and_stop_no_replay(self):
        for event in (401,403,302,429,503,TimeoutError('NEVER_SAVE_ERROR')):
            with self.subTest(event=type(event).__name__),tempfile.TemporaryDirectory() as td:
                path=Path(td).resolve()/'e.sqlite';a=copy.deepcopy(self.grant);a['ledgerPath']=str(path);t=p.FakeTransport([event])
                with self.assertRaises(p.Stop):l.run_gated(a,'preflight',path,339,HEAD,t,now=NOW)
                self.assertEqual(len(t.requests),1)
                again=p.FakeTransport()
                with self.assertRaises(p.Stop):l.run_gated(a,'preflight',path,339,HEAD,again,now=NOW)
                self.assertEqual(again.requests,[])
                self.assertNotIn(b'NEVER_SAVE_ERROR',path.read_bytes())

    def test_a_failure_preserves_usage_and_upstream(self):
        self.run_fake()
        r=reply();r['choices'][0]['finish_reason']='length'
        out,t=self.run_fake('train',events=[r])
        data=p.snapshot(self.path)
        first=p.matrix('train',339)[0]['block']
        states={r['id']:r['state'] for r in data['calls']}
        self.assertEqual(states[first+':A'],'format-failure')
        self.assertEqual(states[first+':B'],'upstream-failure');self.assertEqual(states[first+':C'],'upstream-failure')
        self.assertEqual(e.summarize(data,{})['physicalKnownTokens'],3)
        with self.assertRaises(p.Stop):self.run_fake('test',approval=self.g5())

    def test_inflight_and_missing_ledger_no_reset(self):
        with patch.object(p.FakeTransport,'send',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):self.run_fake()
        with self.assertRaises(p.Stop):self.run_fake()
        backup=self.path.read_bytes();self.path.unlink()  # QA-only temporary artifact, not repository file.
        with self.assertRaises(p.Stop):self.run_fake()
        self.assertFalse(self.path.exists());self.assertTrue(backup)

    def test_synthetic_live_mode_cannot_mix(self):
        self.run_fake()
        transport=l.HTTPTransport(lambda:self.fail('token must not be read'))
        with self.assertRaises(p.Stop):l.run_gated(self.grant,'preflight',self.path,339,HEAD,transport,now=NOW)

    def test_freeze_and_head_and_approval_rewrite_refused(self):
        self.run_fake()
        a=copy.deepcopy(self.grant);a['remainingRequests']=199
        with self.assertRaises(p.Stop):self.run_fake(approval=a)
        with self.assertRaises(p.Stop):l.run_gated(self.grant,'preflight',self.path,339,'2'*40,p.FakeTransport(),now=NOW)
        root=Path(self.tmp.name)/'copy';shutil.copytree(p.ROOT,root,ignore=shutil.ignore_patterns('__pycache__'))
        (root/'prompts/primary.txt').write_text('changed')
        with self.assertRaises(p.Stop):l.run_gated(self.grant,'preflight',self.path,339,HEAD,p.FakeTransport(),now=NOW,root=root)

    def test_http_is_fixed_tls_and_discards_error_body(self):
        for status in (200,302,401,403,429,503):
            with self.subTest(status=status):
                connection=MagicMock();r=connection.getresponse.return_value;r.status=status;r.read.return_value=json.dumps(reply()).encode()
                with patch.object(http.client,'HTTPSConnection',return_value=connection) as cls:
                    actual,body=l.HTTPTransport(lambda:'INVALID_QA_ONLY').send(p.request('Q13','A'))
                    self.assertEqual(cls.call_args.args,(l.HOST,));self.assertIsNotNone(cls.call_args.kwargs['context'])
                self.assertEqual(actual,status)
                args=connection.request.call_args
                self.assertEqual(args.args,('POST','/v1/chat/completions'))
                self.assertEqual(args.kwargs['headers']['Authorization'],'Bearer INVALID_QA_ONLY')
                self.assertNotIn('reasoning',args.kwargs['body'].decode().split('"messages"')[0])
                if status!=200:r.read.assert_not_called();self.assertIsNone(body)
                connection.close.assert_called_once()

    def test_http_timeout_invalid_json_size_and_no_error_leak(self):
        for kind in ('timeout','json','size'):
            with self.subTest(kind=kind):
                connection=MagicMock();r=connection.getresponse.return_value;r.status=200
                if kind=='timeout':connection.request.side_effect=OSError('PRIVATE_QA_ONLY')
                elif kind=='json':r.read.return_value=b'PRIVATE_QA_ONLY'
                else:r.read.return_value=b'x'*(l.MAX_BYTES+1)
                with patch.object(http.client,'HTTPSConnection',return_value=connection):
                    with self.assertRaises((p.Stop,ValueError,TimeoutError)) as caught:
                        l.HTTPTransport(lambda:'INVALID_QA_ONLY').send(p.request('Q13','A'))
                self.assertNotIn('PRIVATE_QA_ONLY',str(caught.exception))

    def test_cli_readiness_never_reads_token(self):
        current=dt.datetime.now(dt.timezone.utc)
        grant=copy.deepcopy(self.grant)
        grant.update(quotaCheckedAt=current.isoformat(),approvedAt=current.isoformat(),validUntil=(current+dt.timedelta(minutes=30)).isoformat())
        approval=Path(self.tmp.name)/'approval.json';approval.write_text(json.dumps(grant))
        args=['live.py','readiness','--ledger',str(self.path),'--approval',str(approval)]
        with patch.object(l,'checkout_head',return_value=HEAD),patch.object(sys,'argv',args),patch.object(l.os.environ,'get',side_effect=lambda key,*_: (_ for _ in ()).throw(AssertionError('credential access forbidden')) if key=='SAKURA_AI_TOKEN' else None),patch.object(l,'run_gated',side_effect=AssertionError('execution forbidden')):
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(l.main(),0)
        self.assertFalse(self.path.exists())
        for confirmed,in_ci in ((False,False),(False,True),(True,True)):
            with self.assertRaises(p.Stop):l.require_live_opt_in(confirmed,in_ci)
        l.require_live_opt_in(True,False)  # Pure predicate, not an execution entry point.

    def test_missing_preflight_usage_blocks_train(self):
        r=reply();r.pop('usage')
        with self.assertRaises(p.Stop):self.run_fake(events=[r])
        with self.assertRaises(p.Stop):self.run_fake('train')
        self.assertEqual(l.report(self.path)['cumulativeAttempts'],1)

    def test_rate_limit_or_outage_stops_train_and_test_followups(self):
        for stage in ('train','test'):
            for before in (0,1):
                for status in (429,503):
                    with self.subTest(stage=stage,before=before,status=status),tempfile.TemporaryDirectory() as td:
                        path=Path(td).resolve()/'l.sqlite';a=copy.deepcopy(self.grant);a['ledgerPath']=str(path)
                        l.run_gated(a,'preflight',path,339,HEAD,p.FakeTransport([reply()]*6),now=NOW)
                        if stage=='test':
                            l.run_gated(a,'train',path,339,HEAD,p.FakeTransport(),now=NOW)
                            a=self.g5();a['ledgerPath']=str(path)
                        t=p.FakeTransport([reply()]*before+[status])
                        with self.assertRaises(p.Stop):l.run_gated(a,stage,path,339,HEAD,t,now=NOW)
                        self.assertEqual(len(t.requests),before+1)
                        again=p.FakeTransport()
                        with self.assertRaises(p.Stop):l.run_gated(a,stage,path,339,HEAD,again,now=NOW)
                        self.assertEqual(again.requests,[])
                        data=p.snapshot(path,stage)
                        first=p.matrix(stage,339)[0]['block']
                        if before==0:
                            states={r['id']:r['state'] for r in data['calls']}
                            self.assertEqual(states[first+':B'],'upstream-failure')
                            self.assertEqual(states[first+':C'],'upstream-failure')

    def test_expiry_rechecked_for_every_send(self):
        original=p.FakeTransport.send
        def expires(transport,payload):
            self.grant['validUntil']=NOW.isoformat()
            return original(transport,payload)
        t=p.FakeTransport()
        with patch.object(p.FakeTransport,'send',expires):
            with self.assertRaises(p.Stop):l.run_gated(self.grant,'preflight',self.path,339,HEAD,t,now=NOW)
        self.assertEqual(len(t.requests),1)


if __name__=='__main__':
    original_socket=socket.socket
    class LocalSocket(original_socket):
        def __init__(self,family=socket.AF_INET,*args,**kwargs):
            if family!=socket.AF_UNIX:raise AssertionError('network forbidden')
            super().__init__(family,*args,**kwargs)
    with patch.object(socket,'socket',LocalSocket),patch.object(socket,'getaddrinfo',side_effect=AssertionError('DNS forbidden')):
        unittest.main()
