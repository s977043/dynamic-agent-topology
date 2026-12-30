# #492 P0-25〜28　専門担当の追加判断は未知の失敗にも効くか

2026-12-30 JST。#502 後続、[事前計画](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8215125455)。Shadow研究。判定・承認・最終評価・各OSSの依存は変更しない。

## 判定

- 有効性　EがDより異構造の見逃しを減らす仮説は支持されなかった。全48初回回答にC/D/Eを適用すると全件で次の判断が一致した。初回全検出9件、残り39件も増分ありで担当分野を検出。観測差を停止規則の効果に帰属できない。増分ゼロの人工対照だけはCが同分野再試行、Dが停止、Eが別分野に移る。
- 安全性　全群がM8を全件で見逃した。保存済みAあり→A空・Bありで保存し直す→復元する ISMSR で再現可能。M5もDの1件以外で未検出。対照は得点に含めない。Cを比較基準に留め、停止条件の採用を保留する。
- 費用対効果　同じ1列枠ではCが合計51件で最少の見逃し。最大2列ではCとAが異構造で同数。子セッションの利用量・請求額は未取得（null）。CLIの状態DB初期化にも警告が出た。時間・列数はトークンや金額に換算しない。

|群|1列時の近縁／異構造見逃し|最大2列時の使用列|近縁見逃し /36|異構造見逃し /36|読込から保存までの秒数（初回、追加）|
|---|---|---:|---:|---:|---|
|A 固定順|24／32|24|16|30|7.58、8.43|
|C 未検出順|19／32|21|14|30|9.35、6.17|
|D C＋増分ゼロで停止|26／34|21|12|34|6.31、5.70|
|E 未担当かつ未検出を優先、残りなしで停止|25／36|21|14|36|6.00、4.99|

## 手順と限界

合成の二段倉庫12構成（容量2〜4と2〜3、周期3または5）。同一機械のため独立した12種類の業務課題とは扱わない。初期 IIMOTR で調整対象3操作に全到達、検出は全件ゼロ。担当順は課題ごとに循環。各列22手以内。M1〜3は入庫超過・満杯移送での消失・期限処理欠落。M4〜6は同じ操作の別条件。M7〜9は出荷と保存、再保存、期限後復元の交差。難度の事前校正なし。全変異の正負対照を別途確認。

クラウドで群×段階ごとに新規セッションを起動し、初回48列の後に調整結果だけから39列を追加依頼。各セッションで複数課題と役割を処理。8起動で48試行。独立48起動でも専門家ごとの独立プロセスでもない。共有環境で指定ファイルだけを読む指示による分離。担当には群名・変異を渡さず、別の採点担当にはモデルとシャッフルした行だけを渡した。列数から推測可能、運営者は非盲検。方策別回答は未共有で生成差がある。次回は増分ゼロを含む共通初回回答を固定し、別分野に保存履歴を含める。

|担当|列数|M1〜3 検出列数|M4〜6|M7〜9|
|---|---:|---|---|---|
|入庫|40|40,23,37|40,0,33|0,0,0|
|移送|24|1,24,24|1,1,11|0,0,0|
|期限・復元|23|3,3,23|2,0,8|8,0,6|

各担当の対象分野は全列で検出したが、異構造の検出は期限・復元に集中。割付が異なるため能力の因果比較はできない。

## 再生

以下の各ブロックを見出し名で空ディレクトリに保存し Python 3.12 で python report.py を実行。q は engine.batch で照合する入力、a は回答、t は開始・終了のUnix時刻（ns）。番号はECADの順、末尾は段階。scores は盲検採点結果。すべて合成。RRレビューとQAの結果はPRコメントに記録。

### engine.py

