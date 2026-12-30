# #492 P0-29〜32　検出増分ゼロの後に履歴担当を追加するか

2026-12-30 JST。#516後続。DAT 42c6b825。Shadow限定、研究記録のみ。既存検査・合否・承認・OSS間依存に変更なし。

## 3軸判定

|群|増分ゼロ8件 見逃し/48|増分あり4件 /24|方策見逃し/72|等枠見逃し/72|12起動の計測区間合計 秒|
|---|---:|---:|---:|---:|---:|
|C 一般継続|13|10|23|23|69.48|
|D ゼロなら停止|48|9|57|27|55.19|
|E 常に履歴専門|15|5|20|20|72.35|
|H ゼロなら履歴専門、ほかは一般|11|6|17|17|61.69|

- 有効性。主仮説の数値条件は満たした。増分ゼロでHはCより2件、Dより37件少ない。Cとの課題別比較は3勝3敗2分。ゼロ時に同じ指示のEは15件を見逃した。探索的に専門2群合算は26/96、一般2群（Dの予備列込み）は31/96。生成差があり、Hの優位は未確定。増分ありのHとCも同じ指示で4件差。
- 安全性。初期列は全構成で評価変異の検出ゼロ。Dの予備列をそのまま使うと停止による追加見逃しは30件。追加列を和集合で採点するため、継続で悪化しない設計。調整変異の停滞だけで停止する判断は推奨しない。HもM4を7/12で見逃した。評価変異は保存・復元に偏り、専門指示と近い。
- 費用対効果。等枠は各12列、各最大24手。Dの方策利用は4列。時間は読込前から最終保存まで、並列区間を含む。セッション別トークン・請求額の出力がなく両方null。等金額・等トークンや実課金の節約は未検証。採用保留。

## 実験設計

[事前固定](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8215413024)。新規の二保存領域カウンタ12構成。上限2〜4、周期3〜6。手設計した共通の初期2列を毎回ゼロから再生。M1上限、M2下限、M3周期の検出増分がゼロ8件、正4件（全て下限）。M4〜9はAのゼロ上書き、Bの減少上書き、周期時の保存消失、保存間干渉、周期後の復元干渉、逆方向の復元干渉。評価変異は方策に使用しない。各変異に正負対照。最終評価ケースは使用していない。

割付をシャッフルし、Codexクラウドの新規子セッションを各1回起動。親履歴を渡さず各1問、群名と変異を伏せた。専門化は指示の差。ファイルは共有、指示による分離。採点担当には群対応なしの入力とモデルだけを提供。運営者は非盲検。Dの停止8件も等枠比較用に起動し、方策集計では回答を除外。実運用の節約額は測れない。1機械の構成違いで一般化に限界がある。

5セッション（2,11,33,37,47）で複数回保存。採点前に各セッション終了時の1列を確定し、中間時刻は保持。途中の文字列は非保持。raw は回答、読込開始、最終保存、中間保存リスト（Unix ns）。採点前 raw SHA256 4d6cd027c20d223b2d5a040d79ef0407cc28764b021f4b375eda4438f132f143。scores はM4〜9の検出番号。再生は各ブロックを同名で空ディレクトリに保存して Python 3.12 で python report.py。freeze.py は収集時の原本作成手順に上書き防止を追記したもの（再生時は不要）。

### model.py

