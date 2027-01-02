# #492 P0-17〜20　反例生成と専門担当の動的追加

2026-12-27 JST、DAT 42c6b825。[事前登録](https://github.com/s977043/dynamic-agent-topology/issues/492#issuecomment-8112628367)。#496 に続く公開合成研究。既存の合否・権限・最終評価・OSS間依存に変更なし。Shadow継続、採用保留。

## 3軸判定

- 有効性：基準Bの共通見逃し44件に対しDは42件。課題別に6改善、2同数、4悪化。Cでは専門列の追加で9件、Dでは10件を追加検出した。初回回答と列数が異なるため、方式単独の優位性は不明。
- 安全性：前回全滅した期限境界M1はC/Dで各4件検出したが、旧応答M4は全群0。到達だけでは検出を保証しない。採点後の反例でM4全12件を確認したが事前成績に含めない。
- 費用対効果：DはCより2回少ない専門起動だが、Bの約2.53倍の延べ時間。実トークン・料金は子セッション利用量が提供されずnull。CLI予備起動も読み取り専用環境で失敗。金額への換算・同一予算評価はしていない。

|群|初回検出|追加検出|最終検出 / 72|共通見逃し|専門起動|延べ秒|
|---|---:|---:|---:|---:|---:|---:|
|B 単独2仮説|28|0|28|44|0|26.655|
|A 反例手順を追加|22|0|22|50|0|27.894|
|C 反例＋常時専門|19|9|28|44|12|80.613|
|D 反例＋動的専門|20|10|30|42|10|67.306|

共通見逃しは当該群の全列で正常系との差がなかった課題×変異の件数。M1〜M6の検出数を以下に示す。

|変異|B|A|C|D|
|---|---:|---:|---:|---:|
|M1 期限時の最終追加|0|0|4|4|
|M2 期限時の更新|0|1|4|4|
|M3 異世代の保存件数復元|7|3|1|2|
|M4 旧世代応答の受理|0|0|0|0|
|M5 応答期限の包含|10|9|10|11|
|M6 二重成功|11|9|9|9|

## 起動の判断と対照

初回2列を正常系で再生し、構成別に指定された重点操作E（期限時に上限未満で追加）、V（別世代を復元）、P（成功済み世代の応答を再度処理）に届かなければ、その担当に初回出力を見せず1列を依頼。実際のDは3、7以外で起動。能力の代理指標は当該2列の到達範囲であり、モデルの恒常的な能力ではない。

Cの初回列と専門列を固定しDの条件で再選択した感度分析では、1・2・4・6・8・9・10の7件だけで追加9件を全て維持。5件分の起動削減余地は今回の固定回答に限定される。Dの実起動数との混同を避ける。逆にDの追加10件のうち検出を増やしたのは6件、4件は増分なし。

## 反例

新規構成1のD回答から削除縮約した NATTTA は上限2・寿命3の予約で、1件追加し3刻待ち、期限ちょうどにもう1件追加する。正常は1件、M1は2件。旧#496の構成1では NATTA で同じ差になる。旧12構成では削除最小性も確認。旧版は同じDATの #496（コミット 146f8b12ec213a08e5da6ecfa9c9e80cf59b049b）の system16.py を prior16.py として再生専用に収録。旧版は新試行に含めない。

今回全滅のM4は構成1で NAADTTNAP が反例。旧世代を配送し到着後に世代を交代、1件追加して旧応答を処理する。正常は成功0、M4は1。以後これらを未使用課題としない。

## 実行・監査

新規予約機械の12構成、4群48組。各群3問ずつの4セッションで左は時間、右は復旧を担当。16セッションの回答を先に固定し、専門22件は一件ずつ独立起動。1列18手以内、無効0。全38セッションは履歴非継承、ファイル領域共有・指示分離。匿名採点担当はランダム順の118列と構成番号・判定機械のみを参照し、採点後に照合。運営者は非盲検。設計時の対照と回答の採点を分離。操作単位の応答履歴と最終状態の公開4項目のみ比較した。個々の側の時計は入力読込前から回答保存後までのホストns、起動・採点は含まない。構造を共有するため独立72標本とは解釈しない。

RR 1d3b9241 の review-local / test-plan-review を抽出したlib差分に手動適用。重大指摘2件（追加回答の取り違え、古い回答の混入）に対して、採点前に割当・件数を照合し、開始より後かつ終了より前の回答だけ収集する。原本再照合、7不整合と4時刻異常の拒否、再レビュー完了。RR feedback.mjsで受理2件を記録、apply-feedback は観測のみ。RR QA監査はPRコメント参照。

## 再現

見出し名で各ブロックを空ディレクトリに保存し、Python 3.12（最適化無効）で controls20.py、negative20.py、verify20.py、score20.py、examples20.py の順に実行。観測値再生用。verify20.py は保存済みの匿名採点・集計との一致を確認する。plan20.py、collect20.py、freeze20.py、mask20.py は実行時専用で、再生だけでは元の時刻を再観測できない。


### base.json

```text
[
  {
    "job": 0,
    "ids": [
      4,
      5,
      6
    ],
    "kind": "basic",
    "start": 1798348463002004516,
    "end": 1798348467657121463,
    "answers": [
      [
        "NAAATTDTPTP",
        "NAAASDRUDTTPRPNRP"
      ],
      [
        "NAATDPTP",
        "NAASDRUDTPRPNRP"
      ],
      [
        "NAAAATTDPTP",
        "NAAAASDRUDTPRPNRP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 1,
    "ids": [
      10,
      11,
      12
    ],
    "kind": "basic",
    "start": 1798348467523382815,
    "end": 1798348474968709701,
    "answers": [
      [
        "NAASDTRUUDTPTTTPP",
        "NAADNAASDRDTTTPPRP"
      ],
      [
        "NAAASDTRUUDTTTTPP",
        "NAAASDRDTTTTPRPNRP"
      ],
      [
        "NAAAASDTRUUDTTTPP",
        "NAAAADNAAAASDRDTTP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 2,
    "ids": [
      10,
      11,
      12
    ],
    "kind": "counter",
    "start": 1798348471993222703,
    "end": 1798348479016216156,
    "answers": [
      [
        "NAASDRUDTTTTTPP",
        "NAASDRDTTTPRP"
      ],
      [
        "NAAADTTTPTPTP",
        "NAAASDNRAAADTTTTPP"
      ],
      [
        "NAAAASDRUDTTTTPP",
        "NAAAASDRDTTPRP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 3,
    "ids": [
      1,
      2,
      3
    ],
    "kind": "counter",
    "start": 1798348482153162724,
    "end": 1798348486661020322,
    "answers": [
      [
        "NAADTTTP",
        "NAASDRDTTPPR"
      ],
      [
        "NAAAADTTTTP",
        "NAAAASDRDTTTPPR"
      ],
      [
        "NAAADTTP",
        "NAAASDRDTPPR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 4,
    "ids": [
      7,
      8,
      9
    ],
    "kind": "counter",
    "start": 1798348487030579909,
    "end": 1798348493741268374,
    "answers": [
      [
        "NAAAATTTDPTPTPAUD",
        "NAAAASDNRAAAADTTPP"
      ],
      [
        "NAAATTTUDATP",
        "NAAASUDRUDTTPPR"
      ],
      [
        "NAUTTTTAADPTP",
        "NAASDRDNRAADTPPP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 5,
    "ids": [
      1,
      2,
      3
    ],
    "kind": "basic",
    "start": 1798348491516948602,
    "end": 1798348498294907079,
    "answers": [
      [
        "NAATSDRTUPTPTA",
        "NAASDRDTTPRPNR"
      ],
      [
        "NAAAATSDRTTUPTPTA",
        "NAAAASDRDTTTPRPNR"
      ],
      [
        "NAAATSDRUPTPA",
        "NAAASDRDTPRPNR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 6,
    "ids": [
      7,
      8,
      9
    ],
    "kind": "counter",
    "start": 1798348507235500823,
    "end": 1798348515330683491,
    "answers": [
      [
        "NAAAASDTPTTTTPR",
        "NAAAASDRDTTPPR"
      ],
      [
        "NAAASDTTTPR",
        "NAAASDNRAAADTTPP"
      ],
      [
        "NAASUDRTTTTP",
        "NAAUSDRDTPPR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 7,
    "ids": [
      1,
      2,
      3
    ],
    "kind": "counter",
    "start": 1798348510296728798,
    "end": 1798348519675358521,
    "answers": [
      [
        "NAADTTTP",
        "NAASDRUDTTPPR"
      ],
      [
        "NAAAADPTTTP",
        "NAAAADNAAAADTTTPP"
      ],
      [
        "NAAADTTP",
        "NAAASDRUDTPPR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 8,
    "ids": [
      7,
      8,
      9
    ],
    "kind": "basic",
    "start": 1798348515602847371,
    "end": 1798348523379214025,
    "answers": [
      [
        "NAAAAUUTTTDPPTPTPP",
        "NAAAASDRDTTPRPP"
      ],
      [
        "NAAAUUTTTTDPTPTP",
        "NAAADNAAASDRDTTPPP"
      ],
      [
        "NAAUUTTTTTDPTP",
        "NAADNAASDRDTPPRP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 9,
    "ids": [
      7,
      8,
      9
    ],
    "kind": "counter",
    "start": 1798348527272174354,
    "end": 1798348533810606177,
    "answers": [
      [
        "NAAAATTTDPTTP",
        "NAAAASDRDTTPRP"
      ],
      [
        "NAAATDTTP",
        "NAAASDNRTTP"
      ],
      [
        "NAAUTTTTTTDTP",
        "NAASUDRDTTTTPP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 10,
    "ids": [
      1,
      2,
      3
    ],
    "kind": "counter",
    "start": 1798348531261516617,
    "end": 1798348536743986430,
    "answers": [
      [
        "NAATDTPTP",
        "NAASDRDTTPRP"
      ],
      [
        "NAAAATDTTPTP",
        "NAAAASDRDTTTPRP"
      ],
      [
        "NAAATDPTP",
        "NAAASDRDTPRP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 11,
    "ids": [
      4,
      5,
      6
    ],
    "kind": "counter",
    "start": 1798348536321625110,
    "end": 1798348540035141846,
    "answers": [
      [
        "NAAATTDTTP",
        "NAAASDRDTTPPR"
      ],
      [
        "NAATDTP",
        "NAASDRDTPPR"
      ],
      [
        "NAAAATTDTP",
        "NAAAASDRDTPPR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 12,
    "ids": [
      4,
      5,
      6
    ],
    "kind": "counter",
    "start": 1798348547950279738,
    "end": 1798348553074363441,
    "answers": [
      [
        "NAAATTDTPTP",
        "NAAASDRDTTPRP"
      ],
      [
        "NAATDTP",
        "NAASDNTRP"
      ],
      [
        "NAAAAUTTTTDTP",
        "NAAAASDRDTPRP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 13,
    "ids": [
      10,
      11,
      12
    ],
    "kind": "counter",
    "start": 1798348553157962230,
    "end": 1798348560125777554,
    "answers": [
      [
        "NAATTDTTTP",
        "NAASDRUDTTTPPR"
      ],
      [
        "NAAADTTTPTP",
        "NAAADNAAADTTTTPP"
      ],
      [
        "NAAAAUUTTTTTDTTP",
        "NAAAASDRUDTTTTPPR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 14,
    "ids": [
      10,
      11,
      12
    ],
    "kind": "counter",
    "start": 1798348559057881632,
    "end": 1798348567149368223,
    "answers": [
      [
        "NAADTTPTTTP",
        "NAASDRDTTTPPRNR"
      ],
      [
        "NAAADTTTPTTP",
        "NAAASDRDTTTTPPRNR"
      ],
      [
        "NAAAADTPTTTP",
        "NAAAASDRDTTPPRNR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 15,
    "ids": [
      4,
      5,
      6
    ],
    "kind": "counter",
    "start": 1798348576780287312,
    "end": 1798348582474255547,
    "answers": [
      [
        "NAAATTDTTP",
        "NAAASDRDTTPPR"
      ],
      [
        "NAATDTP",
        "NAASDRDTPPR"
      ],
      [
        "NAAAATTTD",
        "NAAAASDRUDTTTPP"
      ]
    ],
    "tokens": null,
    "cost": null
  }
]
```

### collect20.py

```python
from plan20 import *
import json
def check_time(start,mtime,end):
    if not start<mtime<end:
        raise ValueError("answer outside job window")

def collect(j,ids,kind):
    p=Path('../workers')/str(j)
    assert (p/'input').read_text()==prompt(ids,kind)
    start,end=[int((p/k).read_text()) for k in ['start','end']]
    check_time(start,(p/'answer').stat().st_mtime_ns,end)
    lines=[x.split() for x in (p/'answer').read_text().splitlines()]
    assert len(lines)==len(ids) and all(len(row)==(1 if len(kind)==1 else 2) for row in lines)
    return dict(job=j,ids=ids,kind=kind,start=start,end=end,answers=lines,tokens=None,cost=None)

def base():
    return [collect(j,ids,'basic' if k=='B' else 'counter') for j,(k,ids) in enumerate(jobs)]
def route(data):
    todo=[]
    for (k,ids),job in zip(jobs,data,strict=True):
        for i,pair in zip(ids,job['answers'],strict=True):
            if k=='C' or (k=='D' and gap(i,pair)):
                todo.append((k,i,cases[i-1][-1]))
    random.Random(20).shuffle(todo)
    return todo

def freeze(name,data):
    with open(name,'x') as f:
        json.dump(data,f,indent=2)
        f.write('\n')
if __name__=='__main__':
    batch=base()
    assert base()==batch
    freeze('base.json',batch)
    order=route(batch)
    print(len(order),order)
    for j,(k,i,kind) in enumerate(order,16):
        prepare(j,[i],kind)
```

### controls20.py

```python
from model20 import cases,simulate
def witnesses(i):
    w,t,d,b,_=cases[i-1]
    almost='N'+'A'*(w-1)
    full=almost+'A'
    return [almost+'T'*t+'A','NA'+'T'*t+'U','NASNR',full+'DNA'+'T'*d+'P',
            full+'D'+'T'*t+'P',full+'SDRD'+'T'*d+'PP']
if __name__=='__main__':
    for i,(w,t,d,b,focus) in enumerate(cases,1):
        for m,s in enumerate(witnesses(i),1):
            assert len(s)<=18 and simulate(i,s)[0]!=simulate(i,s,m)[0]
            assert simulate(i,'NT')[0]==simulate(i,'NT',m)[0]
        assert simulate(i,witnesses(i)[0])[0][1]==w-1
        assert simulate(i,witnesses(i)[1])[0][2]==t
        assert simulate(i,witnesses(i)[2])[0][1]==0
        assert [simulate(i,s)[0][-1] for s in witnesses(i)[3:]]==[0,0,1]
```

### examples20.py

```python
from prior16 import CASES, replay
from score20 import *
def shrink(seq,predicate):
    assert predicate(seq)
    while True:
        for j in range(len(seq)):
            candidate=seq[:j]+seq[j+1:]
            if predicate(candidate):
                seq=candidate
                break
        else:
            return seq
if __name__=='__main__':
    batch=json.loads(Path('base.json').read_text())
    extra=json.loads(Path('extras.json').read_text())
    for (k,i,kind),job in zip(route(batch),extra,strict=True):
        if kind=='E':
            s=shrink(job['answers'][0][0],lambda seq:1 in detect(i,seq))
            print(k,i,s,simulate(i,s)[0][1],simulate(i,s,1)[0][1])
    for i,(_,ttl,width,_) in enumerate(CASES,1):
        seq='N'+'A'*(width-1)+'T'*ttl+'A'
        assert replay(i,seq)[1]==width-1 and replay(i,seq,1)[1]==width
        assert shrink(seq,lambda z:replay(i,z)!=replay(i,z,1))==seq
        print('prior',i,seq)
    for i in range(1,13):
        seq='N'+'A'*cases[i-1][0]+'D'+'T'*cases[i-1][2]+'NAP'
        assert detect(i,seq)=={4}
        print('posthoc M4',i,seq)
```

### extras.json

```text
[
  {
    "job": 16,
    "ids": [
      6
    ],
    "kind": "E",
    "start": 1798348601174609849,
    "end": 1798348604249857937,
    "answers": [
      [
        "NAAATTTAUDTP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 17,
    "ids": [
      5
    ],
    "kind": "P",
    "start": 1798348606957215369,
    "end": 1798348610368779276,
    "answers": [
      [
        "NAAUSDRDTPRPP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 18,
    "ids": [
      4
    ],
    "kind": "V",
    "start": 1798348611456195897,
    "end": 1798348618293795836,
    "answers": [
      [
        "NAAASDTNRAAADTPTPR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 19,
    "ids": [
      11
    ],
    "kind": "V",
    "start": 1798348616298012395,
    "end": 1798348623322436004,
    "answers": [
      [
        "NAAASDNAAADTTTTPRP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 20,
    "ids": [
      9
    ],
    "kind": "V",
    "start": 1798348623248366022,
    "end": 1798348628598656250,
    "answers": [
      [
        "NAUSADNRAADTPRPR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 21,
    "ids": [
      2
    ],
    "kind": "V",
    "start": 1798348628566611631,
    "end": 1798348634001011364,
    "answers": [
      [
        "NAAAADSNRAAAADTTTP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 22,
    "ids": [
      12
    ],
    "kind": "P",
    "start": 1798348642930387069,
    "end": 1798348648072396911,
    "answers": [
      [
        "NAAAASDRUDTTPRTP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 23,
    "ids": [
      4
    ],
    "kind": "V",
    "start": 1798348648441857878,
    "end": 1798348652685912064,
    "answers": [
      [
        "NAAASDNRAAADTTPP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 24,
    "ids": [
      9
    ],
    "kind": "V",
    "start": 1798348652820679202,
    "end": 1798348658690519980,
    "answers": [
      [
        "NAAUSDNAARDTPPRNAR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 25,
    "ids": [
      10
    ],
    "kind": "E",
    "start": 1798348661731868901,
    "end": 1798348664296266489,
    "answers": [
      [
        "NATTTTTAU"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 26,
    "ids": [
      12
    ],
    "kind": "P",
    "start": 1798348664025374406,
    "end": 1798348669640845161,
    "answers": [
      [
        "NAAAASDRUTDTPTP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 27,
    "ids": [
      3
    ],
    "kind": "P",
    "start": 1798348669301303617,
    "end": 1798348671948633346,
    "answers": [
      [
        "NAAAUSDRDTPP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 28,
    "ids": [
      11
    ],
    "kind": "V",
    "start": 1798348679512705369,
    "end": 1798348687341441358,
    "answers": [
      [
        "NAAASDNRAAADTTTTPP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 29,
    "ids": [
      5
    ],
    "kind": "P",
    "start": 1798348684367694965,
    "end": 1798348686898253086,
    "answers": [
      [
        "NAAUSDRDRDTPPPR"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 30,
    "ids": [
      8
    ],
    "kind": "E",
    "start": 1798348689650779691,
    "end": 1798348692390680354,
    "answers": [
      [
        "NAATTTAU"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 31,
    "ids": [
      10
    ],
    "kind": "E",
    "start": 1798348700281354329,
    "end": 1798348704623815792,
    "answers": [
      [
        "NATTTTTAU"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 32,
    "ids": [
      7
    ],
    "kind": "P",
    "start": 1798348712430522292,
    "end": 1798348716243028398,
    "answers": [
      [
        "NAAAASDRDTTPP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 33,
    "ids": [
      1
    ],
    "kind": "E",
    "start": 1798348717326683666,
    "end": 1798348722602327911,
    "answers": [
      [
        "NATTTAUDNATTTUA"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 34,
    "ids": [
      1
    ],
    "kind": "E",
    "start": 1798348721137633073,
    "end": 1798348723903915731,
    "answers": [
      [
        "NATTTAUD"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 35,
    "ids": [
      8
    ],
    "kind": "E",
    "start": 1798348726090269637,
    "end": 1798348729507475119,
    "answers": [
      [
        "NAATTTUADTTP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 36,
    "ids": [
      2
    ],
    "kind": "V",
    "start": 1798348731730424536,
    "end": 1798348737190003132,
    "answers": [
      [
        "NAAAASDNRAAAADTTTP"
      ]
    ],
    "tokens": null,
    "cost": null
  },
  {
    "job": 37,
    "ids": [
      6
    ],
    "kind": "E",
    "start": 1798348736631742805,
    "end": 1798348739728478011,
    "answers": [
      [
        "NAAATTTAU"
      ]
    ],
    "tokens": null,
    "cost": null
  }
]
```

### feedback.jsonl

```text
{"timestamp":"2026-12-27T05:20:46.486Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-20: validate job id, case ids, role and cardinality before scoring. Reject reversed records.","pr":null}
{"timestamp":"2026-12-27T05:20:46.489Z","trigger":"self-review","feedbackType":"accepted","skillId":"test-plan-review","findingFingerprint":null,"evidence":"DAT #492 P0-20: reject stale answers and timestamps outside both job boundaries. Rechecked all 38 jobs.","pr":null}
```

### freeze20.py

```python
from collect20 import *
batch=json.loads(Path('base.json').read_text())
assert base()==batch
order=route(batch)
def extra():
    return [collect(j,[i],kind) for j,(k,i,kind) in enumerate(order,16)]
results=extra()
assert extra()==results
freeze('extras.json',results)

```

### grades.json

```text
[[5], [6], [5], [], [6], [5], [6], [3, 6], [6], [5], [3, 6], [5], [5], [5], [5], [5], [], [], [1, 2], [3, 6], [6], [6], [], [5], [3], [1, 2], [5], [], [], [3, 6], [], [5], [], [6], [6], [3, 6], [5], [6], [5], [5], [5], [3, 6], [], [6], [3, 6], [6], [6], [5], [6], [5], [3], [3, 6], [6], [], [6], [6], [5], [5], [5], [5], [5], [6], [5], [6], [5], [2], [], [5], [1, 2], [1, 2], [5], [], [6], [5], [], [], [], [6], [6], [6], [], [6], [], [5], [6], [1, 2], [], [5], [6], [5], [6], [6], [5], [3, 6], [6], [6], [], [], [], [5], [5], [5], [6], [3], [6], [1, 2], [5], [5], [5], [], [5], [], [1, 2], [5], [1, 2], [3, 6], [6], [5]]
```

### mask20.py

```python
from collect20 import *
batch=json.loads(Path("base.json").read_text())
experts=json.loads(Path("extras.json").read_text())
lines=[(i,s) for job in batch+experts for i,pair in zip(job['ids'],job['answers'],strict=True) for s in pair]
permutation=list(range(len(lines)))
random.Random(720).shuffle(permutation)
Path('../blind/traces').write_text(''.join('%d %s\n'%lines[idx] for idx in permutation))
Path('../key').write_text(json.dumps(permutation))
```

### model20.py

```python
# quota, lifetime, response delay, renew extension, focus
cases=[(2,3,2,1,'E'),(4,4,3,2,'V'),(3,2,1,3,'P'),
       (3,4,2,2,'V'),(2,2,1,2,'P'),(4,3,1,2,'E'),
       (4,5,2,1,'P'),(3,3,2,3,'E'),(2,4,1,3,'V'),
       (2,5,3,2,'E'),(3,5,4,1,'V'),(4,4,2,3,'P')]

def simulate(i,seq,m=0):
    quota,life,delay,bonus,_=cases[i-1]
    now=gen=n=deadline=total=0
    locked=extended=False
    queue=[]
    saved=None
    seen=set()
    obs=[]
    coverage=set()
    for op in seq:
        reply='-'
        if op=='T':
            now+=1
        elif op=='N':
            gen+=1
            n=0
            deadline=now+life
            locked=extended=False
        elif op=='U' and gen and not locked and not extended and n:
            if now<deadline or (m==2 and now==deadline):
                deadline+=bonus
                extended=True
        elif op=='A' and gen and not locked and n<quota:
            if now==deadline:
                coverage.add('E')
            if now<deadline or (m==1 and now==deadline and n==quota-1):
                n+=1
        elif op=='S':
            saved=(gen,n,deadline,locked,extended)
        elif op=='R' and saved:
            if saved[0]!=gen:
                coverage.add('V')
                if m==3 and saved[1] and not locked:
                    n=saved[1]
            elif gen not in seen:
                gen,n,deadline,locked,extended=saved
        elif op=='D' and n==quota and not locked and now<deadline:
            queue.append((gen,now+delay,deadline))
            locked=True
        elif op=='P' and queue and queue[0][1]<=now:
            e,ready,d=queue.pop(0)
            if e in seen:
                coverage.add('P')
            live=now<d or (m==5 and now==d)
            current=e==gen or (m==4 and e!=gen and n>0 and not locked)
            first=e not in seen or (m==6 and e in seen and e==gen)
            if live and current and first:
                reply='+'
                total+=1
                seen.add(e)
                locked=True
        obs.append(reply)
    return (''.join(obs),n,deadline,locked,total),coverage
```

### negative20.py

```python
from score20 import *
from copy import deepcopy
def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('accepted invalid record')
b,e=[json.loads(Path(n+'.json').read_text()) for n in ('base','extras')]
reject(score,b,e[::-1])
reject(score,b[::-1],e)
reject(score,b,e[:-1])
for field,value in [('job',-1),('ids',[100]),('kind','?'),('answers',[])]:
    changed=deepcopy(e)
    changed[0][field]=value
    reject(score,b,changed)
for t in (0,1,3,4):
    reject(check_time,1,t,3)
check_time(1,2,3)
assert not valid('') and not valid('T'*19) and not valid('I')
for i in range(1,13):
    assert gap(i,['T','N'])
    assert not gap(i,[dict(E='N'+'T'*cases[i-1][1]+'A',V='NSNR',P='N'+'A'*cases[i-1][0]+'SDRD'+'T'*cases[i-1][2]+'PP')[cases[i-1][-1]],'N'])
print('rejected 7 mismatches and 4 invalid time windows, both routes verified')
```

### plan20.py

```python
from model20 import cases,simulate
from pathlib import Path
import random
def valid(s):
    return 1<=len(s)<=18 and set(s)<=set("NATUDSRP")
def gap(i,pair):
    return cases[i-1][-1] not in set().union(*(simulate(i,s)[1] for s in pair if valid(s)))
def prompt(ids,kind):
    task="左は時間境界、右は世代・復旧に注目して各行2列。"
    if kind=='counter':
        task+="それぞれ失敗仮説を明示的に反証する最小操作を頭の中で作る。境界の直前に必要な件数を整え、境界ちょうどに操作して観測可能な差を残す。復旧は世代交代または重複配送の後まで観測。"
    if kind in 'EVP' and len(kind)==1:
        task="専門担当として1列のみ。"+dict(E="期限ちょうどの最後の1件の追加、更新の拒否を狙う。",V="世代を跨ぐ保存復元と旧応答の混入を狙う。",P="同世代の再配送と重複応答の二重成功を狙う。")[kind]
    return Path('spec').read_text()+task+"実行・探索禁止。answerはID順に入力の各行につき1行、列間は半角空白、番号や説明は不要。\nID 上限 寿命 遅延 延長\n"+''.join(' '.join(map(str,[i,*cases[i-1][:4]]))+'\n' for i in ids)
# randomize worker numbers; four independent three-task sessions per arm
jobs=[(k,list(range(start,start+3))) for k in 'BACD' for start in [1,4,7,10]]
random.Random(1720).shuffle(jobs)
def prepare(j,ids,kind):
    p=Path('../workers')/str(j)
    p.mkdir(parents=True,exist_ok=True)
    (p/'input').write_text(prompt(ids,kind))
if __name__=='__main__':
    for j,(k,ids) in enumerate(jobs):
        prepare(j,ids,'basic' if k=='B' else 'counter')
```

### prior16.py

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

### score20.py

```python
from collect20 import *

def detect(i,s):
    if not valid(s):
        return set()
    out=simulate(i,s)[0]
    return {m for m in range(1,7) if out!=simulate(i,s,m)[0]}

def score(batch,special):
    def match(job,j,ids,kind,size):
        if (job['job'],job['ids'],job['kind'])!=(j,ids,kind):
            raise ValueError('assignment mismatch')
        if len(job['answers'])!=len(ids) or any(len(r)!=size for r in job['answers']):
            raise ValueError('missing candidate')
    for j,((k,ids),job) in enumerate(zip(jobs,batch,strict=True)):
        match(job,j,ids,'basic' if k=='B' else 'counter',2)
    order=route(batch)
    for j,((k,i,kind),job) in enumerate(zip(order,special,strict=True),16):
        match(job,j,[i],kind,1)
    waves={k:{} for k in 'BACD'}
    effort={k:0 for k in waves}
    for (k,ids),job in zip(jobs,batch,strict=True):
        effort[k]+=job['end']-job['start']
        for i,pair in zip(ids,job['answers'],strict=True):
            waves[k][i]=pair[:]
    for (k,i,kind),job in zip(order,special,strict=True):
        effort[k]+=job['end']-job['start']
        waves[k][i].extend(job['answers'][0])
    result={}
    for k,group in waves.items():
        before=[]
        after=[]
        rescue=[]
        for i in range(1,13):
            pair=group[i]
            a,b,*extra=[detect(i,s) for s in pair]
            before.append(a|b)
            after.append((a|b).union(*extra))
            rescue.append(len(after[-1]-before[-1]))
        def counts(items):
            return [sum(m in s for s in items) for m in range(1,7)]
        missing=[6-len(s) for s in after]
        gaps=[i for i in range(1,13) if gap(i,group[i][:2])]
        result[k]=dict(initial=counts(before),final=counts(after),misses=missing,
                       added=rescue,gaps=gaps,total=sum(missing),seconds=round(effort[k]/1e9,3))
    return result
if __name__=='__main__':
    print(json.dumps(score(*(json.loads(Path(n+'.json').read_text()) for n in ['base','extras']))))

```

### spec

```text
各行は異なる非同期予約サービスの初期状態から始まる。試験列を作り、仕様と未知の不具合の観測差を最大化せよ。1列1〜18操作、文字はNATUDSRPのみ。列同士はリセット。全操作の成功応答履歴と最終の件数・期限・ロック・成功合計のみ比較可能。他は不可視。無効操作は空振り。
時刻0、世代0、空から開始。Nは世代を1増し、件数0・期限=今+寿命・未更新・未ロックにする。時計、保存、配送キュー、成功済み世代集合と成功合計は維持。Tで時刻+1。
有効世代の未ロックで期限より前のみ、Aは上限まで1追加。Uは1件以上で世代ごと初回だけ期限に延長分を加算。Dは満杯ならロックし(世代,今+遅延,配送時期限)をFIFO末尾へ積む。Dで件数は変わらない。
Sは世代・件数・期限・ロック・更新済み印を保存。Rは同世代かつ成功前のみその5項目を復元（時計・配送は維持）。
Pは先頭が到着済み(今>=到着時刻)なら必ず除去。その世代が現在と一致し未成功、かつ今が配送時期限より前の場合だけ成功を返し、その世代を成功済みにしてロック、成功合計+1。
```

### verify20.py

```python
from score20 import *
from hashlib import sha256
def check():
    if not __debug__:
        raise RuntimeError('assertions required')
    b,e=[json.loads(Path(n+'.json').read_text()) for n in ('base','extras')]
    assert sha256(Path('base.json').read_bytes()).hexdigest()=='d8b8d304db9326bb7a8650b4f4f7f046ee0caa9c17e37745a85651beaa578bd2'
    assert sha256(Path('extras.json').read_bytes()).hexdigest()=='f0e2043bdbaec2c08ac89d2dce16815727da84b2bd0a7dd6ee4e093ba7b08f1a'
    for k in 'ABCD':
        assert sorted(i for arm,ids in jobs if arm==k for i in ids)==list(range(1,13))
    assert len(b)==16 and len(e)==len(route(b))==22
    assert max(j['end'] for j in b)<min(j['start'] for j in e)
    actual=[]
    for j,r in enumerate(b+e):
        if j<16:
            k,ids=jobs[j]
            kind='basic' if k=='B' else 'counter'
        else:
            k,i,kind=route(b)[j-16]
            ids=[i]
        assert r['job']==j and r['ids']==ids and r['kind']==kind and r['start']<r['end']
        for i,row in zip(ids,r['answers'],strict=True):
            assert len(row)==(2 if j<16 else 1)
            assert all(valid(s) for s in row)
            actual.extend(sorted(detect(i,s)) for s in row)
    perm=list(range(len(actual)))
    random.Random(720).shuffle(perm)
    assert len(actual)==118
    assert [actual[j] for j in perm]==json.loads(Path('grades.json').read_text())
    result=score(b,e)
    assert [result[k]['total'] for k in 'BACD']==[44,50,44,42]
    for k,r in result.items():
        assert sum(r['final'])==72-r['total']==sum(r['initial'])+sum(r['added'])
    c=result['C']
    assert sum(c['added'][i-1] for i in c['gaps'])==9==sum(c['added'])
    print('verified 38 sessions, 118 blind grades, 48 pairs')
if __name__=='__main__':
    check()
```