```text
from pathlib import Path
import json, random

cases = [(a,b,t) for a in (2,3,4) for b in (2,3) for t in (3,5)]
base = 'IIMOTR'
arms = 'ECAD'
roles = ['inbound overflow','outbound full and transfer','expiry and rollback']
spec = """Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line."""
def run(i,x,m=0):
    if not 1<=len(x)<=22 or set(x)-set('IMOTSR'):
        raise ValueError(x)
    u,v,t=cases[i]
    a=b=k=0
    snap=(0,0)
    out=[]
    reached=set()
    for c in x:
        if c=='I':
            reached.add(1)
            if a<u or m==1: a+=1
            elif m==4 and b: b-=1
        if c=='M':
            reached.add(2)
            if a and b<v: a,b=a-1,b+1
            elif a and m==2: a-=1
            elif not a and b==v and m==5: b-=1
        if c=='O' and b:
            b-=1
            if m==7 and snap[1] and not b: snap=(0,0)
        if c=='T':
            reached.add(3)
            k+=1
            if k%t==0:
                if m!=3: b=0
                if m==6 and a==u: a=0
        if c=='S':
            if m==8 and snap[0] and b and not a: pass
            else: snap=(a,b)
        if c=='R':
            a,b=snap
            if m==9 and k>t and k%t==1 and a and b: a-=1
        out.append((a,b))
    return out,reached

def hits(i,x,ids):
    return {m for m in ids if run(i,x,m)[0]!=run(i,x)[0]}

def choose(i,arm,xs):
    got=set().union(*(hits(i,x,range(1,4)) for x in [base]+xs))
    order=[(i+j)%3+1 for j in range(3)]
    if arm=='A': return order[len(xs)]
    if arm=='D' and xs and not got-hits(i,base,range(1,4)): return None
    if arm=='E' and xs: order=order[1:]
    return next((j for j in order if j not in got),None)

def verify(name, expected):
    if Path(name).read_text().rstrip('\n')!=expected.rstrip('\n'):
        raise ValueError(name)

def batch(n):
    rows=[]
    for z,arm in enumerate(arms):
        work=[]
        for i,conf in enumerate(cases):
            xs=[]
            for r in range(n):
                role=choose(i,arm,xs)
                if role is None: break
                xs.append(read(z,r)[i])
            if len(xs)!=n: continue
            j=choose(i,arm,xs)
            if j: work.append(f"{i} {' '.join(map(str,conf))} {roles[j-1]}")
        verify(f'q{z}{n}',spec+'\n'+'\n'.join(work)+'\n')

def read(z,r):
    lines=Path(f'a{z}{r}').read_text().splitlines()
    d={int(i):x for i,x in map(str.split,lines)}
    if len(d)!=len(lines) or set(d)!={int(s.split()[0]) for s in Path(f'q{z}{r}').read_text().splitlines()[1:]}: raise ValueError()
    for i,x in d.items(): run(i,x)
    return d

def trial(z,i):
    xs=[]
    for r in range(2):
        if choose(i,arms[z],xs) is None: break
        xs.append(read(z,r)[i])
    return [i,base,*xs]

def shuffle():
    keys=[(z,i) for z in range(4) for i in range(12)]
    random.Random(92028).shuffle(keys)
    verify('key',json.dumps(keys))
    verify('rows',json.dumps([trial(*k) for k in keys]))

def controls():
    for i,(u,v,t) in enumerate(cases):
        full='IM'*v
        pos=['I'*(u+1),full+'IM','IM'+'T'*t,'IM'+'I'*(u+1),full+'M',
             'I'*u+'T'*t,'IMSOR','ISM SR'.replace(' ',''),'IMIS'+'T'*(t+1)+'R']
        for m,x in enumerate(pos,1):
            if m not in hits(i,x,[m]) or hits(i,base,[m]): raise ValueError((i,m))
        if run(i,base)[1]!={1,2,3}: raise ValueError(i)
```

### report.py

```text
from engine import *
controls()
times=[[],[]]
for r in range(2):
    batch(r)
    for z in range(4):
        d=read(z,r)
        a,b=map(int,Path(f't{z}{r}').read_text().split())
        times[r].append((a,b))
        if b<=a: raise ValueError()
        print(z,r,len(d),round((b-a)/1e9,2))
if max(b for a,b in times[0])>min(a for a,b in times[1]): raise ValueError('order')
shuffle()
scores=json.loads(Path('scores').read_text())
if type(scores)!=list or len(scores)!=48: raise ValueError('scores')
keys=json.loads(Path('key').read_text())
for cap in (1,2):
    for z,arm in enumerate(arms):
        counts=[0]*9
        slots=0
        for i in range(12):
            xs=trial(z,i)[1:cap+2]
            slots+=len(xs)-1
            got=set().union(*(hits(i,x,range(1,10)) for x in xs))
            if cap==2 and sorted(got)!=scores[keys.index([z,i])]: raise ValueError()
            for m in got: counts[m-1]+=1
        print(cap,arm,slots,counts,36-sum(counts[3:6]),36-sum(counts[6:]))
from collections import Counter
print("paired actions C,D,E",Counter(tuple(choose(i,a,[x]) for a in "CDE")
    for z in range(4) for i,x in read(z,0).items()))
print("zero gain control",[choose(0,a,[base]) for a in "CDE"])
for role in (1,2,3):
    obs=[]
    for z,arm in enumerate(arms):
        for i in range(12):
            xs=trial(z,i)[2:]
            for r,x in enumerate(xs):
                if choose(i,arm,xs[:r])==role:
                    obs.append(hits(i,x,range(1,10)))
    print(role,len(obs),[sum(m in o for o in obs) for m in range(1,10)])
```

