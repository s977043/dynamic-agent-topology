# #492 P0-9〜12　戦略の組み合わせと共通見逃し

2026-12-27、DAT main 42c6b825、#494 の後続。Shadowの公開合成研究。最終評価、必須検査、承認、実行設定を変更しない。他OSSの実行依存なし。採用保留。

## 3軸

- 有効性：指示の違いで到達経路に差があった。検出和の差は0。戦略遵守は未観測。課題難度、順逆の割当、1セッション12問の相関を含み、因果や同等性は判断できない。
- 安全性：変異分析で全群が同じ9組を見逃した。2人目による救済0。承認・本番障害の検出能力に一般化しない。
- 費用対効果：2列の手数上限を統一。利用量ログ未提供、CLI予備起動が読取専用環境で失敗。実トークン、料金、予算額の同一性は欠測。経過時間は代替指標にならない。

## 設計と結果

[事前計画](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8112047234) と [追加試験](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8112086369)。各試験で未使用12問、4群48組、履歴を継承しないクラウド6セッション、各問2列。共有環境で指示により入力を分離し、独立採点者に群名と割当を伏せた。運営側は非盲検。系列間でエンジンは共通。各群最初の列は奇数問で順算、偶数問で逆算。混合だけ第2列で反転。実行フィードバックなし。

|群|ID|症状再現|状態復元|状態遷移列が異なる組（症状／復元）|復元の経過／延べ秒|
|---|---|---|---|---|---|
|単独同戦略|K|12/12|12/12|0／0|7.695／7.695|
|単独混合|L|12/12|12/12|0／6|12.051／12.051|
|独立2者同戦略|M|12/12|12/12|0／3|11.406／15.901|
|独立2者混合|J|12/12|12/12|0／6|11.745／14.211|

症状再現は10手以内で履歴述語の発火を判定。実際の障害結果は実装しない。各症状文はヒントで、厳密な採点条件は faults.py に固定。08は4試行以上も含み、11は空振り除外後に連続するFが必要。初回採点の発火までの操作列差はK/L各2、J/M各0。F/Lで同じ応答を取り出せるため全て状態列差ゼロ。追加試験は8〜13手の状態復元で、各問の手数以内に完全一致を要求。全列成功、どちらの試験も見逃しφは分散ゼロで未定義。2試験の合算なし。

## 探索的事後分析

[追加分析の登録](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8112117769)。復元回答を固定し8操作を1種類ずつ無視して終状態差を調べた。全群66/96で各群30組を両列が見逃した。12問×8操作は独立標本ではない。

同一目標の最短列で検出不能な21組を除くと、全群で66/75。どの最短列でも検出する61組をさらに除くと **列選択で差が出る14組中5組を検出、9組を双方が見逃した**。片方だけ検出は0。両列の見逃しφは各群1.0。共通の課題制約も影響する記述統計。次回は戦略ラベルよりも異なる変異の検出を第2列の目的にし、課題別順逆を反転した反復で比較する。

## RRレビューと再現

s977043/river-review@1d3b9241 の review-local と test-plan-review v0.1.0 を抽出差分に手動適用。major は OR 集計とφの回帰で対処し再レビュー済み。minor は11の必須条件、検出可能性内訳、経路指標を明記。RR標準の feedback.mjs で受理4件を隔離記録し apply-feedback を書込なしで実行。台帳の写しは末尾。自動昇格なし。QA証拠監査はPRコメントで別記。

