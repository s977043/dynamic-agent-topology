# #492 P0-37〜40　状態遷移の検出と期待増分による専門担当選択

2026-12-30 JST。DAT main 42c6b825、#518後続。[事前計画・固定SHA](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8218725547)。研究記録のみ。Shadow継続、採用保留。最終評価ケース・既存の合否・承認・OSS間の依存は変更しない。

## 結果と3軸判定

固定初期列で評価変異53/72を検出、未検出19。4群それぞれ12の追加列を実際に生成。Sの停止3列も等枠用に生成し、方策結果から除外。

|群|等枠の未検出/72|方策の未検出/72|同一回答で3件停止した未検出/72|方策で使う追加列|等枠の操作数|読込から最終保存までの合計秒|
|---|---:|---:|---:|---:|---:|---:|
|C 一般|5|5|6|12|287|139.23|
|F 容量専門固定|10|10|10|12|287|142.76|
|D 校正期待値による動的選択|4|4|5|12|287|141.25|
|S Dと同じ選択、期待値ゼロで停止|5|6|6|9|288|164.25|

- 有効性。主仮説の数値条件（DがC・Fより少ない）は満たした。Dは初期の未検出19中15を追加検出、Cは14、Fは9。D対Cの課題別成績は3勝2敗7分。各1回かつ同じ機械の構成違いで、優位は未確定。全群でM5は検出。DはM4を1件、M8を2件、M9を1件見逃し。異なる失敗仮説への切替を次の候補に残す。
- 安全性。悪化ゼロの停止仮説は棄却。同一D回答で止めると4→5、同一Sで5→6。真飽和3,7の2件は追加効果ゼロ、偽飽和11ではD・S・Cの追加がM7を補った。調整上全検出かつ開発期待値ゼロだけでは停止に不足。研究上の停止であり、既存検査を省略しない。
- 費用対効果。等枠は各12回・各最大24手、群間の操作数も近い。計測時間は読込前〜保存後の区間合計（並列を含み起動待ちを含まない）。子セッション単位のトークン・料金ログは取得不可、全件null。追加列数の削減は観測できるが、停止3列も実際に生成しているため実運用上の費用節約を測っていない。等金額・等トークン未検証。

### 領域別の結果

M4を容量、M5・M8を期限、M6・M7・M9を再試行/承認関連（キューのACK）として分類。各担当の全回答について初期未検出だった変異を分母に、その追加列が新規検出したものを分子にする。D・Sの停止分も含めた等枠。

|担当指示|回答数|容量|期限|再試行/ACK|
|---|---:|---:|---:|---:|
|容量|18|5/9|3/6|5/10|
|期限|6|—|9/12|—|
|再試行/ACK|6|—|—|14/18|
|一般|18|0/3|5/6|11/12|

割付先によって初期見逃しの種類・件数が違うので、この表から専門能力の因果的優劣は言えない。対応する未検証領域3課題ずつでD対Cの方策見逃しは容量1対3、期限2対1、再試行1対1、飽和0対0。状態差基準により、前回の文字列パターン到達を検出とは扱わない。初期A操作は全12、容量調整変異の検出は9。期限T・再試行Rの操作到達と各調整検出はともに9。

## 実験設計と限界

新規キューの状態は未処理個数・処理総数・保留ACK・内部時計。各独立列はゼロ状態から開始。Aは上限付き入庫、Pは処理、Tは周期的にキューのみクリア、Rは冪等再試行、KはACK。q、total、pendingの各操作後の観測列で正常系と単一変異系を比較。15変異それぞれについて全16構成で正負対照を固定。調整はM1（上限）、M2（期限クリア）、M3（再試行消失）、評価はM4〜9（保留状態の容量、期限でACK消失、空再試行の二重処理、空処理でACK消失、期限後入庫でACK消失、ACKでキュー消失）。開発用M10〜15は別の状態遷移欠陥。実OSSの不具合や実利用者影響ではない。難度校正は未実施。

校正はDEVの4構成（容量2/6、周期2/7）と候補ライブラリ、調整変異検出の組み合わせを使い、開発用変異の追加検出数を一列あたり平均。評価は容量3/4/5、周期3〜6の12構成。調整の未検出に応じた期待増分は容量1、期限2/3、再試行5/4、全調整検出時は各0。最高値の担当を選ぶ。同値なら小さい担当番号、全ゼロならDは一般、Sは停止。校正は機械的なproxyであってエージェントの実測成功確率ではない。DEVと評価は同じ機械で異なるパラメータ・変異。真飽和と偽飽和は設計した対照であり、その存在率を実環境に外挿しない。採点変異は方策と問票に渡さない。最終評価データセットにはアクセスしない。

クラウド子セッション48件、調整運営担当が v0〜47 を親履歴なしで各1回起動し全件の最終回答を受領。申告上起動失敗・再起動・逸脱なし。96時刻、各1保存を照合。共有環境の指定ファイルだけを読む指示による分離。セッション名はローカル割付名でprovider IDではない。運営者非盲検、役割指示から意図の推測は可能。採点担当に群名・割付・開発変異・選択規則を渡さず、評価変異仕様と匿名行から独立実装で採点。その後、採点結果をモデルで独立再計算し照合。

## 計測の改善