### key

```text
[[3, 5], [2, 11], [3, 6], [2, 3], [2, 1], [2, 0], [0, 4], [1, 6], [0, 8], [2, 6], [0, 2], [2, 9], [1, 10], [1, 0], [1, 2], [0, 9], [2, 10], [3, 0], [0, 11], [1, 7], [0, 6], [0, 3], [2, 4], [3, 8], [1, 5], [2, 8], [1, 8], [2, 5], [3, 10], [0, 5], [1, 1], [0, 0], [3, 2], [3, 4], [2, 2], [3, 7], [3, 3], [1, 4], [3, 1], [0, 7], [1, 3], [0, 1], [0, 10], [1, 9], [3, 9], [3, 11], [1, 11], [2, 7]]
```

### rows

```text
[[5, "IIMOTR", "IIIMTTTTSMTROTTTTTRTT", "IIIIMIISMIIMOMRTTTTTMI"], [11, "IIMOTR", "IMITSTTTTRORTTTTTRMR", "IIIIIMIISMRITTTTTIMIIM"], [6, "IIMOTR", "IIIISMIIMIIMIIMOTTTRI"], [3, "IIMOTR", "IIIMISIMIRITTTTTIMII", "IMIMIMIIMSOMRMOMTTTTTM"], [1, "IIMOTR", "IMIMIISMOMMRMTTTTTM", "IMISTTMTTRTROTTTTTMR"], [0, "IIMOTR", "IIIMISIMIRITTTIMII", "IMIMIIMSOMRMOMTTTMO"], [4, "IIMOTR", "IIIMMIMSMOMMTTTRMO", "IIIIMIISMIMTTTRIOMIIT"], [6, "IIMOTR", "IIIISMIIMIMIIMOMRTTTM", "IMIMITSIMTTRTTTRMOTR"], [8, "IIMOTR", "IIIIMISMTTRTORTTTRMO", "IIIIIMIISMIMTTTRIOMII"], [6, "IIMOTR", "IIIIMISIMIRITTTIMII", "IMIMIMIIIMSOMRMOMTTTMO"], [2, "IIMOTR", "IIMISMTTRTORTTTRMO", "IIIMIISMIMITTTRIMIIT"], [9, "IIMOTR", "IIIIIMISIMIRITTTTTIMII", "IMIMIIIIMSOMRMOMTTTTTM"], [10, "IIMOTR", "IIIIMMMIIISMOMMRTTTMMO", "IIIIISMIISIMMITTTRIM"], [0, "IIMOTR", "RIIISMIIMIIMOMRTTTMII", "IMITSIMTTRTTTRMOTR"], [2, "IIMOTR", "IIIMMITSITTTMRTTRMO", "IMIMIMIIMSOMMRTTTMMO"], [9, "IIMOTR", "IIIIIMIISMMTTTTITRIOM"], [10, "IIMOTR", "IMIMIMIIIISMOMMRMTTTM", "IIMIMISTMTRTROTTTMRM"], [0, "IIMOTR", "IIISMIIMIIMOTTTRIMI"], [11, "IIMOTR", "IIIIMISMMTTTTRTORTMO", "IIIIIMIISMIMTTTTTRIMII"], [7, "IIMOTR", "IIIMMMIIISMOMMRTTTTTMM", "IIIISMIISIMMITTTTTRIM"], [6, "IIMOTR", "IIIIMIISMMTTMTRIOM"], [3, "IIMOTR", "IIIMIISMTTTTITRIMOM", "IIMIMIMISMOMRTTTTTMRM"], [4, "IIMOTR", "IMIMIIISMOMMRMTTTM", "IIMISTMTRTROTTTMRM"], [8, "IIMOTR", "IIIIMMTTSOMTRMTTTRTTT", "IIIIIMIISMIIMOMRTTTMII"], [5, "IIMOTR", "IIIMMIITSITTTTTMRTTTTR", "IMIMIIIMSOMMRTTTTTMMO"], [8, "IIMOTR", "IMITSTTRORTTTRMR", "IIIIIMIISMRITTTIMIIM"], [8, "IIMOTR", "IIIIMMIITSITTTMRTTRMO"], [5, "IIMOTR", "IMITSTTTTRORTTTTTRMR", "IIIIMIISMRITTTTTIMIIM"], [10, "IIMOTR", "IIIIMMMISMMOMRTTTMMO", "IIIIIMIISMMIIMOMRTTTMI"], [5, "IIMOTR", "IIIMISMTTTTRTORTTMO", "IIIIMIISMIMTTTTTRIOMII"], [1, "IIMOTR", "IIMMIIMSMOMMROMMTTTTTM", "IIISMIISIMMITTTTTRIM"], [0, "IIMOTR", "IIIMIISMTTMITRIMOM"], [2, "IIMOTR", "IIMITTSMTROTTTRTTT", "IIIMIISMIIMIMOMRTTTMII"], [4, "IIMOTR", "IIIMMSMMOMMRTTTMMO", "IIIIMIISMIIMOMRTTTMII"], [2, "IIMOTR", "IMITSTTRORTTTRMR", "IIIMIISMRITTTIMIIM"], [7, "IIMOTR", "IIIMMMIISMMOMRTTTTTMM", "IIIIMIISMMIIMOMRTTTTTM"], [3, "IIMOTR", "IIISMIIMIIMOTTTTTRIMI", "IIMMIIMSIMOMIRTTTTTMIO"], [4, "IIMOTR", "IIIMMIIISMOMMRTTTMMOO"], [1, "IIMOTR", "IIMIMISMMOMMRTTTTTMM", "IIIIMIISMIIMOMRTTTTTMI"], [7, "IIMOTR", "IIIMMMIIMSMOMTTTTTRMO", "IIIIMIISMIMTTTTTRIMII"], [3, "IIMOTR", "IIIMIISMMIIMOMRMITTTTT"], [1, "IIMOTR", "IIMIMIMSMOMMTTTTTRMO", "IIIMIISMIMTTTTTRIOMII"], [10, "IIMOTR", "IIIIMMMIMSMOMTTTRMO", "IIIIIMIISMIMITTTRIMII"], [9, "IIMOTR", "IIIIISMIIMIIMOMRITTTTT", "IMIMITSIMTTTTRTTTTTRMO"], [9, "IIMOTR", "IIIIISMIIMIIMOTTTTTRI"], [11, "IIMOTR", "IIIIMMTTTTSMTRMTTTTTR", "IIIIIMIISMMIIMOMRTTTTT"], [11, "IIMOTR", "IIIMMMIITSTTTTTMRTTTTR", "IIIIISMIISIMMITTTTTRIM"], [7, "IIMOTR", "IMIMIMIIISMOMMRMTTTTTM", "IMIMISTTMTTRTROTTTTTMR"]]
```