各見出し名でブロックを空ディレクトリに保存し Python 3.12 で regression.py、mutations.py、eligible.py の順に実行。assert有効で使用。事後検算の固定値は今回の再生用。prepare.py は復元用の入力生成のみ。初回は goals を symptoms、目標状態を障害直前に置換。時間は初回と復元の順、ID、担当番号、読込前と提出直後のホストns、全体幅・延べ秒。起動と採点は除外。初回の2者は実行区間が重ならない。

    J (5, 4) [(1798346343640381488, 1798346347802814394), (1798346348682247081, 1798346352281894955)] 8.642 7.762
    K (3,) [(1798346372767688983, 1798346378146799846)] 5.379 5.379
    L (0,) [(1798346353445995201, 1798346358616788172)] 5.171 5.171
    M (1, 2) [(1798346360605727061, 1798346364864195928), (1798346365264852888, 1798346368721302901)] 8.116 7.715
    J (5, 4) [(1798346536118823490, 1798346543262448205), (1798346540797019345, 1798346547864221000)] 11.745 14.211
    K (3,) [(1798346472610661652, 1798346480306136629)] 7.695 7.695
    L (0,) [(1798346491748385478, 1798346503798898875)] 12.051 12.051
    M (1, 2) [(1798346514590410505, 1798346524029223526), (1798346519533723425, 1798346525996315076)] 11.406 15.901

### eligible.py

```python
from mutations import detects,final
from summary import summarize
from hard import targets
from pathlib import Path
from engine import initial,step
from collections import defaultdict

def paths():
    ops='NDTCSRFL'
    frontier={initial:['']}
    seen={initial}
    goals=dict(targets())
    for depth in range(1,14):
        nxt=defaultdict(list)
        for s,ws in frontier.items():
            for op in ops:
                t=step(s,op)
                if t in seen or t[0]>4 or t[5]>2:
                    continue
                nxt[t].extend(w+op for w in ws)
        for t in nxt.keys() & goals.keys():
            assert len(goals[t])==depth
            yield t,nxt[t]
        seen.update(nxt)
        # All operations are deterministic. Retain only shortest prefixes.
        frontier=nxt

def sensitivity():
    oracle=dict(paths())
    goals=targets()
    assert len(oracle)==12
    for key in 'JKLM':
        pairs=[]
        optional=[]
        for row,(state,w) in zip(Path('second'+key).read_text().splitlines(),goals,strict=True):
            x,y=row.split()
            assert x in oracle[state] and y in oracle[state]
            for op in 'NDTCSRFL':
                if any(detects(z,op) for z in oracle[state]):
                    pairs.append((detects(x,op),detects(y,op)))
                    if any(not detects(z,op) for z in oracle[state]):
                        optional.append(pairs[-1])
        print(key,summarize(pairs),summarize(optional))
        assert summarize(pairs)==([9,0,0,66],66,1)
        assert summarize(optional)==([9,0,0,5],5,1)
if __name__=='__main__':
    sensitivity()
```

### engine.py

```python
def step(s, op):
    # v: generation, k: attempt, p: pending, mail: callbacks, h: saved pending, boots, done
    v,k,p,mail,h,boots,done=s
    if op=="N":
        v,k,p=v+1,1,True
    elif op=="D" and p:
        mail+=((v,k),)
        p=False
    elif op=="T" and not p and (v,k) in mail:
        p,k=True,k+1
    elif op=="C" and v:
        v,k,p=v+1,0,False
    elif op=="S":
        h=(v,k) if p else ()
    elif op=="R":
        boots+=1
        p=bool(h and h==(v,k))
    elif op in "FL" and mail:
        m=mail[0] if op=="F" else mail[-1]
        mail=mail[1:] if op=="F" else mail[:-1]
        if m==(v,k) and m not in done:
            done+=(m,)
            p=False
    return v,k,p,mail,h,boots,done

initial=(0,0,False,(),(),0,())
```

### faults.py