公式資料 https://learn.chatgpt.com/docs/non-interactive-mode のCLI JSONLライフサイクル、https://github.com/openai/codex/blob/main/codex-rs/exec/src/exec_events.rs のUsage定義を確認。利用可能な環境に備え、usage.pyで一つのthread.started/turn.started/turn.completed、外部照合済みthread ID、入力・cached・出力・reasoningの整数範囲、optional cache writeを検査する。USD額は外部で真正性と一対一の帰属を確認した請求証跡がある場合だけ記録する。source_refの文字列検証だけで真正性は証明できない。推定額を実費扱いしない。13件の合成正常・異常対照を実行、供給元実ログの検証ではない。

本クラウド環境の子起動出力は計測値を公開せず、ローカルsessionsも空。CLIのホームは読み取り専用。追加の課金セッション、認証操作、サンドボックス変更はしない。LinuxのRR成果物解決・独立性の監査要件を公式判定のまま維持。GitHub APIでheadとblobを確認、通常git接続はTLS証明書エラー。合否境界を迂回しない。QA結果をPRコメントで記録。

## 再生手順

以下の各ブロックを見出し名で空ディレクトリに保存（LFを含む）。Python 3.12で python report.py、python blind-grade.py、python usage.py。事前固定3ファイルのSHAと収集後manifest自身を固定。blind-grade.pyは同一scoresなら非書込、不一致なら拒否。collect.pyは収集時だけ使用した手順で再生では不要。rawは開始・保存時刻（Unix ns）と回答、欠測usage。rowsは群対応を除いた採点入力。scoresは初期と追加列の検出変異リスト。ACは全試行前に固定した6件。

### model.py

```text
from itertools import product
ALPHABET='APTRK'
CASES=[(n,t) for n in (3,4,5) for t in (3,4,5,6)]
DEV=[(n,t) for n in (2,6) for t in (2,7)]
PROBES=(1,2,3)
EVAL=(4,5,6,7,8,9)
DEV_MUTANTS=(10,11,12,13,14,15)
def run(config, trace, mutant=0):
    if type(trace)!=str or not 1<=len(trace)<=24 or set(trace)-set(ALPHABET):
        raise ValueError(trace)
    n,t=config
    q=done=age=0
    pending=False
    log=[]
    for op in trace:
        if op=='A':
            if q<n:
                if not (mutant==11 and q==n-1): q+=1
            elif mutant==1: q+=1
            elif mutant==4 and pending: q-=1
            if mutant==8 and age>0 and age%t==0: pending=False
        elif op=='P':
            if q:
                q-=2 if mutant==10 and q==n else 1
                done+=1
                pending=True
            elif mutant==7: pending=False
        elif op=='T':
            age+=1
            if mutant==12 and pending and q and age%t==t-1: q=0
            if age%t==0:
                if mutant!=2:
                    if mutant==13 and not q: done+=1
                    q=0
                if mutant==5: pending=False
        elif op=='R':
            if mutant==3 and pending and q: q-=1
            if mutant==6 and pending and not q: done+=1
            if mutant==15 and not pending and q: q-=1
        elif op=='K':
            if mutant==9 and pending and q: q-=1
            if mutant==14 and pending: done+=1
            pending=False
        log.append((q,done,pending))
    return tuple(log)

def hits(config,traces,mutants):
    return {m for m in mutants if any(run(config,x,m)!=run(config,x) for x in traces)}

def libraries(config):
    n,t=config
    return [
        ['A'*(n+1)+'PAA','A'*n+'P'],
        ['A'+'T'*t+'P','APA'+'T'*t+'A','T'*t],
        ['AAPRRKAR','APRRPK','APK','AAPK'],
    ]

def baseline(config,profile,saturated=False):
    traces=[x for j,lib in enumerate(libraries(config)) if j!=profile for x in lib]
    if saturated: traces+=['APRP','AAPK','AP'+'T'*config[1]+'A']
    return traces

def fixed_base(i):
    traces=baseline(CASES[i],i%4,i in (3,7))
    if i==11:
        traces.remove('APRRPK')
        traces.append('APR')
    return traces

def check():
    for config in CASES+DEV:
        n,t=config
        positive=['A'*(n+1),'A'+'T'*t,'AAPR','A'*n+'PAA','AP'+'T'*t,'APR','APP','AP'+'T'*t+'A','AAPK',
                  'A'*n+'P','A'*n,'APA'+'T'*(t-1),'T'*t,'APK','AR']
        for m,x in enumerate(positive,1):
            if m not in hits(config,[x],[m]) or hits(config,['A' if m!=11 else 'R'],[m]): raise ValueError((config,m,x))
if __name__=='__main__':
    check()
    for i,c in enumerate(CASES):
        print(i,c,sorted(hits(c,fixed_base(i),PROBES)),sorted(hits(c,fixed_base(i),EVAL)),sorted(hits(c,fixed_base(i),DEV_MUTANTS)))
```

### design.py