### scores

```text
[[1, 2, 3, 4, 6, 7], [1, 3, 4, 6, 7], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [2, 3, 6, 7], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6, 9], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6, 9], [1, 2, 3, 6, 9], [1, 2, 3, 4, 6], [2, 3, 6], [1, 2, 3, 4, 6], [1, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4], [1, 2, 3, 4, 6], [2, 3, 6, 7], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6, 9], [1, 3, 4, 6, 7], [1, 2, 3, 4, 6, 9], [1, 3, 4, 6, 7], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6, 7], [1, 2, 3, 4, 5, 6], [1, 3, 4, 6, 7], [1, 2, 3, 4, 6], [1, 2, 3, 4], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 2, 3, 4, 6], [1, 3, 4, 9], [2, 3, 6]]
```

### a00

```text
0 IIIMIISMTTMITRIMOM
1 IIMIMIMSMOMMTTTTTRMO
2 IIMISMTTRTORTTTRMO
3 IIIMIISMTTTTITRIMOM
4 IIIMMIMSMOMMTTTRMO
5 IIIMISMTTTTRTORTTMO
6 IIIIMIISMMTTMTRIOM
7 IIIMMMIIMSMOMTTTTTRMO
8 IIIIMISMTTRTORTTTRMO
9 IIIIIMIISMMTTTTITRIOM
10 IIIIMMMIMSMOMTTTRMO
11 IIIIMISMMTTTTRTORTMO
```

### a01

