# #492 P0-13〜16　失敗仮説の分担と共通見逃し

2026-12-27 JST、DAT 42c6b825、#495 後続。[事前登録](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8112302922)。公開合成研究、Shadow、採用保留。最終評価・承認・合否変更なし。他OSSへの実行依存なし。

|群・匿名ID|共通見逃し|右だけ検出|左だけ検出|両検出|検出和|φ|区間幅計秒|延べ秒|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|A 単独同仮説 W|59|5|8|0|13|−0.097|19.230|19.230|
|B 単独分担 X|52|9|11|0|20|−0.161|15.009|15.009|
|C 2者同仮説 Q|56|7|4|5|16|0.394|26.486|37.885|
|D 2者分担 Z|48|13|11|0|24|−0.199|31.212|32.800|

## 3軸判断

- 有効性：2者で時間境界Hと世代・復旧Vを分担すると共通見逃しが8件減少（6課題改善、4同数、2悪化）。単独2案でも7件減少（7改善、5同数）。人数による分担効果の差は1件。Bを次の比較基準にする。
- 安全性：Dも48/72を両者が見逃した。M1は全群全滅。C→Dの純減はM2とM6に集中し、M5は悪化。次はM1・M3・M5の反例を別々に担当させ、新規実装で再検証する。
- 費用対効果：DはBより4件多く検出（4改善、7同数、1悪化）、延べ時間は約2.19倍。入力読込前〜提出のホストnsを各ブロック最初の開始〜最後の終了で合算した幅と、担当別延べを区別。起動・採点除外。利用ログ未提供のためトークンと課金はnull。等予算の優位性不明。

|各12件での共通見逃し|A|B|C|D|
|---|---:|---:|---:|---:|
|M1 期限時の追加|12|12|12|12|
|M2 応答期限境界|7|3|8|3|
|M3 期限時の配送|11|12|12|11|
|M4 古い保存件数の混入|12|12|9|9|
|M5 旧世代応答の誤受理（複合緩和）|12|12|11|12|
|M6 重複応答の二重計上|5|1|4|1|

## 方法

新規の非同期状態機械1種、3ファミリー×4構成。4群48組96列（各16操作以内、無効0）。各構成6変異を個別に適用、全イベントと最終件数・フラグ・合計のいずれかの差で検出。全72組に陽性・陰性対照あり。72独立標本ではない。内部状態経路は各群12/12で異なるが、出力差はA/B/C各12、Dは11。列長だけでも出力差は生じ得る。

奇偶6問ずつ、計12クラウド子セッション。各群の第1案は1,2,3,8,9,12がH、他V。分担時のみ第2案を反転。課題内でH/HとV/Vの両方は試していない。回答者にspecと割当行のみ提示、検査フィードバックなし。履歴非継承、ファイル環境は共有で指示分離。独立採点者に役割と群対応を伏せた。運営者は非盲検。φは記述値で役割自体も相関に影響。

## RRと回収訂正

RR 1d3b9241 review-local と test-plan-review を隔離lib差分に手動適用。初回はjob2最終保存の約2秒前に集約し、Q8左末尾がTからPへ変化。正常OKは1→2、両版とも検出ゼロ。旧Q_initialを保持し、全員終了後に完了記録・時刻・二重読取・凍結データとの一致を確認。最終版で再盲検採点、全群の分割表は不変。完了記録は運営者観測。正常系36境界と出力差も検証。再レビューで重大残件なし。feedback.mjsで4件受理しapply-feedbackを観測実行。QA監査はPRに記録。

## 再生

見出し名でブロックを空ディレクトリに保存しPython 3.12でpreflight.py、freeze16.py、verify16.py、score16.pyを順に実行。最適化無効。verify16は観測値の転記・回帰検査。元ファイル時刻は再観測不可。assign.pyとmask16.pyは実行時用、後者は元ジョブが必要。


### Q

```text
NAADPTPTNAADTTP NAASDPRDTPPTRAD
NAADPTPNAADTTTAP NAASDRDPTTTPRPTP
NAAADPTPTPTPRA NAAASDPRDTTTTPTP
NAAADNAAASDTPPR NAAADNAAASDRTPP
NAASDRDPTTPPRNRA NAADNAASDRDTTPPP
NAAASDRDPTTPPR NAAASDRDTTPRPNRP
NAADNRAADTPTPPR NAASDPRDTPRPTTP
NAADPTTPNAADTTTP NAASDRDPTPTPTTPR
NAASDRDPTPTTPTPA NAASDPRDTTTTPTP
NAAASDRDPTPPR NAAASDRDTPRPNARP
NAAASDRDPTTPPRNA NAAADNAAASDTTPPR
NAAADPTTTTADTP TNAAADPTTTTTPRPA
```

