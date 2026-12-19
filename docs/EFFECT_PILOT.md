# 導入効果と構成変更の効果を分ける合成例（#382）

[DS-930 §1.6.4](https://www.digital.go.jp/press/f6c7d91a-85ac-48ce-b5d8-c6dbb2495c79) を参考に、実装短縮と全体悪化が同時に起きる記録を再集計する。全数値は説明用。実測、正式な Run、製品の効果推定や採否判断には使えない。

## 入力を見る前に固定する条件

- 同一の合成チケット「検索結果ゼロ件の表示修正」、難度は小。ゼロ件時のみ指定文言を表示し、通常検索とキーボード操作の回帰試験に合格した時点を受入れとする。各ブロックは独立した反復。同じ初期版・担当体制・受入条件を使う。
- N は人手のみ、A は現行 AI、B は検証手順だけを変更した AI。モデル・effort は A/B 共通。導入は A−N、改善は B−A。N を T0 や P0 で代用しない。A を共用するので二つの差を独立標本として合算しない。
- 着手（準備開始）を0分、受入れを終了とする。初回実装完了後にレビューを依頼。待ちは依頼から初回着手まで。検証完了後に再実行と修正を順に実施。リリース後の不具合は受入れまでの時間に加えない。
- 仕様・難度・初期版・受入条件の不一致、失敗・中断は理由と件数を残し成功対から除外する。この例は全入力が条件一致・受入れ済み。片側なしは対を作らず、別ブロックから補わない。非AI実績がなければ導入は判定不能。リリース後14日間の確認済み流出件数のみ確定し、未公開・追跡中は欠測。指標別に両側が揃った差だけを等重み平均し、分母を併記する。
- 未解決リスクは受入れ時点の台帳の件数。重要度や受容可否は別途判断。AI費用は同じ月の固定費3,000円を対象全30作業に均等配賦し従量円を加算。N は契約も従量もない仮定で0円。従量不明なら総額も不明。実運用では配賦対象と期間を先に確定する。

## 何を追加で記録するか

|対象|既存の情報|補助記録と限界|
|---|---|---|
|経過・待ち|[METRICS](METRICS.md) の wallClockMs は Run の経過|チケット着手・依頼・レビュー開始・受入れ時刻が必要。Run外の待ちは復元不能|
|レビュー実働・総人時|humanInterventions は回数。[注意時間の試行](HUMAN_ATTENTION_PILOT.md) に区間の記録例|担当別の準備、実装、レビュー・検証、再実行、修正の区間が必要。自動実行時間から人時は得られない|
|品質・リスク|taskSuccess は当該タスクの成否|リリース日、追跡終了日、流出・残存リスクの台帳を紐付ける。追跡中は確定不可|
|費用|totalTokens は量|従量明細・契約額・配賦母数が必要。トークン数だけで金額を推定しない|

[ペア比較](../scripts/compare_paired_blocks.py) の差の向きと欠測の扱いを踏襲する。人手作業に架空の RunEvaluation を作らない。初回は既存の Run 参照にチケット単位の補助表を添えれば足りる。実測では担当別の区間記録、後日の不具合照合、月末配賦が追加負担になる。記録時間自体を別記し、負担と欠測率を確認してから標準化を検討する。

## 再集計

リポジトリ直下で次の行を実行する。Python 3.12 の標準機能のみを使う。

```sh
sed -n '/^```python$/,/^```$/p' docs/EFFECT_PILOT.md | sed '1d;$d' | python3 -
```

入力は順に準備、実装、待ち、レビュー、再実行、修正（分）、公開後の観測日数、14日内の流出件数、従量円、未解決件数。実装担当は待ち時間に作業しない。検証担当はレビュー末尾の5分に記録も行う。同一人の重複は一度だけ数え、実装担当もレビュー末尾に参加した5分は各人に計上する。総人分を60で割ると人時になる。

```python
from fractions import Fraction

manual = (10, 60, 10, 20, 5, 5, 14, 1, 0, 1)
current = (15, 30, 50, 30, 10, 15, 14, 2, 20, 2)
candidate = (15, 25, 25, 25, 5, 10, 14, 1, 10, 1)
blocks = {
    "reverse": dict(N=manual, A=current, B=candidate),
    "missing": dict(A=current, B=(15, 25, 40, 25, 5, 10, 14, 2, 20, 1)),
    "follow": dict(N=manual, A=current[:6] + (7, 0, None, 2),
                   B=candidate[:6] + (None, None, 10, 1)),
}

def metrics(arm, row):
    prep, build, wait, review, retry, fix, days, bugs, usage, risks = row
    start = prep + build + wait
    end = start + review
    accepted = end + retry + fix
    # 半開区間、分単位。重なる活動は担当者ごとに和集合を取る。
    author = set(range(prep + build)) | set(range(end - 5, accepted))
    verifier = set(range(start, end)) | set(range(end - 5, end))
    labor = len(author) + len(verifier)
    cost = None if usage is None else 3000 // 30 + usage
    if arm == "N":
        cost = 0
    return (build, accepted, wait, len(verifier) + 5, labor,
            bugs if days is not None and days >= 14 else None, cost, risks)

for label, base, new in [("adoption", "N", "A"), ("change", "A", "B")]:
    pairs = []
    for key, block in blocks.items():
        if base not in block or new not in block:
            print(label, key, "INCONCLUSIVE", sorted({base, new} - block.keys()))
            continue
        x, y = (metrics(k, block[k]) for k in (base, new))
        delta = tuple(None if a is None or b is None else b-a for a, b in zip(x, y))
        pairs.append(delta)
        print(label, key, delta)
    if not pairs:
        print(label, "INCONCLUSIVE")
        continue
    for column in zip(*pairs):
        valid = [v for v in column if v is not None]
        print(len(valid), str(Fraction(sum(valid), len(valid))) if valid else "NA")
```

## 期待値

左から実装分、リードタイム分、待ち分、レビュー・検証人分、総人分、流出件数、AI費用円、未解決件数。NA は差を計算できない。

|比較|reverse|missing|follow|指標別の有効対数 / 3|
|---|---|---|---|---|
|導入 A−N|−30, +40, +40, +10, 0, +1, +120, +1|INCONCLUSIVE（Nなし）|−30, +40, +40, +10, 0, NA, NA, +1|2,2,2,2,2,1,1,2|
|改善 B−A|−5, −45, −25, −5, −20, −1, −10, −1|−5, −30, −10, −5, −20, 0, 0, −1|−5, −45, −25, −5, −20, NA, NA, −1|3,3,3,3,3,2,2,3|

導入の平均は reverse 列に等しい。改善の平均は −5, −40, −20, −5, −20, −1/2, −5, −1。reverse の手計算では N/A/B の経過が110/150/105分、総人分が105/105/85分となる。導入例は実装が30分短縮しても受入れが40分遅れ、総人時は変わらない。改善例で観測した短縮を導入効果には転用できない。
