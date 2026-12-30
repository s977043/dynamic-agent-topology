# Verification loop 506 — Shadow / HOLD

このディレクトリで `python -m unittest discover` を実行。標準Pythonのみ。正式判定・CI・他OSSに接続しない。

非公開の合成12件に対する割付・裁定後の集計器を固定。最終評価は対象外。
~~~
6faa96011ec86a53c41d5c7cce9414e5ef580945a977d3d30d003c05f4732ed6  plan.py
eab68e4de2d0338bad2fc11bbeaf77475871be25fc8cccdae140de67fba504ba  probes.py
d965342d7c9ff036c7c2a82e5c3a0e911e01689fd2de51c5d2b4d0ae6b2396cf  score.py
2d1a84780409bd02a6bb0180305c900a83c31e5212dd98c967e9410dcba2e28a  test_plan.py
961ac88203947be2a10c627a36c0ee7601020cd310eddafbd5ed1dcde820043c  test_probes.py
b853b683c5fe2ba87e9872326ddf451bd0b61cd47385154e9cbce689d763666d  test_score.py
cd5f6cd53843c159f3da10f669d4adaba77e162c5ae584ddd82cec7f5d437231  assignment.json
ead5cc85a3552d74b83d16bd1d467134d62510dd64d506013afa86f91e522fc6  cases.json
0fc8b8c31e6bc157c109e288c7ea7a19d5e9bac06d2ab8abf54f43b7ff44d7d6  key.json
~~~

1. 管理者のみ plan.allocate(key) を実行。seed 506。順序 ABCD/BDAC/CADB/DCBA 各3課題。作業者には割当済み1問だけ渡す。A 現行、B 監査と反復高速化追加、C 独立QAとPBT追加、D モデル照合追加。実行者と採点者は別。
2. Hostで別smoke後、tokens, cost, seconds, cpu_seconds, rss_bytes の上限・単位と全役合算の強制停止を固定。plan.ready は数値確認のみ。未固定時は開始不可。現在CLI初期化失敗、48件すべて未開始。推定費用で補完しない。
3. probes は比較部品。Hostが同一版・試行・主体・証拠を認証し、操作到達とassertionを別記。カバレッジ署名・変異集合・検査一致時のみ速度を採用。遷移の状態ラベルには理由と副作用を含める。モデルのみの差は検出に算入しない。
4. 匿名の違反箇所・再現操作・実測を2名が独立照合、相違は第三者裁定。固定後に開鍵。score.score(schedule, rows, budget) は裁定済み case, arm, status, flagged, usage を受ける。ok の flagged は重大欠陥の正しい検出または正常対照への誤報。未実施を結果として投入しない。欠測時の主解析は重大見逃し上限、感度分析は完全ペアのみ。D−A 両側正確検定、α=.05。complete は台帳充足のみ。
5. 実行隔離・証跡認証・PBT生成・モデル実行・採点者運用・集計の独立再現は別途必要。自動採用なし。
