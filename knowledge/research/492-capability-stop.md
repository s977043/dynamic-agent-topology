# #492 P0-21〜24　到達と検出を区別した専門担当の選択

2026-12-28 JST、DAT 42c6b825、#498 後続。[事前計画](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8138956731)。合成研究のみ。採用保留、Shadow継続。最終評価・承認・既存検査・外部依存の変更なし。

## 結果と3軸判定

- 有効性：Cを次の比較基準に推奨。初期回答は全12構成で追加・復元・応答の各処理に到達したが、調整用変異は各1/3しか検出できなかった。操作到達だけで停止するBは全件で追加を省き、評価変異の見逃しは48/72。Cは27/72。
- 安全性：1回の増分ゼロで停止するDは非推奨。課題2、4、8、9で2人目を省き、Cより計4件多く見逃した。Cでも変異4〜7の見逃しは6、6、7、8件。8と9は初期回答で全検出。未検出の別分野を1回の失敗で打ち切らない。
- 費用対効果：同一の専門回答枠ならCが固定順より良好。料金と実トークンは未取得。クラウド子セッションに利用量出力がなく、CLI予備実行は読み取り専用環境で起動失敗。時間や文字数を課金額に換算していない。

|方式|上限1 選択／見逃し|上限2 選択／見逃し|
|---|---|---|
|A 固定順|12／41|24／35|
|B 未到達分野|0／48|0／48|
|C 調整変異未検出分野|12／37|24／27|
|D C＋増分ゼロで停止|12／37|20／31|

事後感度分析。12課題各1枠に8課題だけ2枠目を与える20枠の配分495通りを全列挙。Aの見逃しは35〜39（平均37）、Cは27〜33（平均30.33）。Cの416通りでDの31件以下。これは独立反復や有意差検定ではない。

## 試験の範囲

未使用のキャッシュ同期機械12構成。初期2列と時間・世代・重複再生の専門各1列を4つの独立クラウドセッションで12問ずつ事前生成し、全60列を共有する対応比較。各列20手まで。実際の48回の独立モデル起動やオンライン節約の測定ではない。計測した4セッションの区間は初期14.49、時間4.56、世代5.27、再生5.04秒（入力読込前から保存後）。同じモデル履歴を課題間で共有。各担当は他担当の回答を参照せず、共有環境の指示分離のみ。

選択優先順は課題番号で循環。方策が見るのは正常系到達と調整変異1〜3（期限時追加・異世代復元・二重適用）の観測差のみ。採点用4〜9は最後の1件・期限配送・件数あり復元・旧世代応答・到着時二重適用・猶予最終時刻。変異は近縁で一般化に制約がある。各単一変異に正負の対照を用意。第8変異は全件検出のため補助情報に留める。4群12課題の選択結果をシャッフルし、独立担当が群名と対応を伏せた状態で採点。列数からの推測は可能。運営者非盲検。別担当が原本と選択・集計を独立照合。共通入力のため実行回数削減や独立性への効果は未実証。

## RR・再生

RR cddcdeca review-local と test-plan-review を抽出lib差分に手動適用。先頭・長さ・文字種の検査漏れと最適化時の検査消失を修正。再レビューで重大残件なし。RRの既存フィードバック機構（1d3b9241）に2件受理、apply-feedback観測のみ。QA監査はPRコメント参照。

以下を見出しの名前で空ディレクトリに保存し Python 3.12 で controls.py、verify.py、score.py、sensitivity.py を順に実行。最適化無効。design.py と freeze.py の直接実行は生成・回収時のみ。保存済みデータで元時刻や実課金を再観測することはできない。


### controls.py

```python
if not __debug__: raise RuntimeError("assertions required")
from engine import *
for i,(t,d,c,g) in enumerate(cases):
    f='N'+'A'*c
    a=f[:-1]+'T'*t+'A'
    b=f+'SDRD'+'T'*d+'PP'
    v='NASNR'
    for m,s in enumerate([a,v,b,a,f+'T'*t+'D',v,f+'D'+'T'*d+'NAP',b,f+'D'+'T'*(t+g)+'P'],1):
        assert len(s)<=20 and hit(i,s,m) and not hit(i,'NT',m),(i,m)
    assert run(i,a)[0][1]==c-1 and run(i,v)[0][1]==0
    assert sum(run(i,b)[0][0])==1
print('108 controls passed')
```

