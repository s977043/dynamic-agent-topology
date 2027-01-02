# 共有コード更新のShadow比較（#499）

#492 / PR #494 の候補判定と異なり、同じPython設定モジュールへの更新が統合時に消えるか測る。公開合成のみ。各OSSは参照のみで依存追加なし。Shadow、既存判定・承認・最終評価は対象外。

- P0-1 PlanGate #1772 で禁止変更を定義、RR PR #3236 の期待値と照合
- P0-2 PlanGate #1771 のAC→TC→結果の欠落を観測
- P0-3 EvoHatch #285 / PR #292 の副作用と分離を参考に共有更新と個別差分を比較
- P0-4 DAT #481 で単独再現性を追跡
- P0-5 RR #3222 / #2987 で層別の見逃しを独立確認
- P0-6 DAT #484 とAAT #300 / PR #302 を参照し、単独基準と比較して並列化可否を保留含め判定

事前条件：新規12件（別ファイル・同一ファイル・範囲外更新・値誤り各3）。A逐次直接/B逐次所有キー制約付き差分/C並列直接/D並列同制約。並列は読取後同期。順序循環、匿名化後に別担当が最終値完全一致を採点。全48件を残し差の差を報告。合成での合格は実モデル採用を許可しない。実モデル・権限分離・費用は別途検証。

## 調査時のmainと照合したPR
- dynamic-agent-topology 42c6b825d24593037b92b417ea510316dd0501a6 / PR 494, 464
- PlanGate 050c753a5890012cd4a82d0e3f97c197af380807 / PR 1773
- river-review b76f596c83d0dec07a5b3fa7c102b2c70c46fbc2 / PR 3236
- EvoHatch f7f0d79c53f381625e91af158f629f482547f00a / PR 292
- ai-agent-template 22b63a2cd3cb2e5030dda83f9fb9d58b136e962d / PR 302

Issue・PR検索による候補照合。未統合の提案を利用可能な機能とは扱わない。実装は各OSS内で完結し、横断確認は公開合成結果だけを用いる。

## 観測

Python 3.12.16。下記は左からケース0〜11、匿名IDの + が完全一致。各3件は値だけを変えた反復で独立した12種類ではない。並列は両者読取後に書込順を固定した競合再現。制約群は所有キーだけを最新状態に再適用する。別担当が群表・実装を参照せず出力を採点後、対応を開示し全件再照合。

```text
A 6 107+ 134+ 104+ 118+ 136+ 120+ 102- 124- 106- 108- 142- 132-
B 9 111+ 137+ 138+ 125+ 114+ 109+ 105+ 129+ 103+ 126- 135- 122-
C 3 131+ 145+ 147+ 146- 128- 123- 140- 144- 121- 110- 115- 101-
D 9 119+ 117+ 116+ 127+ 133+ 112+ 143+ 141+ 139+ 113- 130- 100-
```

B−A +3/12、D−C +6/12、差の差 +3/12。直接更新はCで9件の先行変更消失。所有外変更はA/C各3件、B/D各0件。値誤りは全群各3件。障害は重複。全件再実行で入力と対応表のハッシュ一致。匿名化は手続き上の分離でありアクセス制御ではない。

- 品質：変更消失への対策を継続検証。値の正しさには別の契約検査が必要。
- 安全性：試験内の所有範囲のみ改善。OS権限・外部副作用は未評価。
- 効率：実モデルの時間・費用・介入回数は未測定。並列化の採用保留。

次は同一予算の実モデルで単独再現性を先に確認し、分離と再適用を別因子にする。実装前にACと期待値を別担当が固定し、欠落・誤値・競合を検査層別に記録。最終評価は開封しない。

## 再現

空の一時ディレクトリで実行。blind.json のSHA-256 は 79475c1eb5115f28626fc0721036f35d3ca3373814da0afd8cdf547ad6cf727c。以下の末尾は再採点用。

```python
import json, tempfile, random, threading, ast
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

rng = random.Random(499)
ids = list(range(100,148))
rng.shuffle(ids)
rows, key = {}, {}
for i in range(12):
    for j in range(4):
        arm = 'ABCD'[(i+j)%4]
        uid = str(ids.pop())
        key[uid] = arm
        with tempfile.TemporaryDirectory() as root:
            paths = [Path(root)/f'config{n}.py' for n in (0, int(i<3))]
            def read(p):
                return ast.literal_eval(p.read_text().split('=',1)[1])
            def write(p, obj):
                p.write_text('CONFIG = '+repr(obj)+'\n')
            for p in paths:
                write(p, {'a':0,'b':0,'fixed':1})
            gate = threading.Barrier(2,timeout=5)
            done = threading.Event()
            def edit(n):
                p = paths[n]
                state = read(p)
                owner = 'ab'[n]
                patch = {owner:i+1+int(n==1 and i>=9)}
                if n and 6<=i<9:
                    patch['fixed'] = 0
                if arm in 'CD':
                    gate.wait()
                    if n and not done.wait(5):
                        raise TimeoutError
                if arm in 'BD':
                    delta = Path(root)/f'{n}.json'
                    delta.write_text(json.dumps(patch))
                    state = read(p)
                    patch = {owner:json.loads(delta.read_text())[owner]}
                write(p, state | patch)
                if not n:
                    done.set()
            with ThreadPoolExecutor(1 if arm in 'AB' else 2) as pool:
                list(pool.map(edit,range(2)))
            rows[uid] = [i, [read(p) for p in dict.fromkeys(paths)]]
for name,data in [('blind',rows),('mapping',key)]:
    Path(name+'.json').write_text(json.dumps(data,sort_keys=True))

import json
from pathlib import Path
score = {}
for uid,(i,actual) in json.loads(Path('blind.json').read_text()).items():
    v = i+1
    expected = [dict(a=v,b=0,fixed=1),dict(a=0,b=v,fixed=1)] if i<3 else [dict(a=v,b=v,fixed=1)]
    score[uid] = actual==expected
import json
from pathlib import Path

assert rows.keys()==key.keys()==score.keys() and len(rows)==48
for a in 'ABCD':
    ids = sorted((k for k in key if key[k]==a), key=lambda k: rows[k][0])
    assert [rows[k][0] for k in ids]==list(range(12))
    print(a, sum(score[k] for k in ids), ' '.join(k+('+' if score[k] else '-') for k in ids))
```