### Q_initial

```text
NAADPTPTNAADTTP NAASDPRDTPPTRAD
NAADPTPNAADTTTAP NAASDRDPTTTPRPTP
NAAADPTPTPTPRA NAAASDPRDTTTTPTP
NAAADNAAASDTPPR NAAADNAAASDRTPP
NAASDRDPTTPPRNRA NAADNAASDRDTTPPP
NAAASDRDPTTPPR NAAASDRDTTPRPNRP
NAADNRAADTPTPPR NAASDPRDTPRPTTP
NAADPTTPNAADTTTT NAASDRDPTPTPTTPR
NAASDRDPTPTTPTPA NAASDPRDTTTTPTP
NAAASDRDPTPPR NAAASDRDTPRPNARP
NAAASDRDPTTPPRNA NAAADNAAASDTTPPR
NAAADPTTTTADTP TNAAADPTTTTTPRPA
```

### W

```text
NADAADPTP NATAADPTPNAATTDP
NTAAADPTTP NAADTTTTPAAD
NAAASDRDPTPTPTP NTAAADPTPTPTP
NAAASDRDTPPR NAAADNAAADTPP
NAASDRDTTPRP NAADSNRAADTTPP
NAAASDRDTPTPPR NAAADNAAADTTPP
NAASDRDTPRP NAADSNAADTPP
NTAAADPTTP NAADTTTTPAAD
NAADPTPTP NAATTDPTPTP
NAAASDRDTPPR NAAADNAAADTPP
NAAASDRDTTPRP NAAADSNAAADTTPP
NAAADTTTTTTP NAAADTTTTTTTP
```

### X

```text
NAADPTPNTAADTAP NAASDRDTPPR
TNAAADPTTTPTAAD NAADNAASDRDTPPPR
NAAADPTPTADTP NAAASDRDTTPPR
NAAASDRDTPPR TNAAAADPTTPTP
NAASDRDTTPPR NTTAADPTADTP
NAAASDRDTPTPPR TNAAADPTPTPTP
NAASDRDTPPR NTAADPTADTP
TNAAADPTPTTPTP NAASDRDTPTPPR
NTTAADPTPTADP NAASDRDTTPPR
NAAASDRDTPPR TNAAADPTPTPAAAD
NAAASDRDTTPPR NTAAADPTPTADP
TNAAADPTTTTTPTP NAAADNAAASDRDTPP
```

### Z

```text
NAADPTPNTAADTPAA NAADNAASDRDTPPPR
NTTAASDPTPRADTP NAADNAASDRDTPPRP
NAAADPTPTTPTAAAD NAAASDRDTTPPRNR
NAAASDRDTPPRAD NAAADPTTPNTTAAAD
NAADNAASDRDTTPPP NAASDRDPTTTTPTPR
NAAASDRDTPTPPR NAAASDRDTPTPTP
NAADNAASDRDTPPPR NAASDRDPTTTPTPR
NTTAASDPTPTPRAD NAASDRDTTPRPNARP
NAADPTPTTTTPAADP NAADNAASDRDTTPPR
NAAASDRDTPPRAD NAAADPTPNAAADTTP
NAAASDRDTTPRPTP NAAASDRDPTTTPTPR
NTTTAAASDPTTTPR NAAASDRDTPRPNARP
```

### assign.py

```python
from pathlib import Path
from system16 import CASES
# A=single same B=single split C=two same D=two split. First role common.
# job IDs carrying one stream per block, positions A B C1 C2 D1 D2
JOBS=[[3,9,7,4,5,1],[10,0,2,8,11,6]]
def rows(job):
    block=next(i for i,v in enumerate(JOBS) if job in v)
    col=JOBS[block].index(job)
    for n in range(1+block,13,2):
        a,b='HV' if n in [1,2,3,8,9,12] else 'VH'
        yield n,[a+a,a+b,a,a,a,b][col]
if __name__=='__main__':
    for j in range(12):
        p=Path('job'+str(j))
        p.mkdir(exist_ok=True)
        p.joinpath('input').write_text(Path('spec').read_text()+''.join(
            ' '.join(map(str,[i,*CASES[i-1],roles]))+'\n' for i,roles in rows(j)))
```