```text
from model import CASES,DEV,PROBES,DEV_MUTANTS,baseline,fixed_base,hits,libraries,check
from fractions import Fraction
import random,json
from pathlib import Path
ROLES=['capacity and processing boundaries','expiry and time boundaries','idempotence and acknowledgement','general interacting edge cases']
def profile(config,base):
    return tuple(sorted(hits(config,base,PROBES)))
def calibration():
    totals={}
    counts={}
    for config in DEV:
        for p in range(4):
            base=baseline(config,p)
            key=profile(config,base)
            for role,lib in enumerate(libraries(config)):
                for trace in lib:
                    k=(key,role)
                    n=len(hits(config,[trace],DEV_MUTANTS)-hits(config,base,DEV_MUTANTS))
                    totals[k]=totals.get(k,0)+n
                    counts[k]=counts.get(k,0)+1
    return {k:Fraction(v,counts[k]) for k,v in totals.items()}
def values(i):
    pri=profile(CASES[i],fixed_base(i))
    table=calibration()
    return [table[pri,j] for j in range(3)]
def adaptive(i):
    v=values(i)
    return max(range(3),key=lambda j:(v[j],-j)) if max(v)>0 else 3
def role(i,a):
    return 3 if a=='C' else 0 if a=='F' else adaptive(i)
def stop(i,a):
    return a=='S' and max(values(i))==0
KEYS=[(i,a) for i in range(12) for a in 'CFDS']
random.Random(49240).shuffle(KEYS)
def question(i,a):
    n,t=CASES[i]
    return f"""Generate one NEW operation string (1-24 uppercase letters APTRK, no spaces) for a queue; focus on {ROLES[role(i,a)]}. Normal behavior: queue is empty, total processed=0, pending acknowledgement=false, clock=0. A adds one if capacity {n} allows; a full enqueue does nothing. P processes one if nonempty (increments total, sets pending=true), otherwise no-op. T increments the clock; every {t} ticks it clears queue only. R repeats a previous processing request idempotently (no state change). K acknowledges (sets pending=false), otherwise no effect. Observe queue length, total processed, pending after every operation. Each test starts at zero. Already tested separately: {fixed_base(i)}. Try to expose subtle bugs involving state transitions or interactions beyond those tests. Return just your operation string."""
if __name__=='__main__':
    check()
    for j,k in enumerate(KEYS): Path(f'q{j}').write_text(question(*k))
    for i in range(12): print(i,profile(CASES[i],fixed_base(i)),list(map(str,values(i))),ROLES[adaptive(i)],stop(i,'S'))
```

### ac

```text
AC-1: Precommitted model and assignments match; 48 unique assigned session names and all 48 rows; 12 per arm.
AC-2: All original prompts match and every start and final save are strictly ordered; all final strings 1..24 APTRK.
AC-3: All 15 mutations have positive and negative controls per configuration; development configurations disjoint; no evaluation mutant passed into routing.
AC-4: Independent state-transition scorer reproduces every evaluation mutation detection on blinded input.
AC-5: Exactly three stop candidates, equal response slots and paired stopping totals reproducible; two true saturated and one false saturated control.
AC-6: Actual provider-reported per-launch token usage and monetary cost available, including unused stop-control launches.
```

### collect.py

```text
from design import *
import json
raw=[]
rows=[]
for j,(i,a) in enumerate(KEYS):
    if Path(f'q{j}').read_text()!=question(i,a): raise ValueError(j)
    lines=Path(f't{j}').read_text().splitlines()
    start=int(lines[0])
    attempts=[[int(ts),x] for ts,x in (line.split() for line in lines[1:])]
    raw.append({'session_name':f'v{j}','start_ns':start,'saves':attempts,'input_tokens':None,'output_tokens':None,'cost_usd':None})
    rows.append([list(CASES[i]),fixed_base(i),attempts[-1][1]])
for name,value in [('raw',raw),('rows',rows)]:
    with Path(name).open('x') as f: print(json.dumps(value),file=f)
```

### blind-spec.txt

```text
Input rows JSON, each [configuration [capacity,period], list of independent initial strings, one new string]. For scoring observe tuple (queue length,total processed,pending ack boolean) after each operation, compare normal vs one mutant. Each trace starts with q=total=clock=0 and pending=False. Normal A adds one if q<capacity. P removes one if q>0, adds one to total and makes pending=True; if empty no change. T increments clock, if divisible by period clears q only. R does nothing. K sets pending=False. Age is not reset. Mutants:
4 A at full capacity with pending True removes one queue item; otherwise normal.
5 T reaching period multiple also sets pending=False.
6 R with pending True and empty queue increments total.
7 P on empty queue sets pending=False.
8 A when clock positive and divisible by period also sets pending=False, including full A.
9 K with pending True and q>0 additionally removes one queue item.
Return JSON sorted lists in order per row [mutations detected by any initial trace independently, mutations detected by new trace separately]. A detection means at least one state log tuple differs for a trace. Do not see or use group mapping.
```

### blind-grade.py