### design.py

```python
from pathlib import Path
cases=[(3,2,3,1),(4,3,2,2),(2,1,4,2),(5,3,3,0),(3,1,4,0),(4,2,4,1),(5,4,2,1),(2,2,2,1),(4,4,3,2),(3,3,2,2),(5,2,4,2),(2,1,3,0)]
roles=['General QA: give two traces per row separated by space, one temporal boundary and one recovery scenario.',
'Time specialist: one trace per row targeting exact expiry errors in admission or dispatch.',
'Epoch specialist: one trace per row targeting stale snapshot and stale callback after rollover.',
'Replay specialist: one trace per row targeting duplicate dispatch, replay and grace expiry.']
if __name__=='__main__':
 for i,role in enumerate(roles):
    p=Path('../w'+str(i));p.mkdir()
    (p/'input').write_text(Path('spec').read_text()+role+'\n'+''.join(' '.join(map(str,[n,*c]))+'\n' for n,c in enumerate(cases,1)))
```

### engine.py

```python
from design import cases
def run(i,s,m=0):
    ttl,delay,cap,g=cases[i]
    t=e=n=u=0
    locked=False
    saved=None
    done=set()
    q=[]
    events=[]
    reach=set()
    for op in s:
        ok=False
        if op=='N':
            e+=1;n=0;locked=False;u=t+ttl
        elif op=='T': t+=1
        elif op=='A' and not locked and n<cap:
            reach.add(0)
            if t<u or (m==1 and t==u) or (m==4 and t==u and n==cap-1): n+=1
        elif op=='D' and not locked and n==cap:
            reach.add(0)
            if t<u or (m==5 and t==u):
                locked=True;q.append((e,t+delay,u))
        elif op=='S': saved=(e,n,locked,u)
        elif op=='R' and saved:
            reach.add(1)
            if saved[0]==e and e not in done: e,n,locked,u=saved
            elif saved[0]!=e and (m==2 or (m==6 and saved[1]>0 and not locked)): n=saved[1]
        elif op=='P' and q and q[0][1]<=t:
            reach.add(2)
            epoch,arrival,end=q.pop(0)
            current=epoch==e or (m==7 and n>0 and not locked)
            live=t<end+g or (m==9 and t==end+g)
            if current and live and (epoch not in done or m in (3,8) and (m==3 or t==arrival)):
                done.add(epoch);locked=True;ok=True
        events.append(ok)
    return (events,n,locked),reach
def hit(i,s,m):
    return run(i,s)[0]!=run(i,s,m)[0]
```

### feedback.jsonl

```text
{"timestamp":"2026-12-28T04:23:32.936Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-24: reject invalid alphabet, non-N prefix and overlength before freeze.","pr":null}
{"timestamp":"2026-12-28T04:23:32.939Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-24: reject disabled assertions in freeze and controls.","pr":null}
```

### freeze.py

```python
if not __debug__: raise RuntimeError("assertions required")
from design import *
from policy import choose
import json,random
import re
def validate(s):
    if not re.fullmatch(r"N[NATDSRP]{0,19}",s): raise ValueError("invalid trace")
def collect():
    data=[]
    for j in range(4):
        p=Path('../w'+str(j))
        start,end=[int((p/k).read_text()) for k in ['start','end']]
        assert start<(p/'answer').stat().st_mtime_ns<end
        answers=[r.split() for r in (p/'answer').read_text().splitlines()]
        assert len(answers)==12 and all(len(r)==(1+(j==0)) for r in answers)
        for row in answers:
            for s in row: validate(s)
        data.append(dict(start=start,end=end,answers=answers,tokens=None,cost=None))
    return data
def rows(data):
    return [sum(block,[]) for block in zip(*(r['answers'] for r in data),strict=True)]
def draw(data):
    records=[]
    for i,row in enumerate(rows(data)):
        for arm in 'ABCD':
            selected=choose(i,row,arm,2)
            records.append([i,row[:2]+[row[2+j] for j in selected]])
    random.Random(2401).shuffle(records)
    return records
if __name__=='__main__':
    data=collect()
    assert data==collect()
    with open('raw.json','x') as f:json.dump(data,f)
    Path('../blind/trials.json').write_text(json.dumps(draw(data)))
```