### completed.json

```text
{"source":"operator observation of final session statuses after return","finished":[0,1,2,3,4,5,6,7,8,9,10,11]}
```

### feedback.jsonl

```text
{"timestamp":"2026-12-27T04:58:23.168Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-13 major: retain Q_initial, wait for all sessions, check end stamps and reaggregate final answers twice.","pr":null}
{"timestamp":"2026-12-27T04:58:23.171Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-14 minor: distinguish state traces from observable outputs (Z6).","pr":null}
{"timestamp":"2026-12-27T04:58:23.171Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-15 minor: add independent deadline expected outputs at offsets 0,1,2 across 12 cases.","pr":null}
{"timestamp":"2026-12-27T04:59:12.980Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492: abort standalone aggregation before write on frozen record mismatch.","pr":null}
```

### freeze16.py

```python
"""Run only after all workers have returned. Compare against frozen records."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory

def read_job(folder,j):
    p=folder/f'job{j}'
    done=p/'end'
    stamp=done.read_bytes()
    start=int((p/'start').read_text())
    assert start<int(stamp)
    answer=p/'answer'
    if answer.stat().st_mtime_ns>done.stat().st_mtime_ns:
        raise ValueError('response modified after end')
    content=answer.read_text().splitlines()
    if stamp!=done.read_bytes() or answer.stat().st_mtime_ns>done.stat().st_mtime_ns:
        raise ValueError('unstable snapshot')
    return dict(job=j,start=start,end=int(stamp),responses=content,tokens=None,cost=None)

def freeze(folder,finished):
    if finished!=set(range(12)):
        raise ValueError('pending sessions')
    def snapshot():
        return [read_job(folder,j) for j in range(12)]
    records=snapshot()
    if snapshot()!=records:
        raise ValueError('changed during collection')
    return records

def test():
    with TemporaryDirectory() as tmp:
        try:
            freeze(Path(tmp),set(range(11)))
        except ValueError:
            pass
        else:
            raise AssertionError('incomplete accepted')
        try:
            freeze(Path(tmp),set(range(12)))
        except FileNotFoundError:
            pass
        else:
            raise AssertionError('missing end accepted')

if __name__=='__main__':
    test()
    if Path('job0').exists():
        assert freeze(Path('.'),set(json.loads(Path('completed.json').read_text())['finished']))==json.loads(Path('observed.json').read_text())
```

### mask16.py

```python
import json
from freeze16 import freeze
from assign import JOBS,rows
from pathlib import Path

def collect():
    records=freeze(Path('.'),set(json.loads(Path('completed.json').read_text())['finished']))
    if records != json.loads(Path("observed.json").read_text()):
        raise ValueError("frozen record mismatch")
    out={key:{} for key in 'WXQZ'}
    for block in JOBS:
        groups=[block[:1],block[1:2],block[2:4],block[4:]]
        for key,group in zip('WXQZ',groups):
            for j in group:
                for (n,roles),line in zip(rows(j),records[j]['responses'],strict=True):
                    assert len(line.split())==len(roles)
                    out[key].setdefault(n,[]).extend(line.split())
    for key,items in out.items():
        assert len(items)==12 and all(len(v)==2 for v in items.values())
        Path(key).write_text(''.join(' '.join(items[i])+'\n' for i in range(1,13)))
if __name__=='__main__':
    collect()
```

### observed.json