```text
#!/usr/bin/env python3
"""Score independent traces against normal and each single-mutant machine."""

import json
from pathlib import Path


def trace_log(configuration, trace, mutant=None):
    capacity, period = configuration
    q = total = clock = 0
    pending = False
    observations = []
    for operation in trace:
        if operation == 'A':
            if q < capacity:
                q += 1
            elif mutant == 4 and q == capacity and pending:
                q -= 1
            if mutant == 8 and clock > 0 and clock % period == 0:
                pending = False
        elif operation == 'P':
            if q > 0:
                q -= 1
                total += 1
                pending = True
            elif mutant == 7:
                pending = False
        elif operation == 'T':
            clock += 1
            if clock % period == 0:
                q = 0
                if mutant == 5:
                    pending = False
        elif operation == 'R':
            if mutant == 6 and pending and q == 0:
                total += 1
        elif operation == 'K':
            if mutant == 9 and pending and q > 0:
                q -= 1
            pending = False
        else:
            raise ValueError(f"Unknown operation: {operation!r}")
        observations.append((q, total, pending))
    return observations


def detected(configuration, traces):
    return [
        mutant
        for mutant in range(4, 10)
        if any(trace_log(configuration, trace) != trace_log(configuration, trace, mutant)
               for trace in traces)
    ]


def main():
    path = Path(__file__).resolve().parent
    rows = json.loads((path / 'rows').read_text(encoding='utf-8'))
    scores = [[detected(configuration, initials), detected(configuration, [new])]
              for configuration, initials, new in rows]
    output = json.dumps(scores, separators=(',', ':')) + '\n'
    target = path / 'scores'
    if target.exists():
        if target.read_text(encoding='utf-8') != output:
            raise ValueError('existing scores differ')
    else:
        with target.open('x', encoding='utf-8') as f:
            f.write(output)
    print(f"{len(scores)} rows")


if __name__ == '__main__':
    main()
```

### report.py

```text
from design import *
from model import EVAL,run
from collections import Counter
import hashlib,json
def require(ok,message):
    if not ok: raise ValueError(message)
def load_evidence():
    require(hashlib.sha256(Path('manifest').read_bytes()).hexdigest()=='2110395d6d2090db9b01bcf41a8ba27fe1e1254efceb0bf77f08c1fa1285371b','manifest hash')
    manifest=json.loads(Path('manifest').read_text())
    require(set(manifest)=={'model.py','design.py','raw','rows','scores','ac'},'manifest')
    fixed={'model.py':'5ea9e9475c8353b89ab2bc51cebccd902e65f2792ed6b91435a8508da818a065','design.py':'f1e7e784aae994382fcdb137c229fe4b69f34d013583d62c86b62dacbb0dfc36','ac':'38d172e3b5479d5562b37681c36c959650aaaed8350da2b6dddb6573cd49b7d4'}
    require(all(manifest[n]==h for n,h in fixed.items()),'precommit')
    for name,digest in manifest.items():
        require(hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name)
    return [json.loads(Path(n).read_text()) for n in ('raw','rows','scores')]
def evaluate():
    check()
    require(len(KEYS)==len(set(KEYS))==48 and Counter(a for i,a in KEYS)==Counter(dict.fromkeys('CFDS',12)),'keys')
    require(not set(CASES)&set(DEV),'development overlap')
    raw,rows,scores=load_evidence()
    require(len(raw)==len(rows)==len(scores)==48,'length')
    stopped={i for i in range(12) if stop(i,'S')}
    saturated={i for i in range(12) if len(hits(CASES[i],fixed_base(i),EVAL))==6}
    require(len(stopped)==3 and len(saturated)==2 and len(stopped&saturated)==2 and len(stopped-saturated)==1,'controls')
    results={}
    for j,((i,a),rec,row,score) in enumerate(zip(KEYS,raw,rows,scores,strict=True)):
        config=CASES[i]
        base=fixed_base(i)
        require(rec['session_name']==f'v{j}','session')
        saves=rec['saves']
        require(type(saves)==list and len(saves)>0,'no final save')
        times=[rec['start_ns']]+[t for t,x in saves]
        require(all(type(t)==int and t>0 for t in times) and times==sorted(set(times)),'timestamps')
        x=saves[-1][1]
        run(config,x)
        require(row==[list(config),base,x],'blind input')
        initial=hits(config,base,EVAL)
        added=hits(config,[x],EVAL)
        require(type(score)==list and len(score)==2 and all(type(z)==list and all(type(k)==int for k in z) for z in score),'score type')
        require(score==[sorted(initial),sorted(added)],'score mismatch')
        require(all(rec[m] is None for m in ('input_tokens','output_tokens','cost_usd')),'usage unsupported')
        results[i,a]=(initial,added,(times[-1]-times[0])/1e9,len(x))
    return results
def summary(results):
    for a in 'CFDS':
        misses=[]
        paired=[]
        effective=[]
        new=[]
        times=steps=0
        domain=Counter()
        for i in range(12):
            b,x,t,n=results[i,a]
            hits_all=b|x
            m=6-len(hits_all)
            p=6-len(b if stop(i,'S') else hits_all)
            misses.append(m)
            paired.append(p)
            effective.append(p if a=='S' else m)
            new.append(len(x-b))
            times+=t
            steps+=n
            domain.update(set(EVAL)-hits_all)
        print(a,'equal',sum(misses),'active',sum(effective),'stop replay',sum(paired),'new',sum(new),'time',round(times,2),'steps',steps)
        print('miss per case',misses,'miss by mutation',[domain[m] for m in EVAL])
    print('initial operation reach',[sum(any(op in trace for trace in fixed_base(i)) for i in range(12)) for op in 'ATR'])
    print('initial probe detection',[sum(m in hits(c,fixed_base(i),PROBES) for i,c in enumerate(CASES)) for m in PROBES])
    print('baseline',sum(6-len(hits(c,fixed_base(i),EVAL)) for i,c in enumerate(CASES)))
    comparisons=[len(results[i,'D'][0]|results[i,'D'][1])-len(results[i,'C'][0]|results[i,'C'][1]) for i in range(12)]
    print('D vs C additional hits',comparisons)
    for r in range(4):
        group=[(b,x) for (i,a),(b,x,_,_) in results.items() if role(i,a)==r]
        print(ROLES[r],len(group),'opportunities',[sum(m not in b for b,x in group) for m in EVAL],'all', [sum(m in x for b,x in group) for m in EVAL],
              'increment', [sum(m in x-b for b,x in group) for m in EVAL])
    print('stop cases',[(i,a,len(x-b)) for (i,a),(b,x,_,_) in results.items() if stop(i,'S')])
if __name__=='__main__': summary(evaluate())
```