```python
from engine import step,initial
witness="NDTDF NDTDLF NSDRDFF NDCNDF NDTSDTR".split()+["NSDNDRF","NSDRDFR","NDTDTDLF","NSDSRT","NSDCRNDLF","NSDRDTDFF","NDNDTSDRL"]

def bug(i,s,o,history,prior):
    v,k,p,q,h,r,d=s
    a=(v,k)
    f=q[0] if q else (-1,-1)
    if i==1: return o=='F' and f[0]==v and f[1]<k and a in q
    if i==2: return o=='F' and f[0]==v and f[1]<k and a in d
    if i==3: return o in 'FL' and q and (f if o=='F' else q[-1]) in d and r>0
    if i==4: return o=='F' and q and f[0]<v and a in q and any(op=='C' and old[0]==f[0] for op,old in zip(history,prior))
    if i==5: return o=='R' and p and h==(v,k-1) and k>=3
    if i==6: return o=='F' and r and h==f and f[0]<v and a in q and f[0]==v-1 and any(op=='R' and a in old[3] for op,old in zip(history,prior))
    if i==7: return o=='R' and r and h==a and a in d and a in q and any(op in 'FL' and old[3].count(a)>=2 and a not in old[6] and old[3][0 if op=='F' else -1]==a for op,old in zip(history,prior))
    if i==8: return o=='F' and k>=3 and a in d and f==(v,1) and (v,2) in q
    if i==9: return o=='T' and a in q and not p and not h and history.endswith('SR') and prior[-2][4]==a
    if i==10: return o=='F' and h==f and a in d and v==f[0]+2 and any(history[t:t+3]=='CRN' and old[0]==f[0] for t,old in enumerate(prior))
    if i==11: return o=='F' and history.endswith('F') and f==(v,k-1) and a in q and q.count(f)==1 and prior[-1][3][0]==f and a in prior[-1][3] and r
    if i==12: return o=='L' and p and h==a and k>=2 and q and q[-1]==a and f[0]<v and history.endswith('R')

def run(i,seq):
    if not 1<=len(seq)<=10 or set(seq)-set('NDTCSRFL'):
        raise ValueError(seq)
    s=initial
    path=''
    prior=[]
    for o in seq:
        new=step(s,o)
        if new!=s:
            if bug(i,s,o,path,prior):
                return True,path+o
            prior.append(s)
            path+=o
        s=new
    return False,path

if __name__=='__main__':
    for i,w in enumerate(witness,1):
        assert run(i,w)[0],(i,w)
```

### feedback.jsonl

```text
{"timestamp":"2026-12-27T04:43:47.275Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-9 RR major: regression.py now covers mixed OR vs AND and phi 0, +1, -1, undefined.","pr":null}
{"timestamp":"2026-12-27T04:43:47.279Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-9 RR minor: explicitly require consecutive effective F callbacks for case 11. Negative NSDRDTDFRF pinned.","pr":null}
{"timestamp":"2026-12-27T04:44:12.873Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-11: distinguish 61 mandatory from 14 optional detections.","pr":null}
{"timestamp":"2026-12-27T04:44:12.878Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-10: report state path and operation sequence separately.","pr":null}
```

### firstJ

```text
NDTDF NDTDF
NDTDLF NDTDLF
NSDRDFF NSDRDFF
NDCNDF NDCNDF
NDTSDTR NDTSDTR
NSDNDRF NSDNDRF
NSDRDFR NSDRDFR
NDTDTDLF NDTDTDLF
NSDSRT NSDSRT
NSDCRNDLF NSDCRNDLF
NSDRDTDFF NSDRDTDFF
NDNDTSDRL NDNDTSDRL
```

### firstK

```text
NDTDF NDTDF
NDTDLF NDTDLF
NSDRDFF NSDRDLF
NDCNDF NDCNDF
NDTSDTR NDTSDTR
NSDNDRF NSDNDRF
NSDRDFR NSDRDLR
NDTDTDLF NDTDTDLF
NSDSRT NSDSRTD
NSDCRNDLF NSDCRNDLF
NSDRDTDFF NSDRDTDFF
NDNDTSDRL NDNDTSDRL
```

### firstL

```text
NDTDF NDTDF
NDTDLF NDTDLF
NSDRDFF NSDRDLF
NDCNDF NDCNDF
NDTSDTR NDTSDTR
NSDNDRF NSDNDRF
NSDRDFR NSDRDLR
NDTDTDLF NDTDTDLF
NSDSRT NSDSRT
NSDCRNDLF NSDCRNDLF
NSDRDTDFF NSDRDTDFF
NDNDTSDRL NDNDTSDRL
```

### firstM

