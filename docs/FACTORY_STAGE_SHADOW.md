# Software Factory の工程別観測（Shadow 試行手順）

[設計層](ENGINEERING_LAYERS.md) と [評価指標](METRICS.md) の補足。#451 の責務分離と #203 の成果単位比較を利用する。実装状況の認定や新しい採用条件は扱わない。

## P0-1 接続を棚卸しする

一つの変更を選び、既存記録から次の対応表を埋める。各行に出典、変更ID、試行ID、対象リビジョン、入出力の対応を残す。再試行は別行。両端の証跡が同一試行に結び付けば接続確認、片側のみなら片側確認、それ以外は不明。対象外は理由を明記する。例示した担当は接続済みとは限らない。

|工程|入力 → 確認する出力|
|---|---|
|Ledger|要求 → 作業ID|
|Plan|作業ID → PlanGate の計画版|
|Build|計画版 → 変更SHA|
|Review|変更SHA → River Review の指摘と対応|
|Guardrails|再発記録 → 対策候補と反例|
|Pipeline|変更SHA → 検査実行IDと結果|
|Release|検査済みSHA → 承認記録と配布版|
|Observe|配布版 → 障害・復旧記録と原因変更|
|Control room|目標・予算 → 停止や再計画の根拠|

横断工程を直列に足さない。複数変更を含む配布は個別の原因が確認できるまで帰属不明とする。

## P0-2 待ち時間を切り分ける

同じ時計の秒数で着手可能、開始、終了を記録する。欠測や逆転を別集計し、工程ごとに有効数と全件数を併記する。次は合成例。各行は独立した工程区間で、Review の2行目は再試行。

```python
from collections import defaultdict

rows = [('Review', 0, 8, 11), ('Pipeline', 0, 2, 20),
        ('Review', 12, 15, 17), ('Release', 20, None, None)]
stats = defaultdict(lambda: [0, 0, 0, 0])
for stage, ready, start, end in rows:
    s = stats[stage]  # 全件、有効、待ち秒、実行秒
    s[0] += 1
    if None in (ready, start, end) or not 0 <= ready <= start <= end:
        continue
    s[1] += 1
    s[2] += start - ready
    s[3] += end - start
assert dict(stats) == {'Review': [2, 2, 11, 5], 'Pipeline': [1, 1, 2, 18],
                       'Release': [1, 0, 0, 0]}
```

観測できた待ちは Review が最大。Release は有効数ゼロのため比較不能。並走区間を含むため全体の短縮可能時間は別途、依存関係と開始から完了までの実時間で確認する。

## P0-3 再発防止策を比較する

同一原因の独立した再発を確認し、同じ指摘の再送を除外する。例として日時固定の不足なら、指示、レビュー規則、決定的な検査、時計の注入を前提にした共通部品を候補にする。既知の失敗と正当な例外の両方を再生し、見逃し、誤検出、保守費を対で記録する。例外まで拒否する候補は見送る。強制力の自動昇格は行わない。

## P0-4 信頼の変化を観測する

同じタスク種別・リスク・構成版・観測期間で、追跡完了した変更数、原因確定の障害変更数、復旧時間、人間介入、追跡不能数を併記する。重大事故で追加確認を提案し、是正後は別の未使用調整課題で再発と副作用を確認して再評価する。追跡不能や少数例から信頼回復を推定しない。最終評価用データは使わず、権限・承認・合否には反映しない。

参考 [9工程の図解](https://x.com/pvergadia/status/2137656670142742622)・[CodeRabbit の運用報告](https://www.coderabbit.ai/blog/we-went-28x-building-trust-while-shipping-fast)
