#!/usr/bin/env python3
"""Gated execution preparation. Default commands never read credentials or send HTTP.

execute-live is an Operator-only future operation, never part of preparation or CI.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import ssl
import subprocess
import time

from pilot import (ROOT, MODEL, PARAMS, Stop, FakeTransport, cases, digest, encode, load,
                   matrix, normalize_usage, parse_response, read_input, request,
                   session, snapshot, utc_now, verify_freeze)

HOST = 'api.ai.sakura.ad.jp'
ENDPOINT = 'https://' + HOST + '/v1/chat/completions'
LIMITS = {'preflight':6, 'train':18, 'test':108}
MAX_BYTES = 4 * 1024 * 1024
STATES = {'planned','in-flight','unknown','ok','format-failure','upstream-failure','http-429','http-5xx','stop'}


def preflight_plan(root=ROOT):
    # Train inputs only; no oracle, expected finding or Test input is available to these probes.
    items=[('Q13','A'),('Q15','A'),('Q14','A'),('Q13','B'),('Q15','B'),('Q15','C')]
    return [(f'P{i+1:02d}',cid,arm) for i,(cid,arm) in enumerate(items)]


def plan(seed, root=ROOT):
    frozen=verify_freeze(root)
    blocks=matrix('train',seed,root)+matrix('test',seed,root)
    return {'freeze':frozen,'seed':seed,'matrix':blocks,'endpoint':ENDPOINT,'parameters':PARAMS,
            'preflight':[{ 'id':i,'request':request(c,a,None if a=='A' else {'findings':[]},root)}
                         for i,c,a in preflight_plan(root)]}


def timestamp(value):
    try:
        parsed=dt.datetime.fromisoformat(value)
        if parsed.tzinfo is None: raise ValueError('timezone required')
        return parsed.astimezone(dt.timezone.utc)
    except (ValueError,TypeError):
        raise Stop('invalid approval timestamp') from None


def validate_approval(approval, stage, ledger, seed, head, now=None, root=ROOT):
    """Check non-secret Operator attestation, not a cryptographic proof of who approved it."""
    now=now or dt.datetime.now(dt.timezone.utc)
    required={'gate','approvalRef','operator','environment','executionId','reviewedHead','ciPassed',
              'independentReviewRef','caseAcceptanceRef','planHash','ledgerPath','allowedStages',
              'maxTotalAttempts','stageLimits','remainingRequests','attemptsAtQuotaCheck','quotaCheckedAt',
              'quotaReliable','quotaEvidenceRef','freePlanConfirmed','billingConditionsKnown','expectedCostJPY',
              'approvedAt','validUntil','publicSyntheticDataOnly','trainReviewRef','burdenRuleRef','g3ApprovalRef'}
    if not isinstance(approval,dict) or set(approval)!=required:
        raise Stop('approval fields incomplete or unexpected')
    for key in ('approvalRef','operator','environment','executionId','independentReviewRef',
                'caseAcceptanceRef','quotaEvidenceRef'):
        if not isinstance(approval[key],str) or not approval[key].strip() or len(approval[key])>500:
            raise Stop('approval attestation missing')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',approval['executionId']):
        raise Stop('invalid execution ID')
    if not re.fullmatch(r'[0-9a-f]{40}',head) or approval['reviewedHead']!=head:
        raise Stop('reviewed head differs')
    for key in ('ciPassed','quotaReliable','freePlanConfirmed','billingConditionsKnown','publicSyntheticDataOnly'):
        if approval[key] is not True: raise Stop('approval safety fact not confirmed')
    if type(approval['expectedCostJPY']) is not int or approval['expectedCostJPY']!=0:
        raise Stop('only confirmed zero-cost free-plan operation is in scope')
    allowed=approval['allowedStages']
    if not isinstance(allowed,list) or len(allowed)!=len(set(allowed)) or stage not in allowed:
        raise Stop('stage not approved')
    if approval['gate']=='G3':
        if not set(allowed) <= {'preflight','train'} or any(approval[k] is not None for k in ('trainReviewRef','burdenRuleRef','g3ApprovalRef')):
            raise Stop('G3 cannot authorize Test')
    elif approval['gate']=='G5':
        if allowed!=['test'] or any(not isinstance(approval[k],str) or not approval[k].strip()
                                   for k in ('trainReviewRef','burdenRuleRef','g3ApprovalRef')):
            raise Stop('Test needs separate G5 approval and Train/burden judgment')
    else: raise Stop('unknown approval gate')
    if approval['stageLimits']!={s:LIMITS[s] for s in allowed}:
        raise Stop('stage limits differ from reviewed plan')
    for key in ('maxTotalAttempts','remainingRequests','attemptsAtQuotaCheck'):
        if type(approval[key]) is not int or approval[key]<0: raise Stop('invalid budget')
    if not 1<=approval['maxTotalAttempts']<=200 or approval['remainingRequests']<1:
        raise Stop('budget or remaining quota insufficient')
    approved=timestamp(approval['approvedAt']);expires=timestamp(approval['validUntil']);checked=timestamp(approval['quotaCheckedAt'])
    if not approved<=now<expires or expires-approved>dt.timedelta(hours=24):
        raise Stop('approval not active (maximum validity 24 hours)')
    if not checked<=approved or now-checked>dt.timedelta(hours=1):
        raise Stop('quota check stale or future-dated (maximum age one hour)')
    path=Path(ledger).resolve()
    repo=ROOT.parents[1]
    if repo==path or repo in path.parents or Path(ledger).is_symlink():
        raise Stop('ledger must be outside repository')
    if approval['ledgerPath']!=str(path): raise Stop('ledger path not approved')
    reviewed_plan=plan(seed,root)
    if approval['planHash']!=digest(encode(reviewed_plan).encode()):
        raise Stop('approval plan/freeze mismatch')
    return reviewed_plan


@contextlib.contextmanager
def deadline(seconds):
    # POSIX only, like the fcntl ledger. Never replace another active timer.
    if signal.getitimer(signal.ITIMER_REAL)!=(0.0,0.0):
        raise Stop('another deadline already active')
    previous=signal.getsignal(signal.SIGALRM)
    def expired(*_): raise TimeoutError('deadline')
    signal.signal(signal.SIGALRM,expired)
    signal.setitimer(signal.ITIMER_REAL,seconds)
    try: yield
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,previous)


class HTTPTransport:
    """Fixed direct HTTPS, verified TLS, no proxy/redirect/retry; no raw/error persistence."""
    def __init__(self, token_reader):
        self._token_reader=token_reader

    def send(self,payload):
        connection=None
        try:
            token=self._token_reader()
            if not isinstance(token,str) or not token or '\r' in token or '\n' in token:
                raise Stop('credential unavailable')
            with deadline(330):
                connection=http.client.HTTPSConnection(HOST,timeout=330,context=ssl.create_default_context())
                connection.request('POST','/v1/chat/completions',body=encode(payload).encode(),
                                   headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
                response=connection.getresponse()
                status=response.status
                if status!=200: return status,None  # Never read server error bodies or follow Location.
                raw=response.read(MAX_BYTES+1)
                if len(raw)>MAX_BYTES: raise Stop('oversize response')
                try: value=json.loads(raw)
                except (ValueError,UnicodeError): raise ValueError('invalid JSON envelope') from None
                return status,value
        except (OSError,http.client.HTTPException):
            raise TimeoutError('uncertain transport outcome') from None
        finally:
            if connection is not None: connection.close()


def attempted(rows):
    return [r for r in rows if r['state'] not in ('planned','upstream-failure')]


def run_gated(approval, stage, ledger, seed, head, transport, now=None, root=ROOT):
    """Shared implementation tested with fake; authorization rechecked before EVERY reservation."""
    if type(transport) not in (FakeTransport,HTTPTransport): raise Stop('unsupported transport')
    mode='SYNTHETIC_GATED_OFFLINE' if type(transport) is FakeTransport else 'LIVE_GATED'
    frozen_plan=validate_approval(approval,stage,ledger,seed,head,now,root)
    config={ 'mode':mode,'seed':seed,'cap':200,'freeze':frozen_plan['freeze'],
             'matrix':frozen_plan['matrix'],'executionId':approval['executionId'],
             'planHash':approval['planHash'],'reviewedHead':head}
    path=Path(ledger).resolve()
    marker=path.with_suffix(path.suffix+'.execution')
    if marker.exists() and not path.exists(): raise Stop('ledger removed; execution marker retained, no reset')
    if path.exists() and not marker.exists(): raise Stop('existing ledger has no execution marker')
    # Retain a crash marker even if initialization later fails; never silently start over.
    fresh_marker=not marker.exists()
    if fresh_marker:
        path.parent.mkdir(parents=True,exist_ok=True)
        try:
            with marker.open('x') as fh:
                fh.write(encode({'executionId':approval['executionId'],'mode':mode})+'\n');fh.flush();os.fsync(fh.fileno())
        except FileExistsError: raise Stop('concurrent initialization') from None
    if load(marker)!={'executionId':approval['executionId'],'mode':mode}: raise Stop('execution marker differs')
    with session(path) as db:
        for sql in (
            'CREATE TABLE IF NOT EXISTS preflight (id TEXT PRIMARY KEY,state TEXT NOT NULL,result TEXT,usage TEXT,seconds REAL,audit TEXT)',
            'CREATE TABLE IF NOT EXISTS attempts (attemptId INTEGER PRIMARY KEY AUTOINCREMENT,stage TEXT NOT NULL,callId TEXT NOT NULL,requestHash TEXT NOT NULL,reservedAt TEXT NOT NULL,UNIQUE(stage,callId))',
            'CREATE TABLE IF NOT EXISTS approvals (ref TEXT PRIMARY KEY,hash TEXT NOT NULL,gate TEXT NOT NULL)'):
            db.execute(sql)
        expected={b['block']+':'+a for b in frozen_plan['matrix'] for a in 'ABC'}
        prev=db.execute('SELECT value FROM meta').fetchall()
        if not prev:
            if not fresh_marker: raise Stop('execution marker predates an uninitialized ledger; no reset')
            if approval['gate']!='G3' or stage!='preflight' or approval['attemptsAtQuotaCheck']!=0:
                raise Stop('new execution must start with G3 preflight and zero prior attempts')
            if db.execute('SELECT COUNT(*) FROM calls').fetchone()[0] or db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]:
                raise Stop('metadata missing from nonempty ledger')
            with db:
                db.execute('INSERT INTO meta VALUES(1,?)',(encode(config),))
                db.executemany('INSERT INTO calls(id,state) VALUES(?,?)',[(i,'planned') for i in sorted(expected)])
                db.executemany('INSERT INTO preflight(id,state) VALUES(?,?)',[(i,'planned') for i,_,_ in preflight_plan(root)])
        elif len(prev)!=1 or prev[0]['value']!=encode(config): raise Stop('execution plan/head/mode differs')
        rows=db.execute('SELECT * FROM calls').fetchall();pref=db.execute('SELECT * FROM preflight').fetchall()
        if {r['id'] for r in rows}!=expected or {r['id'] for r in pref}!={i for i,_,_ in preflight_plan(root)}:
            raise Stop('scheduled call set corrupt')
        if any(r['state'] not in STATES for r in [*rows,*pref]): raise Stop('unknown ledger state')
        reservations=db.execute('SELECT * FROM attempts').fetchall()
        actual={(r['stage'],r['callId']) for r in reservations}
        expected_attempts={('preflight',r['id']) for r in attempted(pref)}|{
            ('train' if r['id'].split('-r')[0] in {c['caseId'] for c in cases(root) if c['split']=='train'} else 'test',r['id']) for r in attempted(rows)}
        if actual!=expected_attempts or len(reservations)!=len(expected_attempts):
            raise Stop('reservation count or call mapping corrupt')
        for r in [*rows,*pref]:
            if r['state']=='ok':
                try:
                    cid=r['id'].split('-r')[0] if not r['id'].startswith('P') else next(c for i,c,_ in preflight_plan(root) if i==r['id'])
                    parse_response({'model':MODEL,'choices':[{'finish_reason':'stop','message':{'content':r['result']}}]},read_input(cid,root))
                except (ValueError,TypeError,KeyError): raise Stop('completed result corrupt') from None
            elif r['result'] is not None: raise Stop('result on failed call')
            if r['usage'] is not None:
                usage=json.loads(r['usage'])
                if normalize_usage({'usage':usage})!=usage: raise Stop('usage corrupt')
        with db:
            for table in ('calls','preflight'): db.execute(f"UPDATE {table} SET state='unknown' WHERE state='in-flight'")
        if any(r['state'] in ('in-flight','unknown','stop','http-429','http-5xx') for r in [*rows,*pref]):
            raise Stop('uncertain or stopped execution; no replay')
        if any(r['state'] not in ('planned','ok') for r in pref): raise Stop('failed preflight retained; no automatic continuation')
        if stage!='preflight' and any(r['state']!='ok' for r in pref): raise Stop('preflight incomplete or failed')
        if stage=='test':
            if any(r['state']!='ok' for r in rows if r['id'].startswith(('Q13-','Q14-','Q15-'))):
                raise Stop('Train incomplete or failed; G5 not executable')
            if db.execute("SELECT COUNT(*) FROM approvals WHERE ref=? AND gate='G3'",(approval['g3ApprovalRef'],)).fetchone()[0]!=1:
                raise Stop('G5 refers to an unknown G3 approval')
            try:
                train_audits=sorted((json.loads(r['audit']) for r in rows if r['id'].startswith(('Q13-','Q14-','Q15-'))),
                                    key=lambda a:a['attemptId'])
                train_refs=[a['approvalRef'] for a in train_audits]
                train_ended=timestamp(train_audits[-1]['endedAt'])
            except (ValueError,KeyError,TypeError,Stop): raise Stop('train audit corrupt') from None
            g3_refs={r['ref'] for r in db.execute("SELECT ref FROM approvals WHERE gate='G3'")}
            if any(ref not in g3_refs for ref in train_refs):
                raise Stop('Train ran under a non-G3 approval')
            if train_refs[-1]!=approval['g3ApprovalRef']:
                raise Stop('G5 must refer to the G3 approval that completed Train')
            if timestamp(approval['approvedAt'])<train_ended:
                raise Stop('G5 approved before Train completed')
            if timestamp(approval['quotaCheckedAt'])<=train_ended:
                raise Stop('G5 quota check must follow Train completion')
        used=len(reservations)
        if used>min(200,approval['maxTotalAttempts']): raise Stop('ledger already exceeds approval cap')
        if not 0<=approval['attemptsAtQuotaCheck']<=used: raise Stop('quota baseline differs from ledger')
        approved=db.execute('SELECT hash FROM approvals WHERE ref=?',(approval['approvalRef'],)).fetchone()
        approval_hash=digest(encode(approval).encode())
        if not approved and approval['attemptsAtQuotaCheck']!=used: raise Stop('new quota attestation baseline must equal current cumulative attempts')
        if approved and approved['hash']!=approval_hash: raise Stop('approval was silently rewritten')
        with db:
            if not approved: db.execute('INSERT INTO approvals VALUES(?,?,?)',(approval['approvalRef'],approval_hash,approval['gate']))
        if stage=='preflight':
            scheduled=[(i,c,a) for i,c,a in preflight_plan(root)]
        else:
            scheduled=[(b['block']+':'+a,b['caseId'],a) for b in matrix(stage,seed,root) for a in b['order']]
        table='preflight' if stage=='preflight' else 'calls'
        for call_id,cid,arm in scheduled:
            rec=db.execute(f'SELECT * FROM {table} WHERE id=?',(call_id,)).fetchone()
            if rec['state']!='planned': continue
            if stage=='preflight': primary=None if arm=='A' else {'findings':[]}
            elif arm=='A': primary=None
            else:
                first=db.execute('SELECT * FROM calls WHERE id=?',(call_id.rsplit(':',1)[0]+':A',)).fetchone()
                if first['state']!='ok':
                    with db: db.execute("UPDATE calls SET state='upstream-failure' WHERE id=?",(call_id,))
                    continue
                primary=json.loads(first['result'])
            validate_approval(approval,stage,ledger,seed,head,now,root)
            latest=db.execute('SELECT ref FROM approvals ORDER BY rowid DESC LIMIT 1').fetchone()
            if latest['ref']!=approval['approvalRef']: raise Stop('a newer approval/quota attestation supersedes this one')
            used=db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]
            stage_used=db.execute('SELECT COUNT(*) FROM attempts WHERE stage=?',(stage,)).fetchone()[0]
            if (used>=min(200,approval['maxTotalAttempts']) or stage_used>=approval['stageLimits'][stage]
                    or used-approval['attemptsAtQuotaCheck']>=approval['remainingRequests']):
                raise Stop('approved cumulative/stage/quota cap reached')
            payload=request(cid,arm,primary,root)
            audit={'requestHash':digest(encode(payload).encode()),'inputHash':digest(encode(read_input(cid,root)).encode()),
                   'promptHash':digest(payload['messages'][0]['content'].encode()),'stage':stage,'blockId':call_id.rsplit(':',1)[0],
                   'runId':approval['executionId'],'approvalRef':approval['approvalRef'],'model':MODEL,'startedAt':utc_now(),'endedAt':None,
                   'httpStatus':None,'finishReason':None,'failureReason':None}
            with db:
                cur=db.execute('INSERT INTO attempts(stage,callId,requestHash,reservedAt) VALUES(?,?,?,?)',
                               (stage,call_id,audit['requestHash'],audit['startedAt']))
                audit['attemptId']=cur.lastrowid
                db.execute(f"UPDATE {table} SET state='in-flight',audit=? WHERE id=?",(encode(audit),call_id))
            started=time.monotonic();state='stop';value=usage=None
            try:
                status,body=transport.send(payload)
                audit['httpStatus']=status if type(status) is int and 100<=status<=599 else None
                usage=normalize_usage(body)
                if status in (401,403) or 300<=status<400: raise Stop('auth/redirect stop')
                if status==429: state='http-429'
                elif 500<=status<600: state='http-5xx'
                elif status!=200: raise Stop('unexpected HTTP status')
                else:
                    if isinstance(body,dict):
                        choices=body.get('choices')
                        if isinstance(choices,list) and len(choices)==1 and isinstance(choices[0],dict):
                            reason=choices[0].get('finish_reason')
                            audit['finishReason']=reason if reason in ('stop','length','content_filter','tool_calls') else None
                    value,usage=parse_response(body,read_input(cid,root))
                    if stage=='preflight' and any(v is None for v in usage.values()):
                        raise Stop('preflight usage unavailable')
                    state='ok'
            except (ValueError,TypeError,KeyError): state='format-failure'
            except TimeoutError:
                state='unknown';audit['failureReason']='uncertain-transport'
            except (KeyboardInterrupt,SystemExit):
                state='unknown';audit['failureReason']='interrupted-send'
                raise
            except Stop as exc:
                audit['failureReason']={'model mismatch':'model-mismatch','sensitive content; not retained':'sensitive-content',
                    'auth/redirect stop':'auth-or-redirect','unexpected HTTP status':'unexpected-http',
                    'preflight usage unavailable':'preflight-usage-missing','credential unavailable':'credential-unavailable',
                    'oversize response':'oversize-response'}.get(str(exc),'stop')
                raise
            finally:
                if state!='ok': value=None
                audit['endedAt']=utc_now();audit['failureReason']=audit['failureReason'] or (None if state=='ok' else ('truncated' if audit['finishReason']=='length' else state))
                with db:
                    db.execute(f'UPDATE {table} SET state=?,result=?,usage=?,seconds=?,audit=? WHERE id=?',
                        (state,encode(value) if value is not None else None,encode(usage) if usage is not None else None,
                         time.monotonic()-started,encode(audit),call_id))
                    if stage!='preflight' and arm=='A' and state!='ok':
                        for child in ('B','C'):
                            db.execute("UPDATE calls SET state='upstream-failure' WHERE id=? AND state='planned'",
                                       (call_id.rsplit(':',1)[0]+':'+child,))
            if state in ('unknown','stop','http-429','http-5xx') or (stage=='preflight' and state!='ok'):
                raise Stop('uncertain or stopped stage; no automatic retry')
    return report(path)


def report(path):
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        meta=json.loads(db.execute('SELECT value FROM meta').fetchone()[0])
        counts={s:db.execute('SELECT COUNT(*) FROM attempts WHERE stage=?',(s,)).fetchone()[0] for s in LIMITS}
        states={t:[dict(r) for r in db.execute(f'SELECT id,state FROM {t} ORDER BY id')] for t in ('calls','preflight')}
        usage={}
        for stage in LIMITS:
            table='preflight' if stage=='preflight' else 'calls'
            records=db.execute(f'SELECT r.usage FROM {table} r JOIN attempts a ON r.id=a.callId WHERE a.stage=?',(stage,)).fetchall()
            values=[json.loads(r['usage'])['total_tokens'] if r['usage'] else None for r in records]
            usage[stage]={'knownTotalTokens':sum(v for v in values if v is not None),'missingUsage':sum(v is None for v in values)}
    return {'mode':meta['mode'],'executionId':meta['executionId'],'attemptsByStage':counts,'cumulativeAttempts':sum(counts.values()),'usageByStage':usage,'states':states}


def template(ledger,seed,head,root=ROOT):
    result={k:None for k in ('approvalRef','operator','environment','executionId','independentReviewRef',
        'caseAcceptanceRef','remainingRequests','quotaEvidenceRef','quotaCheckedAt','approvedAt','validUntil')}
    result.update(gate='G3',reviewedHead=head,ciPassed=False,planHash=digest(encode(plan(seed,root)).encode()),
        ledgerPath=str(Path(ledger).resolve()),allowedStages=['preflight','train'],maxTotalAttempts=24,
        stageLimits={'preflight':6,'train':18},attemptsAtQuotaCheck=0,quotaReliable=False,freePlanConfirmed=False,
        billingConditionsKnown=False,expectedCostJPY=None,publicSyntheticDataOnly=True,trainReviewRef=None,
        burdenRuleRef=None,g3ApprovalRef=None)
    return result


def checkout_head():
    repo=ROOT.parents[1]
    head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
    if subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--',str(ROOT)],text=True).strip():
        raise Stop('candidate checkout is dirty')
    return head


def require_live_opt_in(confirmed, in_ci):
    if confirmed is not True: raise Stop('explicit Operator live confirmation required')
    if in_ci: raise Stop('live forbidden in CI')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['approval-template','readiness','execute-live'])
    p.add_argument('--ledger',type=Path,required=True)
    p.add_argument('--seed',type=int,default=339)
    p.add_argument('--stage',choices=list(LIMITS),default='preflight')
    p.add_argument('--approval',type=Path)
    p.add_argument('--operator-confirm-live',action='store_true')
    a=p.parse_args()
    try:
        head=checkout_head()
        if a.command=='approval-template': out=template(a.ledger,a.seed,head)
        else:
            if not a.approval: p.error('--approval required')
            approval=load(a.approval)
            validate_approval(approval,a.stage,a.ledger,a.seed,head)
            if a.command=='readiness': out={'status':'ATTESTATION_VALID_NOT_LIVE_AUTHORIZATION','networkCalls':0,'credentialsRead':False}
            else:
                require_live_opt_in(a.operator_confirm_live,bool(os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS')))
                # This branch MUST NOT be invoked as part of preparation/QA.
                out=run_gated(approval,a.stage,a.ledger,a.seed,head,HTTPTransport(lambda:os.environ.get('SAKURA_AI_TOKEN')))
        print(json.dumps(out,ensure_ascii=False,indent=2))
    except (Stop,OSError,ValueError,KeyError,TypeError,sqlite3.DatabaseError,subprocess.SubprocessError):
        print('STOP: execution preparation refused; no external exception details retained')
        return 2
    return 0


if __name__=='__main__': raise SystemExit(main())