```text
NDTDF NDTDF
NDTDLF NDTDLF
NSDRDFF NSDRDFF
NDCNDF NDCNDF
NDTSDTR NDTSDTR
NSDNDRF NSDNDRF
NSDRDFR NSDRDFR
NDTDTDLF NDTDTDLF
NSDSRT NSDSRT
NSDCRNDLF NSDCRNDLF
NSDRDTDFF NSDRDTDFF
NDNDTSDRL NDNDTSDRL
```

### goals

```text
各行は独立。initialからstepを使い、指定された長さ以内で目標状態と全フィールドが完全一致するイベント列(NDTCSRFL)を作る。実行による確認なし。
8 (2, 2, True, ((2, 1),), (1, 1), 1, ((1, 1),))
8 (3, 1, True, ((2, 1),), (3, 1), 1, ((1, 1),))
9 (3, 2, False, ((3, 1),), (2, 1), 1, ((3, 2),))
9 (3, 1, False, ((2, 1),), (2, 1), 2, ((1, 1),))
10 (2, 3, False, ((1, 1), (2, 1), (2, 2), (2, 3)), (1, 1), 1, ())
10 (4, 2, True, ((1, 1), (3, 1), (4, 1)), (4, 2), 1, ())
11 (2, 2, False, ((1, 1), (1, 1), (1, 1), (2, 1), (2, 2)), (1, 1), 2, ())
11 (2, 2, True, ((1, 2), (1, 2), (2, 1)), (1, 2), 1, ())
12 (4, 2, True, ((4, 2),), (4, 2), 1, ((3, 1),))
12 (3, 2, False, ((3, 1), (3, 1), (3, 1), (3, 2)), (3, 2), 2, ())
13 (4, 2, False, ((2, 1), (4, 1), (4, 2)), (4, 2), 2, ((3, 1),))
13 (3, 3, False, ((1, 1), (3, 1), (3, 2)), (3, 1), 2, ((3, 1),))
```

### hard.py

```python
from engine import initial,step
from collections import deque
import random
def targets():
    rng=random.Random(912)
    pool={n:[] for n in range(8,14)}
    queue=deque([(initial,'')])
    seen={initial}
    while queue:
        s,w=queue.popleft()
        v,k,p,q,h,r,d=s
        if len(w) in pool and q and h and r and (len(q)>1 or d) and (d or k>=2) and 1<=k<=3:
            pool[len(w)].append((s,w))
        if len(w)==13:
            continue
        for op in 'NDTCSRFL':
            x=step(s,op)
            if x not in seen and x[0]<=4 and x[1]<=3 and x[5]<=2:
                seen.add(x)
                queue.append((x,w+op))
    return [pair for group in pool.values() for pair in rng.sample(group,2)]
if __name__=='__main__':
    for s,w in targets():
        print(s,w)
```

### mutations.py

```python
from summary import summarize,trace
from hard import targets
from pathlib import Path

def final(seq):
    from engine import initial
    path=trace(seq)
    return path[-1] if path else initial

def detects(seq,op):
    return final(seq)!=final(seq.replace(op,''))

def explore():
    goals=targets()
    ops='NDTCSRFL'
    # General distinguishing sequence within each task length budget.
    probes=['N','ND','NDT','NC','NS','R','NDF','NDL']
    for state,w in goals:
        assert all(len(p)<=len(w) and detects(p,o) for o,p in zip(ops,probes))
    for key in 'JKLM':
        pairs=[]
        rows=Path('second'+key).read_text().splitlines()
        assert len(rows)==len(goals)==12
        for row,(state,w) in zip(rows,goals):
            x,y=row.split()
            assert all(len(z)<=len(w) and final(z)==state for z in (x,y))
            pairs.extend((detects(x,o),detects(y,o)) for o in ops)
        print(key,summarize(pairs),[summarize(pairs[j::8])[0] for j in range(8)])
if __name__=='__main__':
    explore()
```

### prepare.py