```text
[
  {
    "job": 0,
    "start": 1798347284286626631,
    "end": 1798347291480148729,
    "responses": [
      "TNAAADPTTTPTAAD NAADNAASDRDTPPPR",
      "NAAASDRDTPPR TNAAAADPTTPTP",
      "NAAASDRDTPTPPR TNAAADPTPTPTP",
      "TNAAADPTPTTPTP NAASDRDTPTPPR",
      "NAAASDRDTPPR TNAAADPTPTPAAAD",
      "TNAAADPTTTTTPTP NAAADNAAASDRDTPP"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 1,
    "start": 1798347310249158261,
    "end": 1798347319189505431,
    "responses": [
      "NAADNAASDRDTPPPR",
      "NAAASDRDTTPPRNR",
      "NAASDRDPTTTTPTPR",
      "NAASDRDPTTTPTPR",
      "NAADNAASDRDTTPPR",
      "NAAASDRDPTTTPTPR"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 2,
    "start": 1798347358338566084,
    "end": 1798347369242319302,
    "responses": [
      "NAADPTPNAADTTTAP",
      "NAAADNAAASDTPPR",
      "NAAASDRDPTTPPR",
      "NAADPTTPNAADTTTP",
      "NAAASDRDPTPPR",
      "NAAADPTTTTADTP"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 3,
    "start": 1798347298031847787,
    "end": 1798347309339582997,
    "responses": [
      "NADAADPTP NATAADPTPNAATTDP",
      "NAAASDRDPTPTPTP NTAAADPTPTPTP",
      "NAASDRDTTPRP NAADSNRAADTTPP",
      "NAASDRDTPRP NAADSNAADTPP",
      "NAADPTPTP NAATTDPTPTP",
      "NAAASDRDTTPRP NAAADSNAAADTTPP"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 4,
    "start": 1798347279903731239,
    "end": 1798347287649806524,
    "responses": [
      "NAASDPRDTPPTRAD",
      "NAAASDPRDTTTTPTP",
      "NAADNAASDRDTTPPP",
      "NAASDPRDTPRPTTP",
      "NAASDPRDTTTTPTP",
      "NAAADNAAASDTTPPR"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 5,
    "start": 1798347303418751906,
    "end": 1798347310430934400,
    "responses": [
      "NAADPTPNTAADTPAA",
      "NAAADPTPTTPTAAAD",
      "NAADNAASDRDTTPPP",
      "NAADNAASDRDTPPPR",
      "NAADPTPTTTTPAADP",
      "NAAASDRDTTPRPTP"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 6,
    "start": 1798347327954064107,
    "end": 1798347338013761019,
    "responses": [
      "NAADNAASDRDTPPRP",
      "NAAADPTTPNTTAAAD",
      "NAAASDRDTPTPTP",
      "NAASDRDTTPRPNARP",
      "NAAADPTPNAAADTTP",
      "NAAASDRDTPRPNARP"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 7,
    "start": 1798347272754080258,
    "end": 1798347282630837127,
    "responses": [
      "NAADPTPTNAADTTP",
      "NAAADPTPTPTPRA",
      "NAASDRDPTTPPRNRA",
      "NAADNRAADTPTPPR",
      "NAASDRDPTPTTPTPA",
      "NAAASDRDPTTPPRNA"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 8,
    "start": 1798347357652538432,
    "end": 1798347367011304855,
    "responses": [
      "NAASDRDPTTTPRPTP",
      "NAAADNAAASDRTPP",
      "NAAASDRDTTPRPNRP",
      "NAASDRDPTPTPTTPR",
      "NAAASDRDTPRPNARP",
      "TNAAADPTTTTTPRPA"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 9,
    "start": 1798347353029729371,
    "end": 1798347360844822577,
    "responses": [
      "NAADPTPNTAADTAP NAASDRDTPPR",
      "NAAADPTPTADTP NAAASDRDTTPPR",
      "NAASDRDTTPPR NTTAADPTADTP",
      "NAASDRDTPPR NTAADPTADTP",
      "NTTAADPTPTADP NAASDRDTTPPR",
      "NAAASDRDTTPPR NTAAADPTPTADP"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 10,
    "start": 1798347333550084282,
    "end": 1798347341472726045,
    "responses": [
      "NTAAADPTTP NAADTTTTPAAD",
      "NAAASDRDTPPR NAAADNAAADTPP",
      "NAAASDRDTPTPPR NAAADNAAADTTPP",
      "NTAAADPTTP NAADTTTTPAAD",
      "NAAASDRDTPPR NAAADNAAADTPP",
      "NAAADTTTTTTP NAAADTTTTTTTP"
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 11,
    "start": 1798347322572902955,
    "end": 1798347329360318805,
    "responses": [
      "NTTAASDPTPRADTP",
      "NAAASDRDTPPRAD",
      "NAAASDRDTPTPPR",
      "NTTAASDPTPTPRAD",
      "NAAASDRDTPPRAD",
      "NTTTAAASDPTTTPR"
    ],
    "tokens": null,
    "cost": null
  }
]
```

### preflight.py

