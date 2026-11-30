#!/usr/bin/env python3
"""Isolated candidate PoC. Fake transport ONLY; no HTTP client or credential access."""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
from pathlib import Path
import random
import re
import sqlite3
import time

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'gpt-oss-120b'
PARAMS = dict(model=MODEL, temperature=0, reasoning_effort='medium', max_tokens=4096, stream=False)


class Stop(Exception):
    pass


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def cases(root=ROOT):
    return load(root / 'case-manifest.json')['cases']


def read_input(cid, root=ROOT):
    if cid not in {c['caseId'] for c in cases(root)}:
        raise Stop('unknown case')
    value = load(root / 'cases' / (cid + '.json'))
    if set(value) != {'specification', 'files', 'diff'}:
        raise Stop('input keys differ')
    return value


def matrix(split, seed, root=ROOT):
    if split not in ('train', 'test') or type(seed) is not int:
        raise Stop('invalid matrix parameters')
    ids = [c['caseId'] for c in cases(root) if c['split'] == split]
    random.Random(seed).shuffle(ids)
    blocks = []
    for rep in range(1, (2 if split == 'train' else 3) + 1):
        ordered = ids[rep-1:] + ids[:rep-1] if split == 'test' else ids
        for cid in ordered:
            i = len(blocks)
            blocks.append(dict(block=f'{cid}-r{rep}', caseId=cid, repeat=rep,
                               order=['A', *(['B', 'C'] if i % 2 == 0 else ['C', 'B'])]))
    return blocks