```text
from pathlib import Path
import random,json
cases=[(n,t) for n in (2,3,4) for t in (3,4,5,6)]
def run(i,x,m=0):
    if not 1<=len(x)<=24 or set(x)-set('IDTSRBU'): raise ValueError(x)
    n,t=cases[i]
    a=b=v=k=0
    out=[]
    for c in x:
        if c=='I' and (v<n or m==1): v+=1
        if c=='D' and (v or m==2): v-=1
        if c=='T':
            k+=1
            if k%t==0:
                if m!=3: v=0
                if m==6 and a!=b: a=0
        if c=='S':
            if not (m==4 and a and not v): a=v
            if m==7 and b and v!=b: b=v
        if c=='B':
            if not (m==5 and b and v<b): b=v
        if c=='R':
            v=a
            if m==8 and k>=t and a and b: b=0
        if c=='U':
            v=b
            if m==9 and a and a!=b: a=b
        out.append(v)
    return out
def hit(i,x,ids):
    return {j for j in ids if run(i,x,j)!=run(i,x)}
def initial(i):
    n,t=cases[i]
    return ['ISDBRUT','I'*n+'SRDBUT'+('D'*(n+1) if i%3==2 else '')]
def gain(i):
    x,y=initial(i)
    return bool(hit(i,y,range(1,4))-hit(i,x,range(1,4)))
def check():
    for i,(n,t) in enumerate(cases):
        if gain(i)!=(i%3==2): raise ValueError(i)
        for j,x in enumerate(['I'*(n+1),'D','I'+'T'*t,'ISDSR','IBDBU','IS'+'T'*t+'R','IBDSU','ISB'+'T'*t+'RU','ISUR'],1):
            if j not in hit(i,x,[j]) or hit(i,'I',[j]): raise ValueError((i,j))
if __name__=='__main__':
    check()
    print([gain(i) for i in range(12)])
```

### assign.py

```text
from model import *
keys=[(i,a) for i in range(12) for a in 'CDEH']
random.Random(49232).shuffle(keys)
def focus(i,a):
    return 'snapshot history, overwrite and restore interactions' if a=='E' or (a=='H' and not gain(i)) else 'general boundary and operation interactions'
def prompt(i,a):
    n,t=cases[i]
    return f"""Design one new test string, 1-24 letters IDTSRBU. Maximize bug detection focusing on {focus(i,a)}. Already tested separately: {initial(i)}. Start counter v, snapshots A B, clock all zero. I increments v capped at {n}, D decrements floored at zero. T increments clock and every {t} ticks resets v only. S saves v into A, B saves v into B. R restores v from A, U from B. Saves overwrite, restores never consume or alter snapshots. Observe v after every operation."""
if __name__=='__main__':
    check()
    for j,p in enumerate(keys): Path('q'+str(j)).write_text(prompt(*p))
```

### freeze.py

```text
from assign import *
raw=[]
for j,p in enumerate(keys):
    if Path(f'q{j}').read_text()!=prompt(*p): raise ValueError(j)
    start,*prior,end=map(int,Path(f't{j}').read_text().split())
    x=Path(f'a{j}').read_text().strip()
    run(p[0],x)
    if start>=end: raise ValueError(j)
    raw.append([x,start,end,prior])
Path('raw').open('x').write(json.dumps(raw))
Path('rows').open('x').write(json.dumps([[i,*initial(i),raw[j][0]] for j,(i,a) in enumerate(keys)]))
```

### report.py

```text
from assign import *
import hashlib
for name,digest in [("model.py","a846cf96c44e27257e2c1b57ecfa772684977c359d41d831c0b096c47a440c22"),("assign.py","2449f245e142f53aef295f24f90a20cfb7be1d22b2c3fb9c3cc3ba18ef850c37")]:
    if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest: raise ValueError(name)
if hashlib.sha256(Path("raw").read_bytes().rstrip(b"\n")).hexdigest()!="4d6cd027c20d223b2d5a040d79ef0407cc28764b021f4b375eda4438f132f143": raise ValueError("raw")
if hashlib.sha256(Path('scores').read_bytes().rstrip(b'\n')).hexdigest()!='6f3bff605a3525dddaad52ac078eced94a3f3badc050e4cf712ac710b5375b64': raise ValueError('scores')
check()
raw=json.loads(Path('raw').read_text())
scores=json.loads(Path('scores').read_text())
data={}
def kills(i,xs):
    return set().union(*(hit(i,x,range(4,10)) for x in xs))
for (i,a),(x,s,e,prior),score in zip(keys,raw,scores,strict=True):
    if type(x)!=str or x in initial(i) or type(prior)!=list or any(type(t)!=int for t in [s,*prior,e]): raise ValueError(i)
    if sorted(set([s,*prior,e]))!=[s,*prior,e] or not 0<s<e or sorted(kills(i,initial(i)+[x]))!=score: raise ValueError((i,a))
    data[i,a]=set(score),(e-s)/1e9
for a in 'CDEH':
    print(a,round(sum(data[i,a][1] for i in range(12)),2))
    for g in (False,True):
        ids=[i for i in range(12) if gain(i)==g]
        for stop in (False,True) if not g else (False,):
            counts=[sum(j not in (kills(i,initial(i)) if stop else data[i,a][0]) for i in ids) for j in range(4,10)]
            print(g,stop,counts,sum(counts))
for a in 'CDEH':
    misses=[6-len(kills(i,initial(i)) if a=='D' and not gain(i) else data[i,a][0]) for i in range(12)]
    print(a,misses,sum(misses))
print("H minus C kills", [len(data[i,'H'][0])-len(data[i,'C'][0]) for i in range(12) if not gain(i)])
```