```text
1 IIIMIISMIMTTTTTRIOMII
2 IIIMIISMIMITTTRIMIIT
3 IIMIMIMISMOMRTTTTTMRM
4 IIIIMIISMIMTTTRIOMIIT
5 IIIIMIISMIMTTTTTRIOMII
7 IIIIMIISMIMTTTTTRIMII
8 IIIIIMIISMIMTTTRIOMII
10 IIIIIMIISMIMITTTRIMII
11 IIIIIMIISMIMTTTTTRIMII
```

### a10

```text
0 RIIISMIIMIIMOMRTTTMII
1 IIMMIIMSMOMMROMMTTTTTM
2 IIIMMITSITTTMRTTRMO
3 IIIMIISMMIIMOMRMITTTTT
4 IIIMMIIISMOMMRTTTMMOO
5 IIIMMIITSITTTTTMRTTTTR
6 IIIISMIIMIMIIMOMRTTTM
7 IIIMMMIIISMOMMRTTTTTMM
8 IIIIMMIITSITTTMRTTRMO
9 IIIIISMIIMIIMOMRITTTTT
10 IIIIMMMIIISMOMMRTTTMMO
11 IIIMMMIITSTTTTTMRTTTTR
```

### a11

```text
0 IMITSIMTTRTTTRMOTR
1 IIISMIISIMMITTTTTRIM
2 IMIMIMIIMSOMMRTTTMMO
5 IMIMIIIMSOMMRTTTTTMMO
6 IMIMITSIMTTRTTTRMOTR
7 IIIISMIISIMMITTTTTRIM
9 IMIMITSIMTTTTRTTTTTRMO
10 IIIIISMIISIMMITTTRIM
11 IIIIISMIISIMMITTTTTRIM
```

### a20

```text
0 IIIMISIMIRITTTIMII
1 IMIMIISMOMMRMTTTTTM
2 IMITSTTRORTTTRMR
3 IIIMISIMIRITTTTTIMII
4 IMIMIIISMOMMRMTTTM
5 IMITSTTTTRORTTTTTRMR
6 IIIIMISIMIRITTTIMII
7 IMIMIMIIISMOMMRMTTTTTM
8 IMITSTTRORTTTRMR
9 IIIIIMISIMIRITTTTTIMII
10 IMIMIMIIIISMOMMRMTTTM
11 IMITSTTTTRORTTTTTRMR
```

### a21

```text
0 IMIMIIMSOMRMOMTTTMO
1 IMISTTMTTRTROTTTTTMR
2 IIIMIISMRITTTIMIIM
3 IMIMIMIIMSOMRMOMTTTTTM
4 IIMISTMTRTROTTTMRM
5 IIIIMIISMRITTTTTIMIIM
6 IMIMIMIIIMSOMRMOMTTTMO
7 IMIMISTTMTTRTROTTTTTMR
8 IIIIIMIISMRITTTIMIIM
9 IMIMIIIIMSOMRMOMTTTTTM
10 IIMIMISTMTRTROTTTMRM
11 IIIIIMIISMRITTTTTIMIIM
```

### a30

```text
0 IIISMIIMIIMOTTTRIMI
1 IIMIMISMMOMMRTTTTTMM
2 IIMITTSMTROTTTRTTT
3 IIISMIIMIIMOTTTTTRIMI
4 IIIMMSMMOMMRTTTMMO
5 IIIMTTTTSMTROTTTTTRTT
6 IIIISMIIMIIMIIMOTTTRI
7 IIIMMMIISMMOMRTTTTTMM
8 IIIIMMTTSOMTRMTTTRTTT
9 IIIIISMIIMIIMOTTTTTRI
10 IIIIMMMISMMOMRTTTMMO
11 IIIIMMTTTTSMTRMTTTTTR
```

### a31

```text
1 IIIIMIISMIIMOMRTTTTTMI
2 IIIMIISMIIMIMOMRTTTMII
3 IIMMIIMSIMOMIRTTTTTMIO
4 IIIIMIISMIIMOMRTTTMII
5 IIIIMIISMIIMOMRTTTTTMI
7 IIIIMIISMMIIMOMRTTTTTM
8 IIIIIMIISMIIMOMRTTTMII
10 IIIIIMIISMMIIMOMRTTTMI
11 IIIIIMIISMMIIMOMRTTTTT
```

### q00