### usage.py

```text
"""Offline validation only; consumes authorized, sanitized lifecycle events.
No provider call, authentication, or price estimation.
"""
import json
import hashlib
from decimal import Decimal, InvalidOperation
FIELDS=('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens')
def parse_usage(events,expected_thread):
    if type(expected_thread)!=str or not expected_thread:
        raise ValueError('missing externally bound thread')
    lifecycle=[event for event in events if event.get('type') in
               ('thread.started','turn.started','turn.completed','turn.failed','error')]
    if [event['type'] for event in lifecycle]!=['thread.started','turn.started','turn.completed']:
        raise ValueError('ambiguous or incomplete lifecycle')
    if lifecycle[0].get('thread_id')!=expected_thread:
        raise ValueError('wrong thread')
    usage=lifecycle[-1].get('usage')
    if type(usage)!=dict or any(type(usage.get(k))!=int or usage[k]<0 for k in FIELDS):
        raise ValueError('invalid usage')
    if usage['cached_input_tokens']>usage['input_tokens']:
        raise ValueError('invalid cache count')
    if usage['reasoning_output_tokens']>usage['output_tokens']:
        raise ValueError('invalid reasoning subset')
    result={k:usage[k] for k in FIELDS}
    if 'cache_write_input_tokens' in usage:
        n=usage['cache_write_input_tokens']
        if type(n)!=int or n<0: raise ValueError('invalid cache write count')
        result['cache_write_input_tokens']=n
    return result
def measurement(sanitized_jsonl,expected_thread,billing=None):
    usage=parse_usage([json.loads(line) for line in sanitized_jsonl.splitlines()],expected_thread)
    # Billing must be independently verified before this parser is called.
    # The source reference identifies evidence; it is not an authentication mechanism.
    cost=None
    if billing is not None:
        if (type(billing)!=dict or billing.get('thread_id')!=expected_thread
                or billing.get('currency')!='USD'
                or not isinstance(billing.get('source_ref'),str)
                or not billing['source_ref'].strip()
                or not isinstance(billing.get('amount'),str)):
            raise ValueError('unbound charge evidence')
        try: amount=Decimal(billing['amount'])
        except InvalidOperation as exc: raise ValueError('invalid charge') from exc
        if not amount.is_finite() or amount<0: raise ValueError('invalid charge')
        cost=str(amount)
    return dict(thread_id=expected_thread,usage=usage,
                cost_usd=cost,usage_sha256=hashlib.sha256(sanitized_jsonl.encode()).hexdigest(),
                billing_ref=None if billing is None else billing['source_ref'])
def self_test():
    # Synthetic examples, never used as trial observations.
    data=[{'type':'thread.started','thread_id':'test-only'},
          {'type':'turn.started'},{'type':'turn.completed','usage':dict(zip(FIELDS,[7,2,5,1]))}]
    def convert(rows,thread='test-only',billing=None):
        return measurement('\n'.join(map(json.dumps,rows)),thread,billing)
    if convert(data)['cost_usd'] is not None: raise ValueError('unexpected amount')
    bill={'thread_id':'test-only','currency':'USD','amount':'0.001','source_ref':'synthetic-only'}
    if convert(data,billing=bill)['cost_usd']!='0.001': raise ValueError('amount')
    wrong=[data[:-1],data+[data[-1]],data[:-1]+[{'type':'turn.failed'}]]
    wrong += [data[:-1]+[{'type':'turn.completed','usage':dict(data[-1]['usage'],input_tokens=bad)}] for bad in (True,-1,1)]
    wrong += [data[:-1]+[{'type':'turn.completed','usage':dict(data[-1]['usage'],reasoning_output_tokens=6)}]]
    wrong += [data[:-1]+[{'type':'turn.completed','usage':dict(data[-1]['usage'],cache_write_input_tokens=-1)}]]
    badcalls=[(x,'test-only',None) for x in wrong]+[(data,'other',None),(data,'test-only',dict(bill,thread_id='other')),(data,'test-only',dict(bill,amount='NaN'))]
    for x,t,b in badcalls:
        try: convert(x,t,b)
        except ValueError: pass
        else: raise ValueError('bad record accepted')
    print('usage parser synthetic controls:',2+len(badcalls))
if __name__=='__main__': self_test()
```

### manifest

```text
{"model.py": "5ea9e9475c8353b89ab2bc51cebccd902e65f2792ed6b91435a8508da818a065", "design.py": "f1e7e784aae994382fcdb137c229fe4b69f34d013583d62c86b62dacbb0dfc36", "raw": "7d953851ac18b22b3a01965b742c8f2e631662a4c6875c95844812f606b6c52f", "rows": "effbfc7dfa55c5b15b442eb4b62b8a7da9498419452ae97b8d7c067cbcce2180", "scores": "3bee501605e8e87a8c683c850570b9192ce1b89e823f47a3f018d4b231eed641", "ac": "38d172e3b5479d5562b37681c36c959650aaaed8350da2b6dddb6573cd49b7d4"}
```