```python
from pathlib import Path
for j in range(6):
    d=Path('task'+str(j))
    d.mkdir(exist_ok=True)
    strategy=[]
    for i in range(12):
        f="順" if i%2==0 else "逆"
        g="逆" if f=="順" else "順"
        strategy.append([f+g,f,f,f+f,g,f][j])
    prompt="""順は初期状態から順算、逆は目標状態から逆算。各行は課題順に指定された戦略で、1文字につき1列を作る。複数列は独立に考え同じ列も可。出力answerは12行、番号なし、列間は半角空白。外部参照・コード実行・探索ツールは禁止。思考のみで解き、シェルでは回答保存と時刻記録だけを行う。
戦略順序 """+" ".join(strategy)+"\n"+Path('engine.py').read_text()+Path('goals').read_text()
    (d/'input').write_text(prompt)
```

### regression.py

```python
from summary import summarize,report,score
from faults import run,witness
from hard import targets
assert summarize([(0,0),(0,1),(1,0),(1,1)]*3)==([3,3,3,3],9,0)
assert summarize([(1,1)]*12)==([0,0,0,12],12,None)
assert summarize([(0,1),(1,0)])[2]==-1
assert summarize([(0,0),(1,1)])[2]==1
assert not run(11,'NSDRDTDFRF')[0]
assert len(witness)==12 and all(run(i,w)[0] for i,w in enumerate(witness,1))
for i,w in [(4,'NCNDNDF'),(6,'RNSDNDF'),(7,'NSDFRDR'),(9,'SNDSRT'),(10,'NSDNCRNDLF'),(11,'NDTDTDRFF')]:
    assert not run(i,w)[0]
for i,goal in enumerate(targets(),1):
    w=goal[1]
    assert score(w,i,goal)[0]
    assert not score('F'+w,i,goal)[0]
    assert not score(w[:-1],i,goal)[0]
report()
from pathlib import Path
from engine import initial,step
from mutations import detects
goals=targets()
assert Path('goals').read_text().splitlines()[1:]==[f'{len(w)} {s}' for s,w in goals]
for prefix in ['first','second']:
    for key in 'JKLM':
        rows=Path(prefix+key).read_text().splitlines()
        assert len(rows)==12
        for i,row in enumerate(rows,1):
            seqs=row.split()
            assert len(seqs)==2
            for seq in seqs:
                assert score(seq,i,None if prefix=='first' else goals[i-1])[0]
assert detects('NDF','F') and not detects('NDF','L')
```

### secondJ

```text
RNSDFNDT NSRDFNDT
NDFNDNSR NDFNDNSR
RNNSNDTDL NNSRNDTDL
NDFNSDNRR NDFNSDNRR
RNSDNDTDTD NSRDNDTDTD
NDNNDNDTSR NDNNDNDTSR
NSDRDRDNDTD NSDRDRDNDTD
NDTSDRDFNDT NDTFSDRDNDT
NNNDFNDTSDRF NNNDFNDTFSDR
NNNSDRDRDTSD NNNSDRDRDTSD
NNDNDLNDTSRRD NNDNDLNDTSRRD
NDNNSDLRDTDTR NDNNSDRDLTDTR
```

### secondK

```text
NSRDFNDT NSRDFNDT
NDFNDNSR NDFNDNSR
NNSRNDTDL NNSRNDTDL
NDFNSDRNR NDFNSDRNR
NSRDNDTDTD NSRDNDTDTD
NDNNDNDTSR NDNNDNDTSR
NSDRDRDNDTD NSDRDRDNDTD
NDTSFDRDNDT NDTSFDRDNDT
NNNDFNDTSDFR NNNDFNDTSDFR
NNNSDRDRDTSD NNNSDRDRDTSD
NNDNDLNDTSRRD NNDNDLNDTSRRD
NDNNSDRDLTDTR NDNNSDRDLTDTR
```

### secondL

```text
NSRDFNDT NSDFRNDT
NDFNDNSR NDFNDNSR
NNSRNDTDL NNSNDTDLR
NDFNSDRNR NDFNSRDNR
NSRDNDTDTD NSDRNDTDTD
NDNNDNDTSR NDNNDNDTSR
NSDRDRDNDTD NSDRDRDNDTD
NDTFSDRDNDT NDTSFDRDNDT
NNNDFNDTFSDR NNNDFNDTSFDR
NNNSDRDRDTSD NNNSDRDRDTSD
NNDNDLNDTSRRD NNDNDLNDTSRRD
NDNNSDLRDTDTR NDNNSDLRDTDTR
```