```python
from system16 import CASES,replay
def controls(i):
    f,t,w,d=CASES[i-1]
    full='N'+'A'*w
    return ['N'+'A'*(w-1)+'T'*t+'A', full+'D'+'T'*(t+(f==2))+'P',
            full+'T'*t+'D','NASNR',full+'D'+'T'*d+'NAP',
            full+'SDRD'+'T'*d+'PP']
if __name__=='__main__':
    for i in range(1,13):
        for m,seq in enumerate(controls(i),1):
            assert len(seq)<=16 and replay(i,seq)!=replay(i,seq,m),(i,m)
            assert replay(i,'NT')==replay(i,'NT',m)
```

### score16.py

```python
from system16 import replay,START,step,CASES
from math import sqrt
from pathlib import Path
def valid(s):
    return 1<=len(s)<=16 and set(s)<=set('NATDSRP')

def hits(i,s):
    if not valid(s):
        return set()
    return {m for m in range(1,7) if replay(i,s,m)!=replay(i,s)}

def path(i,s):
    state=START
    result=[]
    for op in s:
        after,_=step(CASES[i-1],state,op)
        if after!=state:
            result.append(after)
        state=after
    return result

def stats(pairs):
    a,b,c,d=[sum(p==target for p in pairs) for target in [(0,0),(0,1),(1,0),(1,1)]]
    den=sqrt((a+b)*(c+d)*(a+c)*(b+d))
    return [a,b,c,d],(a*d-b*c)/den if den else None

def audit(key):
    pairs=[]
    changed=bad=0
    rows=Path(key).read_text().splitlines()
    assert len(rows)==12
    for i,line in enumerate(rows,1):
        x,y=line.split()
        bad+=int(not valid(x))+int(not valid(y))
        changed+=valid(x) and valid(y) and path(i,x)!=path(i,y)
        a,b=hits(i,x),hits(i,y)
        pairs.extend((m in a,m in b) for m in range(1,7))
    misses=[stats(pairs[i:i+6])[0][0] for i in range(0,72,6)]
    print(key,stats(pairs),changed,bad,misses,[stats(pairs[j::6])[0][0] for j in range(6)])
    return misses

if __name__=='__main__':
    a,b,c,d=map(audit,'WXQZ')
    for left,right in [(a,b),(c,d),(a,c),(b,d)]:
        print([sum((x>y)-(x<y)==s for x,y in zip(left,right)) for s in (1,0,-1)])
```

### spec

```text
QA of a toy asynchronous service. Supply ONE adversarial trace per requested role per row. A trace is 1..16 characters NATDSRP (no spaces within). Each trace starts from zero. There are hidden single faults in the program; try to distinguish faulty runs by the complete emitted event history plus final (count,flag,total). No observation of other fields. No expected output needed.
T tick; N replace generation with empty active record, deadline now+ttl; A add one unit up to width before deadline, only flag=0; D dispatch full active record before deadline, clear count and set flag=1, enqueue (generation,now+delay,original deadline). S snapshot generation,count,deadline,flag. R restore those fields only if still same generation and not completed; queue, clock and total never roll back. P poll FIFO head: if ready<=now pop it, otherwise do nothing. A popped head emits OK, increments total and sets flag=2 exactly when same generation, flag!=2 and live. Family 0 live before deadline, family 1 through deadline inclusive, family 2 through deadline+1 inclusive. No other action emits OK. Invalid operations do nothing.
Role H: target clock, deadline, eligibility and boundary faults. Role V: target generation, replay, duplicate and recovery faults. Each role independently maximize distinguishable faults. Same trace allowed. Do not execute, simulate with tools, read other files or ask other agents. Save answer with exactly one line per row, one trace per role letter ordered left to right, separated by one space. No labels.
ID family ttl width delay roles
```

### system16.py