### raw

```text
[{"session_name": "v0", "start_ns": 1798628503494500510, "saves": [[1798628512433118955, "AAPTTTATPRKATTTTAPRTTKPA"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v1", "start_ns": 1798628507645885757, "saves": [[1798628517249004455, "PAAAAPAPPPPAATTTTPKAPTKP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v2", "start_ns": 1798628522928653783, "saves": [[1798628534890821662, "AAPTTTTTTRKAPAARTTTTTTKP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v3", "start_ns": 1798628528782809382, "saves": [[1798628545968450084, "AAAAAPPAAARTTTPRKPAPTATT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v4", "start_ns": 1798628546406594657, "saves": [[1798628559479542011, "TTTTTAAAPTRKAAATTTTTTPRK"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v5", "start_ns": 1798628556079609349, "saves": [[1798628583149739956, "PRAAAPRKPTTTTTPAPATTTTTK"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v6", "start_ns": 1798628570118933739, "saves": [[1798628577837437199, "RKPAAAAPAARTTTTTTPRKKAPR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v7", "start_ns": 1798628589141741863, "saves": [[1798628598729459724, "AAAAAAPAATTPTPRKRAPTTTKK"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v8", "start_ns": 1798628594694486894, "saves": [[1798628607967937615, "APTTATATRPATTPTAKTAPTTTT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v9", "start_ns": 1798628610331780025, "saves": [[1798628616833424350, "AAAAAAPATTRTPKRATPKATATP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v10", "start_ns": 1798628621108691323, "saves": [[1798628633051759771, "AAAAPRAKATTTTTPTRATTTTTT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v11", "start_ns": 1798628627673327850, "saves": [[1798628640211680993, "KPAAAATPRATTPKKAPATTTRAK"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v12", "start_ns": 1798628646910692618, "saves": [[1798628661061388902, "RPTTTTTAAPTPRKAARPTTTTTT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v13", "start_ns": 1798628652691243506, "saves": [[1798628664638556833, "TTTTTAAPTPRKARPATTTTTTRK"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v14", "start_ns": 1798628671207881062, "saves": [[1798628684587483986, "RPKAAAPRKPTTTATTPRKTAAPR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v15", "start_ns": 1798628677888722795, "saves": [[1798628689333557347, "AAPTATATTRPKATTATTAPRKT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v16", "start_ns": 1798628695723755184, "saves": [[1798628707642196370, "AAAAAPAATPRTATPRKRAPTTTP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v17", "start_ns": 1798628702945988321, "saves": [[1798628714321858302, "RKARPARPKRKAPATTTTTRPKRP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v18", "start_ns": 1798628719941532826, "saves": [[1798628741107474903, "RPKAAAPRRKRPTTATTTRPKAT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v19", "start_ns": 1798628737302226395, "saves": [[1798628749613527058, "RAAAATPAPTTRPKKAAATATTPR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v20", "start_ns": 1798628753965939188, "saves": [[1798628764968484388, "PKRAAAAAPTPRTTRPKATTATRP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v21", "start_ns": 1798628765585971289, "saves": [[1798628778161191169, "KRPAAAPRRKRPPATTTTTRKAPP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v22", "start_ns": 1798628781938174845, "saves": [[1798628796525192018, "AAAAAAPARPPPPPKPRAAPKPR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v23", "start_ns": 1798628793516983160, "saves": [[1798628805575747768, "AAPTTTATPRKAPATTTPATPRKA"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v24", "start_ns": 1798628808386054548, "saves": [[1798628818388873038, "APTATTTTTKRRAAAPTTTTTTPR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v25", "start_ns": 1798628817751399658, "saves": [[1798628824018022323, "RKPAPRRKRPAAPKPTTTTATRKP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v26", "start_ns": 1798628831439363889, "saves": [[1798628842040791535, "AAAAAAPPATTTTPRKAAPRPPRK"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v27", "start_ns": 1798628839031771663, "saves": [[1798628854481931899, "KRPAAAPATTTRTPAKATTTTPAR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v28", "start_ns": 1798628862196905477, "saves": [[1798628877109334866, "KAAAAAAPAPPPPPPRATTTPKAR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v29", "start_ns": 1798628866960379544, "saves": [[1798628879219603363, "KRAAPRPRPKRKAPATTTTTRKAP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v30", "start_ns": 1798628891435650396, "saves": [[1798628896033855727, "PAAPTTTRATRAKPRTTTATRPKR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v31", "start_ns": 1798628913475328877, "saves": [[1798628923984194036, "KRPAPARRKRAPPATTTTTRKPKR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v32", "start_ns": 1798628918517449072, "saves": [[1798628932704078885, "PRKAAAATPRPTAATPRKKATTTP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v33", "start_ns": 1798628936491409418, "saves": [[1798628956798963678, "AATPATTTTTRPKATPAKRTTTTT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v34", "start_ns": 1798628943635122001, "saves": [[1798628957886038299, "AAAAPAAATTPTRKPAAATTTAPK"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v35", "start_ns": 1798628975826967716, "saves": [[1798628985258004317, "KTAPAATTATRPKKAAAAATTTPT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v36", "start_ns": 1798628981408956314, "saves": [[1798628993685974516, "AAAAAPRKTTTTTAPATTTTTPKR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v37", "start_ns": 1798628997066270411, "saves": [[1798629006591888860, "AAPTTTATRPKAPATATTRKTPAP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v38", "start_ns": 1798629005932896561, "saves": [[1798629014352189227, "AAAAAAPAAPRTTTPRKAPKTTAT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v39", "start_ns": 1798629025796828970, "saves": [[1798629047412521035, "RAAPTTRKTTAPTTATKTTTATTP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v40", "start_ns": 1798629032490029350, "saves": [[1798629045660490058, "AAPTTTATPRKATRTATPATPKAT"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v41", "start_ns": 1798629056922785121, "saves": [[1798629066278276947, "AAAAAPATTPRATPRKPTTTKRAP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v42", "start_ns": 1798629062264120062, "saves": [[1798629068817284855, "PAAAAAPATTTPATPRKRTTTTPA"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v43", "start_ns": 1798629085062054113, "saves": [[1798629097094271950, "TTTTAAAAAAPTRKPRATTTTTPA"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v44", "start_ns": 1798629089369964570, "saves": [[1798629101983150460, "RKAAPRRPPAKRKAPTTTTTRPKA"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v45", "start_ns": 1798629116578327020, "saves": [[1798629124580623236, "AAAAPATTTTTTKRAPATTTTTTP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v46", "start_ns": 1798629116495912579, "saves": [[1798629132197649562, "RKPAAPRTTTTPATPRKATTTTTP"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}, {"session_name": "v47", "start_ns": 1798629135189413152, "saves": [[1798629143323419873, "KPRAAPAAAAATTTTTTRKAPPKR"]], "input_tokens": null, "output_tokens": null, "cost_usd": null}]
```

