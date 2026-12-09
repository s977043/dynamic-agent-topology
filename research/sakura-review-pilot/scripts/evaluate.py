#!/usr/bin/env python3
"""Blind package and deterministic metrics; semantic matching is by an external adjudicator."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import random
import statistics
from pilot import ROOT, Stop, cases, encode, load, matrix, read_input, snapshot, verify_freeze, digest, parse_response, normalize_usage


def verify_data(data, root=ROOT):
    if verify_freeze(root) != data['meta']['freeze']:
        raise Stop('scoring freeze differs from execution')
    expected=matrix('train',data['meta']['seed'],root)+matrix('test',data['meta']['seed'],root)
    if data['meta']['matrix'] != expected:
        raise Stop('scoring matrix differs from execution')
    for r in data['calls']:
        if r['state']=='ok':
            cid=r['id'].split('-r')[0]
            parse_response({'model':'gpt-oss-120b','choices':[{'finish_reason':'stop',
                'message':{'content':encode(r['result'])}}]},read_input(cid,root))
        elif r['result'] is not None:
            raise Stop('unexpected result on failed call')
        if r['usage'] is not None and normalize_usage({'usage':r['usage']}) != r['usage']:
            raise Stop('invalid usage')


def identity(data):
    # Stable across snapshot query order; binds judgments to exact normalized content/version/state.
    return digest(encode({'meta':data['meta'],'calls':sorted(data['calls'],key=lambda r:r['id'])}).encode())


def blind(data, seed=339, root=ROOT):
    verify_data(data,root)
    rows=[r for r in data['calls'] if r['state']=='ok']
    random.Random(seed).shuffle(rows)
    materials=[]; key={}
    for i,r in enumerate(rows):
        eid=f'E{i+1:04d}'
        cid=r['id'].split('-r')[0]
        materials.append({'evaluationId':eid,'input':read_input(cid,root),
                          'oracle':load(root/'oracle'/(cid+'.json'))['defects'],
                          'findings':r['result']['findings']})
        key[eid]=r['id']
    return materials,{"snapshotHash":identity(data),"mapping":key}


def ratio(n,d):
    return n/d if d else None


def grade(findings, oracle, judgments):
    """Unknowns never become automatic TPs/FPs; duplicate matches count as FP."""
    if judgments is None:
        judgments=[]
    expected={d['defectId']:d for d in oracle}
    seen=set(); by_index={}
    for j in judgments:
        if (type(j.get('findingIndex')) is not int or not 0 <= j['findingIndex'] < len(findings)
                or j['findingIndex'] in by_index or j.get('label') not in ('tp','fp','additional','pending')
                or not isinstance(j.get('reason'),str) or not j['reason'].strip()):
            raise Stop('invalid adjudication')
        if j['label']=='tp' and j.get('defectId') not in expected:
            raise Stop('unknown defect ID')
        by_index[j['findingIndex']]=j
    fp=duplicates=pending=additional=0
    for i in range(len(findings)):
        j=by_index.get(i,{'label':'pending'})
        if j['label']=='tp':
            defect=j['defectId']
            if defect in seen: fp+=1;duplicates+=1
            else: seen.add(defect)
        elif j['label']=='fp': fp+=1
        elif j['label']=='additional': additional+=1
        else: pending+=1
    serious={k for k,v in expected.items() if v['severity'] in ('critical','high')}
    return dict(tp=len(seen),fp=fp,fn=len(expected)-len(seen),duplicates=duplicates,
                pending=pending,additional=additional,known=len(expected),
                serious=len(serious),seriousTP=len(serious & seen))


def metrics(rows):
    success=[r for r in rows if r['state']=='ok']
    tp=sum(r['tp'] for r in success);fp=sum(r['fp'] for r in success)
    known=sum(r['known'] for r in success);planned=sum(r['known'] for r in rows)
    clean=[r for r in success if r['known']==0]
    pending=sum(r['pending'] for r in success)
    additional=sum(r['additional'] for r in success)
    return dict(planned=len(rows),successful=len(success),failures=len(rows)-len(success),
                knownRecall=ratio(tp,known),operationalRecall=ratio(tp,planned),
                seriousRecall=ratio(sum(r['seriousTP'] for r in success),sum(r['serious'] for r in success)),
                operationalSeriousRecall=ratio(sum(r['seriousTP'] for r in success),sum(r['serious'] for r in rows)),
                knownPrecision=ratio(tp,tp+fp),auxiliaryPrecision=ratio(tp+additional,tp+additional+fp),
                cleanFalsePositiveRate=ratio(sum(r['fp']>0 for r in clean),len(clean)),
                plannedCleanFailures=sum(r['known']==0 and r['state']!='ok' for r in rows),
                fp=fp,tp=tp,fn=known-tp,operationalFN=planned-tp,
                duplicates=sum(r['duplicates'] for r in success),pending=pending,additional=additional,
                cleanPending=sum(r['pending']>0 for r in clean),precisionMayChange=pending>0,
                statusCounts={s:sum(r['state']==s for r in rows) for s in sorted({r['state'] for r in rows})})


def decision_worksheet(rows, split):
    """Numeric worksheet for independent review; never a decision or permission."""
    if split!='test': return {'status':'NOT_APPLICABLE_TO_TRAIN'}
    ids=sorted({r['caseId'] for r in rows})
    per={cid:{a:metrics([r for r in rows if r['caseId']==cid and r['arm']==a]) for a in 'ABC'} for cid in ids}
    overall={a:metrics([r for r in rows if r['arm']==a]) for a in 'ABC'}
    macro={a:statistics.mean([per[c][a]['knownRecall'] for c in ids if per[c][a]['knownRecall'] is not None])
           if any(per[c][a]['knownRecall'] is not None for c in ids) else None for a in 'ABC'}
    comparisons={}
    for src,dst in [('A','B'),('A','C'),('B','C')]:
        def delta(x,y): return y-x if x is not None and y is not None else None
        comparisons[src+'->'+dst]={'caseMeanKnownRecallDifference':delta(macro[src],macro[dst]),
            **{key+'Difference':delta(overall[src][key],overall[dst][key]) for key in
               ('seriousRecall','knownPrecision','cleanFalsePositiveRate')},
            'meanFPPerCaseDifference':statistics.mean(
                statistics.mean(r['fp'] for r in rows if r['caseId']==cid and r['arm']==dst)
                - statistics.mean(r['fp'] for r in rows if r['caseId']==cid and r['arm']==src)
                for cid in ids) if ids else None}
    costs={}
    for cid in ids:
        costs[cid]={}
        for arm in 'ABC':
            records=[r for r in rows if r['caseId']==cid and r['arm']==arm]
            costs[cid][arm]={key:statistics.mean(r[key] for r in records)
                if len(records)==3 and all(r['state']=='ok' and r[key] is not None for r in records) else None
                for key in ('logicalTokens','logicalSeconds')}
    ratios={}
    for src,dst in [('A','C'),('B','C')]:
        ratios[dst+'/'+src]={}
        for key in ('logicalTokens','logicalSeconds'):
            values=[costs[c][dst][key]/costs[c][src][key] for c in ids
                    if costs[c][src][key] is not None and costs[c][src][key]>0 and costs[c][dst][key] is not None]
            ratios[dst+'/'+src][key]={'median':statistics.median(values) if len(values)==len(ids) and values else None,
                                    'cases':len(values),'expectedCases':12}
    paired=sum(all(next(r for r in rows if r['block']==b and r['arm']==a)['state']=='ok' for a in 'ABC')
               for b in {r['block'] for r in rows})
    return {'status':'WORKSHEET_NOT_VERDICT_OR_APPROVAL','thresholdReference':'protocol.yaml / decision (G5 approval required)',
            'caseMeanKnownRecall':macro,'comparisons':comparisons,'caseLogicalMeans':costs,'medianCaseCostRatios':ratios,
            'pairedBlocks':paired,'expectedPairedBlocks':36,'pending':sum(r['pending'] for r in rows),
            'requiredPrimaryNA':any(v is None for d in comparisons.values() for v in d.values()),
            'missingCostRatios':any(v['median'] is None for d in ratios.values() for v in d.values()),
            'automaticAdoption':False}


def summarize(data, judgments, root=ROOT):
    verify_data(data,root)
    # Require exactly all scheduled calls. A missing row is not an empty response.
    plan=matrix(data['meta']['split'],data['meta']['seed'],root)
    calls={r['id']:r for r in data['calls']}
    if len(calls)!=len(data['calls']) or set(calls)!={b['block']+':'+a for b in plan for a in 'ABC'}:
        raise Stop('result set does not match all planned calls')
    if set(judgments)-set(calls): raise Stop('judgment outside plan')
    rows=[]
    for b in plan:
        oracle=load(root/'oracle'/(b['caseId']+'.json'))['defects']
        for arm in 'ABC':
            call=calls[b['block']+':'+arm]
            good=call['state']=='ok'
            if not good and call['id'] in judgments: raise Stop('judgment on failed call')
            g=grade(call['result']['findings'] if good else [],oracle,judgments.get(call['id']))
            # Failed output never gets a TP, precision or clean success.
            primary=calls[b['block']+':A']
            path=[call] if arm=='A' else [primary,call]
            usage=[p['usage']['total_tokens'] if p['usage'] else None for p in path]
            seconds=[p['seconds'] for p in path]
            rows.append(dict(**g,caseId=b['caseId'],block=b['block'],arm=arm,state=call['state'],
                             knownPathTokens=sum(v for v in usage if v is not None),
                             knownPathSeconds=sum(v for v in seconds if v is not None),
                             logicalTokens=sum(usage) if all(v is not None for v in usage) else None,
                             logicalSeconds=sum(seconds) if all(v is not None for v in seconds) else None))
    paired={b['block'] for b in plan if all(calls[b['block']+':'+a]['state']=='ok' for a in 'ABC')}
    overall={a:metrics([r for r in rows if r['arm']==a]) for a in 'ABC'}
    per_case={cid:{a:metrics([r for r in rows if r['caseId']==cid and r['arm']==a]) for a in 'ABC'}
              for cid in sorted({r['caseId'] for r in rows})}
    differences={}
    for src,dst in [('A','B'),('A','C'),('B','C')]:
        differences[src+'->'+dst]={}
        for cid in per_case:
            # Paired successful blocks only, aggregate repeats within case before subtraction.
            arms={a:metrics([r for r in rows if r['caseId']==cid and r['arm']==a and r['block'] in paired]) for a in (src,dst)}
            differences[src+'->'+dst][cid]={k:arms[dst][k]-arms[src][k]
                if arms[dst][k] is not None and arms[src][k] is not None else None
                for k in ('knownRecall','seriousRecall','knownPrecision','cleanFalsePositiveRate','fp')}
    cost={a:{'knownLogicalTokens':sum(r['knownPathTokens'] for r in rows if r['arm']==a),
             'missingLogicalUsage':sum(r['logicalTokens'] is None for r in rows if r['arm']==a),
             'knownLogicalSeconds':sum(r['knownPathSeconds'] for r in rows if r['arm']==a),
             'missingLogicalSeconds':sum(r['logicalSeconds'] is None for r in rows if r['arm']==a)} for a in 'ABC'}
    return dict(mode=data['meta']['mode'],verdict='INCONCLUSIVE',automatedAdoption=False,
                allPlanned=overall,caseLevel=per_case,pairedBlocks=len(paired),
                decisionWorksheet=decision_worksheet(rows,data['meta']['split']),
                paired={a:metrics([r for r in rows if r['arm']==a and r['block'] in paired]) for a in 'ABC'},
                casePairedDifferences=differences,logicalCost=cost,
                physicalKnownTokens=sum(r['usage']['total_tokens'] or 0 for r in data['calls'] if r['usage']),
                physicalMissingUsage=sum(r['state'] not in ('planned','upstream-failure') and
                    (r['usage'] is None or r['usage']['total_tokens'] is None) for r in data['calls']),
                cumulativeAttempts=data['meta']['cumulativeAttempts'],
                physicalAttempts=sum(r['state'] not in ('planned','upstream-failure') for r in data['calls']),
                caveat='Synthetic outputs are not model evidence. Pending/unknowns and burden rule require independent adjudication. No population inference.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['blind','summarize'])
    p.add_argument('--ledger',type=Path,required=True)
    p.add_argument('--split',choices=['train','test'],default='train')
    p.add_argument('--out',type=Path)
    p.add_argument('--key',type=Path)
    p.add_argument('--judgments',type=Path)
    a=p.parse_args()
    try:
        data=snapshot(a.ledger,a.split)
        if a.command=='blind':
            if a.out is None or a.key is None: p.error('--out and --key required')
            materials,key=blind(data)
            # No overwrites; key is kept separate from scorer materials.
            with a.key.open('x') as f: f.write(encode(key)+'\n')
            with a.out.open('x') as f: f.write(encode(materials)+'\n')
        else:
            judgments={}
            if a.judgments:
                if not a.key: p.error('--key required with --judgments')
                bundle=load(a.key)
                if bundle['snapshotHash'] != identity(data): raise Stop('blind snapshot differs')
                key=bundle['mapping']
                for eid,items in load(a.judgments).items():
                    if eid not in key or key[eid] in judgments: raise Stop('invalid blind mapping')
                    judgments[key[eid]]=items
            print(json.dumps(summarize(data,judgments),ensure_ascii=False,indent=2))
    except (Stop,OSError,ValueError,KeyError):
        print('STOP: evaluation refused; original artifacts retained')
        return 2
    return 0


if __name__=='__main__': raise SystemExit(main())