```text
Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line.
0 2 2 3 inbound overflow
1 2 2 5 outbound full and transfer
2 2 3 3 expiry and rollback
3 2 3 5 inbound overflow
4 3 2 3 outbound full and transfer
5 3 2 5 expiry and rollback
6 3 3 3 inbound overflow
7 3 3 5 outbound full and transfer
8 4 2 3 expiry and rollback
9 4 2 5 inbound overflow
10 4 3 3 outbound full and transfer
11 4 3 5 expiry and rollback
```

### q01

```text
Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line.
1 2 2 5 inbound overflow
2 2 3 3 inbound overflow
3 2 3 5 outbound full and transfer
4 3 2 3 inbound overflow
5 3 2 5 inbound overflow
7 3 3 5 inbound overflow
8 4 2 3 inbound overflow
10 4 3 3 inbound overflow
11 4 3 5 inbound overflow
```

### q10

```text
Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line.
0 2 2 3 inbound overflow
1 2 2 5 outbound full and transfer
2 2 3 3 expiry and rollback
3 2 3 5 inbound overflow
4 3 2 3 outbound full and transfer
5 3 2 5 expiry and rollback
6 3 3 3 inbound overflow
7 3 3 5 outbound full and transfer
8 4 2 3 expiry and rollback
9 4 2 5 inbound overflow
10 4 3 3 outbound full and transfer
11 4 3 5 expiry and rollback
```

### q11

```text
Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line.
0 2 2 3 expiry and rollback
1 2 2 5 inbound overflow
2 2 3 3 outbound full and transfer
5 3 2 5 outbound full and transfer
6 3 3 3 expiry and rollback
7 3 3 5 inbound overflow
9 4 2 5 expiry and rollback
10 4 3 3 inbound overflow
11 4 3 5 inbound overflow
```

### q20

```text
Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line.
0 2 2 3 inbound overflow
1 2 2 5 outbound full and transfer
2 2 3 3 expiry and rollback
3 2 3 5 inbound overflow
4 3 2 3 outbound full and transfer
5 3 2 5 expiry and rollback
6 3 3 3 inbound overflow
7 3 3 5 outbound full and transfer
8 4 2 3 expiry and rollback
9 4 2 5 inbound overflow
10 4 3 3 outbound full and transfer
11 4 3 5 expiry and rollback
```

### q21

```text
Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line.
0 2 2 3 outbound full and transfer
1 2 2 5 expiry and rollback
2 2 3 3 inbound overflow
3 2 3 5 outbound full and transfer
4 3 2 3 expiry and rollback
5 3 2 5 inbound overflow
6 3 3 3 outbound full and transfer
7 3 3 5 expiry and rollback
8 4 2 3 inbound overflow
9 4 2 5 outbound full and transfer
10 4 3 3 expiry and rollback
11 4 3 5 inbound overflow
```

### q30

```text
Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line.
0 2 2 3 inbound overflow
1 2 2 5 outbound full and transfer
2 2 3 3 expiry and rollback
3 2 3 5 inbound overflow
4 3 2 3 outbound full and transfer
5 3 2 5 expiry and rollback
6 3 3 3 inbound overflow
7 3 3 5 outbound full and transfer
8 4 2 3 expiry and rollback
9 4 2 5 inbound overflow
10 4 3 3 outbound full and transfer
11 4 3 5 expiry and rollback
```

### q31

```text
Design one high-yield test trace per id for specified focus including interacting edge cases. Limit 22 letters IMOTSR. Empty warehouse A,B, clock 0. I adds one to A if room. M moves one A to B if possible. O ships one B if available. T ticks and every period clears B only. S saves both counts, R restores both counts from latest save (initially zeros), clock never restored. Counts observed after each action. Rows id A_capacity B_capacity period focus. Return only id space trace per line.
1 2 2 5 inbound overflow
2 2 3 3 inbound overflow
3 2 3 5 outbound full and transfer
4 3 2 3 inbound overflow
5 3 2 5 inbound overflow
7 3 3 5 inbound overflow
8 4 2 3 inbound overflow
10 4 3 3 inbound overflow
11 4 3 5 inbound overflow
```

### t00

```text
1798619665880147928
1798619671875389823
```

### t01

```text
1798619708114471429
1798619713107859380
```

### t10

```text
1798619670722512925
1798619680070105317
```

### t11

```text
1798619712910372830
1798619719079554012
```

### t20

```text
1798619684155850151
1798619691733249825
```

### t21

```text
1798619726360469389
1798619734786671721
```

### t30

```text
1798619693549973135
1798619699862320738
```

### t31

```text
1798619731365501843
1798619737061805367
```