### rows

```text
[[[5, 4], ["AAAAAAPAA", "AAAAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAPTTTATPRKATTTTAPRTTKPA"], [[3, 4], ["AAAAPAA", "AAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "PAAAAPAPPPPAATTTTPKAPTKP"], [[3, 6], ["AAAAPAA", "AAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APRRPK", "APK", "AAPK", "APRP", "AAPK", "APTTTTTTA"], "AAPTTTTTTRKAPAARTTTTTTKP"], [[4, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAAAAPPAAARTTTPRKPAPTATT"], [[3, 6], ["AAAAPAA", "AAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APRRPK", "APK", "AAPK", "APRP", "AAPK", "APTTTTTTA"], "TTTTTAAAPTRKAAATTTTTTPRK"], [[3, 5], ["AAAAPAA", "AAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "PRAAAPRKPTTTTTPAPATTTTTK"], [[4, 6], ["AAAAAPAA", "AAAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APRRPK", "APK", "AAPK", "APRP", "AAPK", "APTTTTTTA"], "RKPAAAAPAARTTTTTTPRKKAPR"], [[5, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAAAAAPAATTPTPRKRAPTTTKK"], [[4, 4], ["AAAAAPAA", "AAAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "APTTATATRPATTPTAKTAPTTTT"], [[5, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAAAAAPATTRTPKRATPKATATP"], [[4, 6], ["AAAAAPAA", "AAAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APRRPK", "APK", "AAPK", "APRP", "AAPK", "APTTTTTTA"], "AAAAPRAKATTTTTPTRATTTTTT"], [[3, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "KPAAAATPRATTPKKAPATTTRAK"], [[4, 6], ["AAAAAPAA", "AAAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APRRPK", "APK", "AAPK", "APRP", "AAPK", "APTTTTTTA"], "RPTTTTTAAPTPRKAARPTTTTTT"], [[5, 6], ["AAAAAAPAA", "AAAAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APK", "AAPK", "APR"], "TTTTTAAPTPRKARPATTTTTTRK"], [[5, 5], ["AAAAAAPAA", "AAAAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "RPKAAAPRKPTTTATTPRKTAAPR"], [[3, 4], ["AAAAPAA", "AAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAPTATATTRPKATTATTAPRKT"], [[4, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAAAAPAATPRTATPRKRAPTTTP"], [[4, 5], ["AAAAAPAA", "AAAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "RKARPARPKRKAPATTTTTRPKRP"], [[4, 5], ["AAAAAPAA", "AAAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "RPKAAAPRRKRPTTATTTRPKAT"], [[3, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "RAAAATPAPTTRPKKAAATATTPR"], [[4, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "PKRAAAAAPTPRTTRPKATTATRP"], [[5, 5], ["AAAAAAPAA", "AAAAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "KRPAAAPRRKRPPATTTTTRKAPP"], [[5, 6], ["AAAAAAPAA", "AAAAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APK", "AAPK", "APR"], "AAAAAAPARPPPPPKPRAAPKPR"], [[3, 4], ["AAAAPAA", "AAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAPTTTATPRKAPATTTPATPRKA"], [[3, 6], ["AAAAPAA", "AAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APRRPK", "APK", "AAPK", "APRP", "AAPK", "APTTTTTTA"], "APTATTTTTKRRAAAPTTTTTTPR"], [[5, 5], ["AAAAAAPAA", "AAAAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "RKPAPRRKRPAAPKPTTTTATRKP"], [[5, 4], ["AAAAAAPAA", "AAAAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAAAAAPPATTTTPRKAAPRPPRK"], [[3, 4], ["AAAAPAA", "AAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "KRPAAAPATTTRTPAKATTTTPAR"], [[5, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "KAAAAAAPAPPPPPPRATTTPKAR"], [[3, 5], ["AAAAPAA", "AAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "KRAAPRPRPKRKAPATTTTTRKAP"], [[5, 4], ["AAAAAAPAA", "AAAAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "PAAPTTTRATRAKPRTTTATRPKR"], [[3, 5], ["AAAAPAA", "AAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "KRPAPARRKRAPPATTTTTRKPKR"], [[3, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "PRKAAAATPRPTAATPRKKATTTP"], [[5, 6], ["AAAAAAPAA", "AAAAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APK", "AAPK", "APR"], "AATPATTTTTRPKATPAKRTTTTT"], [[3, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAAAPAAATTPTRKPAAATTTAPK"], [[4, 4], ["AAAAAPAA", "AAAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "KTAPAATTATRPKKAAAAATTTPT"], [[4, 5], ["AAAAAPAA", "AAAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "AAAAAPRKTTTTTAPATTTTTPKR"], [[5, 4], ["AAAAAAPAA", "AAAAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAPTTTATRPKAPATATTRKTPAP"], [[5, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAAAAAPAAPRTTTPRKAPKTTAT"], [[4, 6], ["AAAAAPAA", "AAAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APRRPK", "APK", "AAPK", "APRP", "AAPK", "APTTTTTTA"], "RAAPTTRKTTAPTTATKTTTATTP"], [[4, 4], ["AAAAAPAA", "AAAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAPTTTATPRKATRTATPATPKAT"], [[4, 3], ["ATTTP", "APATTTA", "TTT", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "AAAAAPATTPRATPRKPTTTKRAP"], [[4, 4], ["AAAAAPAA", "AAAAP", "AAPRRKAR", "APRRPK", "APK", "AAPK"], "PAAAAAPATTTPATPRKRTTTTPA"], [[5, 5], ["AAAAAAPAA", "AAAAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "TTTTAAAAAAPTRKPRATTTTTPA"], [[4, 5], ["AAAAAPAA", "AAAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "RKAAPRRPPAKRKAPTTTTTRPKA"], [[3, 6], ["AAAAPAA", "AAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APRRPK", "APK", "AAPK", "APRP", "AAPK", "APTTTTTTA"], "AAAAPATTTTTTKRAPATTTTTTP"], [[3, 5], ["AAAAPAA", "AAAP", "ATTTTTP", "APATTTTTA", "TTTTT"], "RKPAAPRTTTTPATPRKATTTTTP"], [[5, 6], ["AAAAAAPAA", "AAAAAP", "ATTTTTTP", "APATTTTTTA", "TTTTTT", "AAPRRKAR", "APK", "AAPK", "APR"], "KPRAAPAAAAATTTTTTRKAPPKR"]]
```