```python
"""One step returns the persistent and volatile state and a user-visible signal."""
# family, ttl, width, delay. 0: seat hold, 1: batch ingest, 2: notification outbox
CASES = [(0,2,2,1),(1,3,2,1),(2,2,3,2),(1,2,3,1),
         (2,3,2,2),(0,3,3,2),(2,2,2,1),(0,4,2,2),
         (1,4,2,2),(0,2,3,1),(1,3,3,2),(2,4,3,1)]
START=(0,0,0,-1,0,None,(),0)

def step(config,state,op,mutation=0):
    family,ttl,width,delay=config
    now,epoch,count,until,flag,saved,queue,total=state
    event='-'
    if op=='T':
        now+=1
    elif op=='N':
        epoch+=1
        count,until,flag=0,now+ttl,0
    elif op=='A' and epoch and not flag:
        if now < until or (mutation==1 and now==until and count==width-1):
            count=min(width,count+1)
    elif op=='D' and count==width and not flag and (now<until or (mutation==3 and now==until)):
        queue+=((epoch,now+delay,until),)
        count=0
        flag=1
    elif op=='S':
        saved=(epoch,count,until,flag)
    elif op=='R' and saved:
        e,c,u,f=saved
        if epoch==e and flag!=2:
            count,until,flag=c,u,f
        elif mutation==4 and e<epoch and c and flag==0 and now<until:
            count=c
    elif op=='P' and queue:
        e,ready,u=queue[0]
        if ready<=now:
            queue=queue[1:]
            valid=(epoch==e and flag!=2)
            if mutation==5 and e!=epoch and count and now<until:
                valid=True
            if family==0:
                live=now<u or (mutation==2 and now==u)
            elif family==1:
                live=now<=u and not (mutation==2 and now==u)
            else:
                live=now<=u+1 and not (mutation==2 and now==u+1)
            if valid and (live or (mutation==5 and e!=epoch)):
                total+=1
                event='OK'
                flag=2
            elif mutation==6 and e==epoch and flag==2 and live:
                total+=1
                event='OK'
    return (now,epoch,count,until,flag,saved,queue,total),event

def replay(case,seq,mutation=0):
    state=START
    events=[]
    for op in seq:
        state,event=step(CASES[case-1],state,op,mutation)
        events.append(event)
    return tuple(events),state[2],state[4],state[-1]
```

### verify16.py

```python
from pathlib import Path
import json
from assign import JOBS,rows
from score16 import valid,hits,stats,audit
from preflight import controls
if not __debug__:
    raise RuntimeError("assertions required")
data=json.loads(Path('observed.json').read_text())
assert [d['job'] for d in data]==list(range(12))
assert sorted(j for block in JOBS for j in block)==list(range(12))
for col,key in enumerate('WXQZ'):
    answer={}
    elapsed=work=0
    for block in JOBS:
        streams=[block[:1],block[1:2],block[2:4],block[4:]][col]
        spans=[]
        for j in streams:
            item=data[j]
            assert item['start']<item['end']
            spans.append((item['start'],item['end']))
            for (i,r),line in zip(rows(j),item['responses'],strict=True):
                assert len(line.split())==len(r)
                answer.setdefault(i,[]).extend(zip(r,line.split()))
        elapsed+=max(y for x,y in spans)-min(x for x,y in spans)
        work+=sum(y-x for x,y in spans)
    assert set(answer)==set(range(1,13))
    for i,line in enumerate(Path(key).read_text().splitlines(),1):
        roles,seqs=zip(*answer[i])
        assert len(roles)==2 and list(seqs)==line.split()
        first='H' if i in [1,2,3,8,9,12] else 'V'
        assert roles[0]==first and (roles[0]!=roles[1])==(key in 'XZ')
        assert all(valid(s) for s in seqs)
    print(key,round(elapsed/1e9,3),round(work/1e9,3))
for i in range(1,13):
    for m,seq in enumerate(controls(i),1):
        assert m in hits(i,seq)
    assert not hits(i,'NT')
assert stats([(0,0),(0,1),(1,0),(1,1)]*3)==([3]*4,0)
assert stats([(0,0),(1,1)])[1]==1
assert stats([(1,0),(0,1)])[1]==-1
assert stats([(0,0)]*12)[1] is None
assert not valid('') and not valid('X') and not valid('T'*17)
for key,expected in zip('WXQZ',[59,52,56,48]):
    assert sum(audit(key))==expected
assert audit('Q')==audit('Q_initial')
from system16 import CASES,replay
for i,(family,ttl,width,delay) in enumerate(CASES,1):
    for offset in range(3):
        seq='N'+'A'*width+'D'+'T'*(ttl+offset)+'P'
        ok=offset<family
        assert replay(i,seq)==(('-',)*(len(seq)-1)+('OK' if ok else '-',),0,2 if ok else 1,int(ok))
for key in 'WXQZ':
    lines=[line.split() for line in Path(key).read_text().splitlines()]
    print(key,'observable differences',sum(replay(i,x)!=replay(i,y) for i,(x,y) in enumerate(lines,1)))
```