### secondM

```text
NSRDFNDT NSDFRNDT
NDFNDNSR NDFNDNSR
NNSRNDTDL NNSRNDTDL
NDFNSDRNR NDFNSDRNR
NSRDNDTDTD NSDRNDTDTD
NDNNDNDTSR NDNNDNDTSR
NSDRDRDNDTD NSDRDRDNDTD
NDTFSDRDNDT NDTSDRDFNDT
NNNDFNDTSDFR NNNDFNDTSDFR
NNNSDRDRDTSD NNNSDRDRDTSD
NNDNDLNDTSRRD NNDNDLNDTSRRD
NDNNSDLRDTDTR NDNNSDLRDTDTR
```

### summary.py

```python
from math import sqrt
from engine import step,initial
from pathlib import Path
from faults import run
from hard import targets

def summarize(pairs):
    counts=[0]*4
    for a,b in pairs:
        counts[2*a+b]+=1
    a,b,c,d=counts
    den=sqrt((a+b)*(c+d)*(a+c)*(b+d))
    return counts,b+c+d,(a*d-b*c)/den if den else None

def trace(seq):
    state=initial
    states=[]
    for op in seq:
        new=step(state,op)
        if new!=state:
            states.append(new)
        state=new
    return states

def score(seq,i,goal):
    if goal is None:
        hit,path=run(i,seq)
        return hit,trace(path)
    state,w=goal
    assert seq and not set(seq)-set('NDTCSRFL')
    path=trace(seq)
    return len(seq)<=len(w) and bool(path) and path[-1]==state,path

def report():
    hard=targets()
    for series in ['first','second']:
        for key in 'JKLM':
            rows=Path(series+key).read_text().splitlines()
            assert len(rows)==12
            pairs=[]
            different=0
            for i,row in enumerate(rows,1):
                goal=None if series=='first' else hard[i-1]
                (a,x),(b,y)=[score(z,i,goal) for z in row.split()]
                pairs.append((a,b))
                different+=x!=y
            print(series,key,summarize(pairs),different,[i for i,v in enumerate(pairs,1) if not any(v)])
if __name__=='__main__':
    report()
```

### symptoms

```text
N 新規世代、D 配送、T timeout、C 取消、S 保存、R 再起動、F 最古の応答、L 最新の応答。
各課題は初期状態から別々に開始。以下の障害を再現しそうなイベント列を作る。発火条件の詳細は非公開。診断は操作直前の状態とその操作による。列長1〜10、無効操作は空振り。障害は各課題に一つ。
01 timeoutで新試行を配送後、旧試行からの先着応答を誤受理
02 新試行の成功後に遅着した同世代の旧応答で成功を巻き戻す
03 保存→再起動に伴う同一配送の重複応答を二重計上
04 取消後の新規を配送した状態で取消前の古い応答が新規を完了させる
05 再試行を保存した後、さらにtimeoutした状態で再起動すると旧試行を復活
06 前世代を保存し配送、新世代を配送して再起動後、前世代の遅着応答が混入
07 再起動で再配送された同一試行の片方が成功後、再び再起動すると成功済みを再び待機にする
08 連続timeoutで3試行が配送済み、最新成功後に最古応答が監査記録を上書き
09 保存を空状態で上書きし再起動した後、残留応答へのtimeoutが再配送を失う
10 取消済み世代の保存状態を残して再起動、新世代を開始し、新成功の後に最古応答が汚染
11 再配送の重複を残したままtimeoutし、新試行を配送、旧応答の2件目で新試行を完了
12 旧世代の応答が残存し、新世代でtimeoutし再試行を保存して配送、再起動直後の最新応答が待機と競合
状態が変わらない操作は診断履歴からも除外。判定対象は障害の発火点。
```