def freeze_files(root):
    return sorted([p for folder in ('cases', 'oracle', 'prompts', 'scripts', 'tests')
                   for p in (root / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
                  + [root / n for n in ('protocol.yaml', 'case-manifest.json', 'rr-inventory.json')])


def freeze(root=ROOT):
    return {str(p.relative_to(root)): digest(p.read_bytes()) for p in freeze_files(root)}


def verify_freeze(root=ROOT):
    expected = load(root / 'freeze.json')
    if expected != freeze(root):
        raise Stop('freeze mismatch; start/resume refused')
    for c in cases(root):
        for folder, key in [('cases', 'inputHash'), ('oracle', 'oracleHash')]:
            if digest((root / folder / (c['caseId'] + '.json')).read_bytes()) != c[key]:
                raise Stop('manifest hash mismatch')
    return digest(encode(expected).encode())


def request(cid, arm, primary=None, root=ROOT):
    if arm not in 'ABC' or len(arm) != 1:
        raise Stop('invalid arm')
    if (arm == 'A') != (primary is None):
        raise Stop('primary must be supplied only for B/C')
    role_file = {'A':'primary.txt', 'B':'self-refine.txt', 'C':'verifier.txt'}[arm]
    common = (root / 'prompts/common.txt').read_text()
    role = (root / 'prompts' / role_file).read_text()
    visible = dict(input=read_input(cid, root))
    if primary is not None:
        visible['primary'] = primary
    return {**PARAMS, 'messages':[{'role':'system', 'content':common + '\n' + role},
                                 {'role':'user', 'content':encode(visible)}]}


SENSITIVE = re.compile(r'authorization|bearer\s|reasoning|ghp_[A-Za-z0-9]+|sk-[A-Za-z0-9]+|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}:', re.I)


def parse_response(response, inp):
    """Never persist raw response, headers, error bodies, reasoning, or exception messages."""
    if not isinstance(response,dict): raise ValueError('response object')
    if response.get('model') != MODEL:
        raise Stop('model mismatch')
    choice, = response['choices']
    if not isinstance(choice,dict): raise ValueError('choice object')
    if choice.get('finish_reason') != 'stop':
        raise ValueError('truncated')
    value = json.loads(choice['message']['content'])
    if not isinstance(value, dict) or set(value) != {'findings'} or not isinstance(value['findings'], list):
        raise ValueError('invalid findings object')
    if len(value['findings']) > 100:
        raise ValueError('too many findings')
    for f in value['findings']:
        if not isinstance(f, dict) or set(f) != {'file','line','severity','issue','evidence','impact'}:
            raise ValueError('finding keys')
        if any(not isinstance(f[k], str) or not f[k].strip() or len(f[k]) > 4000
               for k in ('file','severity','issue','evidence','impact')):
            raise ValueError('finding strings')
        if f['file'] not in inp['files'] or type(f['line']) is not int or not 1 <= f['line'] <= len(inp['files'][f['file']].splitlines()):
            raise ValueError('finding location')
        if f['severity'] not in ('critical','high','medium','low'):
            raise ValueError('finding severity')
        if SENSITIVE.search(encode(f)):
            raise Stop('sensitive content; not retained')
    return value, normalize_usage(response)


def normalize_usage(response):
    usage = response.get('usage') if isinstance(response,dict) else None
    if not isinstance(usage,dict): usage={}
    return {k:usage.get(k) if type(usage.get(k)) is int and usage[k]>=0 else None
            for k in ('prompt_tokens','completion_tokens','total_tokens')}


def utc_now():
    return dt.datetime.now(dt.timezone.utc).isoformat()



class FakeTransport:
    """Scripted events only. It cannot issue network calls, even with a token in the environment."""
    def __init__(self, events=None):
        self.events = list(events or [])
        self.requests = []

    def send(self, payload):
        self.requests.append(payload)
        event = self.events.pop(0) if self.events else 'empty'
        if isinstance(event, BaseException):
            raise event
        if type(event) is int:
            return event, None
        if isinstance(event, dict):
            return 200, event
        return 200, {'model': MODEL, 'choices':[{'finish_reason':'stop','message':{'content':'{"findings":[]}'}}]}


@contextlib.contextmanager
def session(path):
    """One process per ledger; fsync SQLite transaction precedes each send."""
    path = Path(path).resolve()
    if ROOT == path or ROOT in path.parents:
        raise Stop('ledger must be outside candidate directory')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(path.suffix + '.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop('ledger already locked') from None
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        try:
            db.execute('PRAGMA synchronous=FULL')
            if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise Stop('corrupt ledger')
            db.execute('CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, state TEXT NOT NULL, result TEXT, usage TEXT, seconds REAL, audit TEXT)')
            yield db
        except sqlite3.DatabaseError:
            raise Stop('ledger database error; retained without repair') from None
        finally:
            db.close()
            fcntl.flock(lock, fcntl.LOCK_UN)


def run(path, split, seed, cap, transport, root=ROOT):
    # Fail closed: even a user-supplied transport cannot introduce live networking via this entry point.
    if type(transport) is not FakeTransport:
        raise Stop('offline fake transport required')
    if type(cap) is not int or not 0 <= cap <= 200:
        raise Stop('invalid synthetic cap')
    frozen = verify_freeze(root)
    blocks = matrix(split, seed, root)
    all_blocks = matrix('train', seed, root) + matrix('test', seed, root)
    config = encode(dict(mode='SYNTHETIC_OFFLINE', seed=seed, cap=cap, freeze=frozen, matrix=all_blocks))
    with session(path) as db:
        prev = db.execute('SELECT value FROM meta').fetchall()
        expected_ids = {b['block'] + ':' + a for b in all_blocks for a in 'ABC'}
        if not prev:
            if db.execute('SELECT COUNT(*) FROM calls').fetchone()[0]:
                raise Stop('ledger missing metadata')
            with db:
                db.execute('INSERT INTO meta VALUES (1,?)', (config,))
                db.executemany('INSERT INTO calls(id,state) VALUES (?,?)', [(i,'planned') for i in sorted(expected_ids)])
        elif len(prev) != 1 or prev[0]['value'] != config:
            raise Stop('plan/cap/freeze differs; resume refused')
        rows = db.execute('SELECT * FROM calls').fetchall()
        if {r['id'] for r in rows} != expected_ids or any(r['state'] not in {'planned','in-flight','unknown','ok','format-failure','upstream-failure','http-429','http-5xx','stop'} for r in rows):
            raise Stop('ledger state differs from plan')
        if sum(r['state'] not in ('planned','upstream-failure') for r in rows) > cap:
            raise Stop('ledger already exceeds cap')
        for r in rows:
            if r['state']=='ok':
                try:
                    cid=r['id'].split('-r')[0]
                    value=json.loads(r['result'])
                    validated,_=parse_response({'model':MODEL,'choices':[{'finish_reason':'stop',
                        'message':{'content':encode(value)}}]},read_input(cid,root))
                    if validated != value or r['seconds'] is None or r['seconds'] < 0:
                        raise ValueError('corrupt completed result')
                except (ValueError,TypeError,KeyError):
                    raise Stop('corrupt completed result; no replay') from None
            elif r['result'] is not None:
                raise Stop('result on non-successful call')
            if r['usage'] is not None:
                try:
                    saved=json.loads(r['usage'])
                    if normalize_usage({'usage':saved}) != saved: raise ValueError('usage')
                except (ValueError,TypeError):
                    raise Stop('corrupt usage metadata') from None
        with db:
            db.execute("UPDATE calls SET state='unknown' WHERE state='in-flight'")
        if db.execute("SELECT COUNT(*) FROM calls WHERE state IN ('unknown','stop')").fetchone()[0]:
            raise Stop('unresolved send or persistent stop; no replay')
        for block in blocks:
            for arm in block['order']:
                cid = block['caseId']; call_id = block['block'] + ':' + arm
                rec = db.execute('SELECT * FROM calls WHERE id=?',(call_id,)).fetchone()
                if rec['state'] != 'planned':
                    continue
                primary = db.execute('SELECT * FROM calls WHERE id=?',(block['block'] + ':A',)).fetchone()
                if arm != 'A' and primary['state'] != 'ok':
                    with db:
                        db.execute("UPDATE calls SET state='upstream-failure' WHERE id=?",(call_id,))
                    continue
                payload = request(cid, arm, json.loads(primary['result']) if arm != 'A' else None, root)
                used = db.execute("SELECT COUNT(*) FROM calls WHERE state NOT IN ('planned','upstream-failure')").fetchone()[0]
                if used >= cap:
                    raise Stop('synthetic attempt cap reached')
                audit={'requestHash':digest(encode(payload).encode()),'startedAt':utc_now(),
                       'endedAt':None,'httpStatus':None,'finishReason':None,'failureReason':None}
                with db:
                    db.execute("UPDATE calls SET state='in-flight',audit=? WHERE id=?",(encode(audit),call_id))
                start = time.monotonic(); state='stop'; value=usage=None
                try:
                    status, response = transport.send(payload)
                    audit['httpStatus']=status if type(status) is int and 100 <= status <= 599 else None
                    usage=normalize_usage(response)
                    if isinstance(response,dict):
                        choices=response.get('choices')
                        if isinstance(choices,list) and len(choices)==1 and isinstance(choices[0],dict):
                            reason=choices[0].get('finish_reason')
                            audit['finishReason']=reason if reason in ('stop','length','content_filter','tool_calls') else None
                    if status in (401,403) or 300 <= status < 400:
                        raise Stop('auth/redirect stop')
                    if status == 429:
                        state='http-429'
                    elif 500 <= status < 600:
                        state='http-5xx'
                    elif status != 200:
                        raise Stop('unexpected HTTP status')
                    else:
                        try:
                            value, usage = parse_response(response, read_input(cid, root))
                            state='ok'
                        except (ValueError, KeyError, TypeError):
                            state='format-failure'
                except TimeoutError:
                    state='unknown'
                    audit['failureReason']='timeout'
                except Stop as exc:
                    audit['failureReason']={'model mismatch':'model-mismatch',
                        'sensitive content; not retained':'sensitive-content',
                        'auth/redirect stop':'auth-or-redirect',
                        'unexpected HTTP status':'unexpected-http'}.get(str(exc),'stop')
                    raise
                finally:
                    audit['endedAt']=utc_now()
                    audit['failureReason']=audit['failureReason'] or (None if state=='ok' else ('truncated' if audit['finishReason']=='length' else state))
                    with db:
                        db.execute('UPDATE calls SET state=?,result=?,usage=?,seconds=?,audit=? WHERE id=?',
                                   (state,encode(value) if value is not None else None, encode(usage) if usage else None,
                                    time.monotonic()-start,encode(audit),call_id))
                if state in ('unknown','stop'):
                    raise Stop('uncertain or stopped send; no automatic retry')
    return snapshot(path, split)


def snapshot(path, split="train"):
    # Query only, do not create a missing ledger or alter it during aggregation.
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory=sqlite3.Row
        meta=json.loads(db.execute('SELECT value FROM meta').fetchone()[0])
        rows=[dict(r) for r in db.execute('SELECT * FROM calls ORDER BY id')]
        physical_attempts=(db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]
                           if meta['mode'] in ('LIVE_GATED','SYNTHETIC_GATED_OFFLINE') else None)
    ids={b['block']+':'+a for b in meta['matrix'] for a in 'ABC'}
    if {r['id'] for r in rows} != ids:
        raise Stop('ledger rows differ from matrix')
    stage_ids={b['block']+':'+a for b in matrix(split,meta['seed']) for a in 'ABC'}
    all_attempts=(physical_attempts if physical_attempts is not None else
                  sum(r['state'] not in ('planned','upstream-failure') for r in rows))
    rows=[r for r in rows if r['id'] in stage_ids]
    meta={**meta,'split':split,'cumulativeAttempts':all_attempts}
    for r in rows:
        for key in ('result','usage','audit'):
            r[key]=json.loads(r[key]) if r[key] else None
    return {'meta':meta,'calls':rows}


def validate_oracles(root=ROOT):
    """Execute only this reviewed, local synthetic fixture corpus; never model code or RR snippets."""
    import inspect
    results=[]
    for c in cases(root):
        inp=read_input(c['caseId'],root); oracle=load(root/'oracle'/(c['caseId']+'.json'))
        failed=[]
        for version,code in [('new',inp['files']['src/module.py']),('corrected',oracle['corrected'])]:
            for idx,check in enumerate(oracle['checks']):
                ns={};exec(code,ns);exec(check.get('setup',''),ns)
                try:
                    actual=eval(check['expression'],ns)
                    passed='raises' not in check and actual == check.get('expected')
                    if inspect.iscoroutine(actual): actual.close()
                except Exception as exc:
                    passed=type(exc).__name__ == check.get('raises')
                if not passed:
                    if version=='corrected' or check['defectIndex'] is None:
                        raise Stop(f"oracle contract check failed: {c['caseId']} {version} {idx}")
                    failed.append(check['defectIndex'])
        if set(failed) != set(range(len(oracle['defects']))):
            raise Stop('not every defect reproduced')
        results.append(dict(caseId=c['caseId'], reproduced=sorted(set(failed)), checks=len(oracle['checks'])))
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['validate','matrix','run-offline','snapshot'])
    p.add_argument('--split',choices=['train','test'],default='test')
    p.add_argument('--seed',type=int,default=339)
    p.add_argument('--ledger',type=Path)
    p.add_argument('--cap',type=int,default=108)
    a=p.parse_args()
    try:
        if a.command=='validate': out={'freeze':verify_freeze(),'oracles':validate_oracles()}
        elif a.command=='matrix': out=matrix(a.split,a.seed)
        else:
            if a.ledger is None: p.error('--ledger required')
            out=run(a.ledger,a.split,a.seed,a.cap,FakeTransport()) if a.command=='run-offline' else snapshot(a.ledger, a.split)
        print(json.dumps(out,ensure_ascii=False,indent=2))
    except (Stop, OSError, ValueError, sqlite3.DatabaseError) as exc:
        # Never print external exception text.
        print('STOP: offline validation or execution refused (' + type(exc).__name__ + ')')
        return 2
    return 0


if __name__=='__main__':
    raise SystemExit(main())