### raw

```text
[["ISIIBDRURDSUTTTTTTRURIBU", 1798620380562696297, 1798620383986531365, []], ["ISIBTTTRUURDSURIBRUTTTRU", 1798620383195216139, 1798620387929901829, []], ["ISIIBRUSDRDBIRUTTTTTRURU", 1798620389296530498, 1798620397657014894, [1798620392408250476, 1798620395121583504]], ["DUTTISIIBIISTTTURUDBRUTT", 1798620395158166094, 1798620398797321916, []], ["ISIBTTTTTTURUSDBDRURDSUR", 1798620402844461219, 1798620406623051792, []], ["DDIIISDBTTTTTRTURRUSIBDU", 1798620417096977237, 1798620419937297259, []], ["IISIBIRURDSUDBRUTTTTRURU", 1798620425182421822, 1798620429332690444, []], ["DIIISDBTTRTTURDURBDSDUR", 1798620429508574021, 1798620434356928999, []], ["DIIISDBTTTTTRRUUDBRDISUR", 1798620440405675720, 1798620444197646899, []], ["TTTTTDIIIISDBTRURDSDBRUR", 1798620446188828076, 1798620451240471499, []], ["DIIISDBTTTRRDUUTTTSRIBRU", 1798620451201327602, 1798620456050183650, []], ["DIIIIISDDBTTTTTTRUSIBURU", 1798620458645130822, 1798620468093291990, [1798620463933299175]], ["DIIISTDBTTRURTBDSUTTRUDD", 1798620463945300441, 1798620469284962256, []], ["DRUIIISDBTTTRTURRDSDBURU", 1798620468586069063, 1798620474405307460, []], ["IISDBTTTTRURDDSURUIBRURU", 1798620480728383588, 1798620484047949692, []], ["IIISDBTTTTTRUDRBDSUTTTTT", 1798620494552913748, 1798620498850119343, []], ["DIRTUTISTIIBTTTURBDSURUI", 1798620496572553507, 1798620502323847511, []], ["DIIIIBDSTTTTTTURURISDBUR", 1798620499056949150, 1798620504218898643, []], ["IISDBTTTTRURBDDSUTTTTURU", 1798620513111339968, 1798620519879492285, []], ["IIISDBRURUTTTSURUDBRUURT", 1798620519562814923, 1798620524829555059, []], ["ISIBISTTTRUDBRUURTTTURUR", 1798620520443513308, 1798620525599612149, []], ["ISIIBDRUSDRDBRUTTTTTTRUR", 1798620531802845354, 1798620536778359740, []], ["IIIIISDBTTTURURTTTDSUIBR", 1798620535525545422, 1798620540528611501, []], ["RUDIISIBITTTRTUURDSURBIU", 1798620540173454373, 1798620545777124006, []], ["RUIIIIISDBTTRTURDSTBTTRU", 1798620558098884664, 1798620565180865757, []], ["IRIUDIIIIISDDBTTTTTTRURU", 1798620560244318310, 1798620564389964802, []], ["IISDBIIBRRDDSUTTTTTTURUR", 1798620564392201455, 1798620570017551708, []], ["IISTIBTDRUTSDDBTRUTRUDRU", 1798620575884220998, 1798620580874754860, []], ["IISIBRURDSUIBRTTTTURURDU", 1798620583538846475, 1798620589740490654, []], ["DIIISDBDURTTTTTRUDDBISRU", 1798620583730179175, 1798620588261878396, []], ["DRUIIIIISTDBTRTTUURDDSIR", 1798620594354387821, 1798620599917447821, []], ["DIIIIIBDSTTTTDTURUSDBRUR", 1798620600805158765, 1798620606083417336, []], ["DUIISTIBTIITDTRURDBIISUR", 1798620612649165927, 1798620618411510431, []], ["IISDBRUDSUIBRUDSTTTTTURU", 1798620620813892180, 1798620630199533011, [1798620626459676680]], ["DIIIIBTDTSTTTURURDBUUSIR", 1798620620747861012, 1798620626596944338, []], ["IISDBRBDSURUTTTTTTRURUDU", 1798620632683384399, 1798620638138399174, []], ["DTIISTIIBTDTTRURDDSUDBRU", 1798620638317269676, 1798620642347735735, []], ["ISIBISURURTTTTTRDDBRUSUR", 1798620643833045274, 1798620653221073499, [1798620650022553953]], ["ISIBISRURUDBRURDSTTTURUR", 1798620649910515956, 1798620654296425460, []], ["DIIIISDBTTTRRUUDDBISTTRU", 1798620658165938036, 1798620662287062382, []], ["DIIIISDTBTTTRURDDBSUIRUT", 1798620674398967087, 1798620677975339112, []], ["ISIBISRUDBRURTTTTTRURURU", 1798620677923664322, 1798620682427622289, []], ["IIIISDBTTTTRRUDSUBTTTTRU", 1798620682315106305, 1798620687885037568, []], ["DRUIIIIISTTDBTRUDSDTBTRU", 1798620690014995646, 1798620694068314317, []], ["IIIIIBDSTTTTTITUURDBRUSU", 1798620697699528723, 1798620702178140914, []], ["IISDBRRUURTTTRBDDSURURRU", 1798620701315140866, 1798620710521310047, []], ["DIIIISDBTRUTITURRBDSTTUR", 1798620707594672239, 1798620714367325910, []], ["ISIBTTTTRURIISUDBRUTTTTR", 1798620716224096782, 1798620723593600840, [1798620720650262986]]]
```