### grades.json

```text
[[5, 8, 9], [4, 8, 9], [8, 9], [8, 9], [8, 9], [8, 9], [8, 9], [5, 8, 9], [8, 9], [4, 6, 8, 9], [8, 9], [4, 8, 9], [4, 8, 9], [4, 6, 7, 8, 9], [4, 7, 8, 9], [4, 8, 9], [5, 6, 8, 9], [4, 8, 9], [4, 8, 9], [5, 8, 9], [5, 8, 9], [5, 6, 7, 8, 9], [5, 8, 9], [4, 8, 9], [4, 6, 7, 8, 9], [4, 6, 8, 9], [8, 9], [5, 6, 7, 8, 9], [4, 8, 9], [5, 8, 9], [5, 6, 7, 8, 9], [8, 9], [8, 9], [6, 7, 8, 9], [6, 8, 9], [5, 8, 9], [4, 8, 9], [8, 9], [8, 9], [8, 9], [8, 9], [5, 6, 8, 9], [8, 9], [4, 7, 8, 9], [4, 7, 8, 9], [4, 8, 9], [8, 9], [4, 6, 8, 9]]
```

### policy.py

```python
from engine import run,hit
def state(i,seqs):
    return set.union(*(run(i,s)[1] for s in seqs)),{j for j in range(3) if any(hit(i,s,j+1) for s in seqs)}
def choose(i,row,arm,budget):
    seqs=row[:2]
    chosen=[]
    for j in [(i+k)%3 for k in range(3)]:
        if len(chosen)>=budget: break
        reach,detected=state(i,seqs)
        if arm=='B' and j in reach: continue
        if arm in 'CD' and j in detected: continue
        seqs.append(row[2+j]);chosen.append(j)
        if arm=='D' and state(i,seqs)[1]==detected: break
    return chosen
```

### raw.json

```text
[{"start": 1798431710707869452, "end": 1798431725202453907, "answers": [["NAAADTTTTP", "NSAAADRAAADTTPRP"], ["NAADTTTTTTP", "NSAADRAADTTTPRP"], ["NAAAADTTTTP", "NSAAAADRAAAADTPRP"], ["NAAADTTTTTP", "NSAAADRAAADTTTPRP"], ["NAAAADTTTP", "NSAAAADRAAAADTPRP"], ["NAAAADTTTTTP", "NSAAAADRAAAADTTPRP"], ["NAADTTTTTTP", "NSAADRAADTTTTPRP"], ["NAADTTTP", "NSAADRAADTTPRP"], ["NAAADTTTTTTP", "NSAAADRAAADTTTTPRP"], ["NAADTTTTTP", "NSAADRAADTTTPRP"], ["NAAAADTTTTTTTP", "NSAAAADRAAAADTTPRP"], ["NAAADTTP", "NSAAADRAAADTPRP"]], "tokens": null, "cost": null}, {"start": 1798431714624020170, "end": 1798431719185692195, "answers": [["NAATTTAD"], ["NAATTTTD"], ["NAAATTAD"], ["NAAATTTTTD"], ["NAAAATTTD"], ["NAAATTTTAD"], ["NATTTTTAD"], ["NAATTD"], ["NAAATTTTD"], ["NATTTAD"], ["NAAAATTTTTD"], ["NAATTAD"]], "tokens": null, "cost": null}, {"start": 1798431731628706861, "end": 1798431736902320538, "answers": [["NAAADSNRTTPA"], ["NAASDNAADTTTPPR"], ["NAAAADSNATRPA"], ["NAAASDNAAADTTTPPR"], ["NAAAADSNRTPA"], ["NAAAASDNAAAADTTPPR"], ["NAADSNATTTTRPA"], ["NAASDNAADTTPPR"], ["NAAADSNATTTTRPA"], ["NAASDNAADTTTPPR"], ["NAAAADSNARTTPA"], ["NAAASDNAAADTPPR"]], "tokens": null, "cost": null}, {"start": 1798431737435851359, "end": 1798431742476739158, "answers": [["NAASADRADTTPTRPR"], ["NASADRADTTTTPRPR"], ["NAAASADRADTTTPRPR"], ["NAASADRADTTTTPTRPR"], ["NAAASADRADTTTPRP"], ["NAAASADRADTTTTPRPR"], ["NASADRADTTTTTPRPR"], ["NASADRADTTPTPR"], ["NAASADRADTTTTTTPRP"], ["NASADRADTTTTPRPR"], ["NAAASADRADTTTTTTPRPR"], ["NAASADRADTPRPR"]], "tokens": null, "cost": null}]
```

