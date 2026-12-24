# 合成記録の判読実験（#390、#391）

研究用の閲覧画面。CLIと同じ保存済み合成記録から、診断・期限切れ・実行不明を抽出する。
既存の31件には試行IDがないため、別の計画の結果を横付けしない。第2表は独立した8つの反例・対照を
同じ基準例から個別に作り、各回で照合する。行を合算しない。承認の発行、実環境との接続は行わない。

## 合成証跡の入力契約v1

実験専用のローカル契約であり、正式schemaではありません。入力元の製品名・Repositoryは指定しません。
`evidenceType` は提供者の識別子ではなく、次の4つの責務を示します。

| 種別 | dataの必須項目 |
| --- | --- |
| `specification` | `specState: current` |
| `capability` | `client`（任意の既知の実行環境名）、`capabilityDigest`、`mode: declared / observed` |
| `execution` | `execution: completed / failed / unknown`、`observedEvents`（非負整数）、`authorization: unknown / denied` |
| `verification` | `verification: passed / failed / unknown`、`audit: verified / unknown / failed`、`kind: target` |

[合成正例](../fixtures/evidence-join/synthetic.json) に全項目を収録しています。planと各recordのversionは
`v1`、照合キー7項目は完全一致、planのpinsは4種別の期待SHA256です。
recordのdigestはartifactDigestを除くソート済みJSON（空白なし、UTF-8）から計算します。
期待値は試行前に固定し、受信記録から再固定しません。sourceRevisionとprocedureRefは合成の出典情報で、
digestや種別だけでは発行主体・独立性を証明しません。

旧v0（固有提供者名を含む実験形式）および混在版はunknownの理由を保持して不適格になります（矛盾重複時はconflictが優先）。
自動変換・旧証跡の再署名・再固定は行いません。今回は公開合成正例のみを新形式で再生成します。
集計は匿名のAC別件数であり、承認や採用判断を発行しません。

## ローカル再現

Python 3.12 とリポジトリの既存検証環境を使用。信頼済みのリポジトリ内fixture専用。
生成先は作業ツリー外の新規ディレクトリにする。

```sh
work=$(mktemp -d)
python -B scripts/replay_report.py --table > "$work/O1.txt"
python -B scripts/replay_report.py > "$work/replay.html"
python -B scripts/test_evidence_join.py
python -B scripts/test_agent_observability.py
python -B scripts/test_replay_report.py
```

最後の任意のブラウザ検証のみ別途用意したPlaywrightとChromiumを使用する。
既定のブラウザか、環境変数 CHROMIUM_PATH で指定した実行ファイルを使う。
検証時はPlaywright 1.62.0、Chromium 143.0.7499.0。必須CI、依存リスト、正式schemaへの追加なし。
生成物はUTF-8で開く。上下キーで絞り込み、Tabで表に移動し矢印でスクロールする。
イベント0は欠測と区別する。適格な失敗は成功に数えない。

## 採用判断前の測定案

1. まずO1だけで診断あり・期限切れ・実行不明に該当するIDを全件列挙し、各集合の過不足、
   検証と承認の誤読、検索・絞り込み・移動の操作数、#287に沿う能動秒数と中断を記録する。
   操作負担の申告も誤答もなければ導入を見送る。
2. 負担が残る場合のみ別の同難度の合成1ペアで計測手順を試す。機械の処理時間を人の時間に換算しない。
3. 本比較前に未使用の12ペア、A=O1 / B=HTML、AB/BA各6、問題・正解・順序を固定する案。
   比較対象は両形式が表現する第1表だけ。未完了は欠測として残し全ペアが揃うまで保留。
   合格・許可の誤表示は1件で不採用。誤答・操作数の増加なし、能動時間のペア差の中央値が
   O1比20%以上短縮を候補条件とする。採否は担当者が判断する。