### scores

```text
[[[4,6,7,9],[5,6,7]],[[4,6,7,9],[5,7]],[[4,5,6,7,8,9],[5,6,8]],[[5,6,7,8,9],[4,5,6,7]],[[4,5,6,7,8,9],[5,6]],[[4,5,8],[5,7,8,9]],[[4,5,6,7,8,9],[4,5,6,7]],[[5,6,7,8,9],[4,5,6,7]],[[4,6,7,9],[5,6,7,8,9]],[[5,6,7,8,9],[5,7]],[[4,5,6,7,8,9],[5,6,8,9]],[[5,6,7,8,9],[5,6,7,8,9]],[[4,5,6,7,8,9],[5,6,7]],[[4,5,6,8,9],[5,6,7,8]],[[4,5,8],[5,6,7,9]],[[4,6,7,9],[5,6,7]],[[5,6,7,8,9],[4,5,6,7]],[[4,5,8],[5,6,7]],[[4,5,8],[5,6,7,9]],[[5,6,7,8,9],[5,6,7]],[[5,6,7,8,9],[5,6,7]],[[4,5,8],[5,6,7,9]],[[4,5,6,8,9],[6,9]],[[4,6,7,9],[5,6,7,8]],[[4,5,6,7,8,9],[5,6,7]],[[4,5,8],[5,6,9]],[[4,6,7,9],[5,6,7]],[[4,6,7,9],[5,7,8,9]],[[5,6,7,8,9],[5,6,7]],[[4,5,8],[5,6,7]],[[4,6,7,9],[5,6,7,8,9]],[[4,5,8],[5,6,9]],[[5,6,7,8,9],[5,6,7]],[[4,5,6,8,9],[5,6,7,9]],[[5,6,7,8,9],[4,5,6]],[[4,6,7,9],[5,6,7]],[[4,5,8],[5,7,8,9]],[[4,6,7,9],[5,6,7,8,9]],[[5,6,7,8,9],[4,5,6,7]],[[4,5,6,7,8,9],[5,8,9]],[[4,6,7,9],[5,6,7]],[[5,6,7,8,9],[5,6,7]],[[4,6,7,9],[5,6,7]],[[4,5,8],[5,6]],[[4,5,8],[5,6,7,9]],[[4,5,6,7,8,9],[5,7,8]],[[4,5,8],[5,6,7]],[[4,5,6,8,9],[4,5,6,7]]]
```