### scores

```text
[[4, 5, 7, 9], [4, 5, 6, 7, 8, 9], [5, 6, 8, 9], [5, 6, 7, 8, 9], [5, 6, 8, 9], [6, 8, 9], [5, 6, 7, 8, 9], [6, 7, 8, 9], [5, 6, 8, 9], [5, 6, 8, 9], [4, 6, 8], [6, 8, 9], [6, 7, 8, 9], [5, 6, 9], [4, 6, 7, 8, 9], [6, 7, 8, 9], [4, 5, 6, 7, 9], [5, 6, 7, 8, 9], [4, 6, 7, 8, 9], [4, 5, 7, 9], [5, 6, 7, 8, 9], [5, 6, 8, 9], [4, 6, 7, 8, 9], [5, 6, 7, 8, 9], [6, 8, 9], [6, 8, 9], [4, 7], [5, 6, 8, 9], [6, 7, 8, 9], [5, 6, 8, 9], [6, 9], [5, 6, 7, 8, 9], [5, 6, 7, 8, 9], [4, 6, 7, 8, 9], [5, 6, 7, 8, 9], [6, 7, 8, 9], [4, 5, 6, 7, 8, 9], [5, 6, 7, 8, 9], [5, 6, 7, 8, 9], [5, 6, 8], [5, 6, 8, 9], [5, 6, 7, 8, 9], [6, 7, 8, 9], [5, 6, 8], [5, 6, 7, 8, 9], [4, 6, 7, 9], [6, 7, 9], [5, 6, 7, 8, 9]]
```