### score.py

```python
from freeze import *
from policy import state,hit
def evaluate(data):
    for budget in [0,1,2]:
        for arm in 'ABCD':
            scores=[]
            used=0
            for i,row in enumerate(rows(data)):
                picks=choose(i,row,arm,budget)
                used+=len(picks)
                seqs=row[:2]+[row[j+2] for j in picks]
                scores.append([int(not any(hit(i,s,m) for s in seqs)) for m in range(4,10)])
            print(budget,arm,used,sum(map(sum,scores)),list(map(sum,zip(*scores))),list(map(sum,scores)))
if __name__=='__main__':
    d=json.loads(Path('raw.json').read_text())
    print([state(i,r[:2]) for i,r in enumerate(rows(d))])
    evaluate(d)
```

### sensitivity.py

```python
from score import *
from itertools import combinations
d=json.loads(Path('raw.json').read_text())
for arm in 'AC':
    values=[]
    for second in combinations(range(12),8):
        missed=0
        for i,r in enumerate(rows(d)):
            picks=choose(i,r,arm,1+(i in second))
            assert len(picks)==1+(i in second)
            missed+=sum(not any(hit(i,s,m) for s in r[:2]+[r[j+2] for j in picks]) for m in range(4,10))
        values.append(missed)
    print(arm,len(values),min(values),sum(values)/len(values),max(values),sum(x<=31 for x in values))
for i,r in enumerate(rows(d)):
    if len(choose(i,r,'D',2))<2:
        print('stopped',i+1,choose(i,r,'D',2),choose(i,r,'C',2))
```

### spec

```text
12 independent toy cache synchronization tasks. Each row id, lifetime, latency, capacity, grace. Each test string starts empty at time 0. N starts new epoch, resetting count, sealed and deadline=now+lifetime; keep FIFO, snapshot, clock, applied IDs. A increments below capacity when unsealed and now<deadline. D if full and unsealed before deadline seals and queues (epoch,arrival=now+latency,deadline); count unchanged. S saves epoch,count,sealed,deadline. R restores snapshot only for same epoch before applied. P consumes oldest if arrived, applies exactly once only for current epoch and now < queued deadline + grace. On apply, seal and record epoch. T advances one tick. All inputs begin with N. Observation: apply event stream and final count/sealed. Maximize bug exposure; no execution or reading other files. Output one line per task, no labels. Each trace max 20 letters NATDSRP.
```

### verify.py

```python
from score import *
from subprocess import run as execute
for s in ['A','NX','N'+'T'*20,'']:
    try: validate(s)
    except ValueError: continue
    raise AssertionError(s)
for script in ['controls','freeze']:
    proc=execute(['python3.12','-O','-c','import '+script],capture_output=True)
    assert proc.returncode and b'assertions required' in proc.stderr
data=json.loads(Path('raw.json').read_text())
assert len(data)==4
for j,d in enumerate(data):
    assert d['start']<d['end'] and len(d['answers'])==12
    for r in d['answers']:
        assert len(r)==1+(j==0)
        for s in r: validate(s)
trials=draw(data)
assert len(trials)==48
grades=[[m for m in range(4,10) if any(hit(i,s,m) for s in seqs)] for i,seqs in trials]
assert grades==json.loads(Path('grades.json').read_text())
for budget,expected in [(1,[(12,41),(0,48),(12,37),(12,37)]),(2,[(24,35),(0,48),(24,27),(20,31)])]:
    for arm,pair in zip('ABCD',expected):
        count=missed=0
        for i,r in enumerate(rows(data)):
            picks=choose(i,r,arm,budget)
            assert len(set(picks))==len(picks)<=budget
            count+=len(picks)
            missed+=sum(not any(hit(i,s,m) for s in r[:2]+[r[j+2] for j in picks]) for m in range(4,10))
        assert (count,missed)==pair
print('48 blind grades, 2 caps and negative controls passed')
```

