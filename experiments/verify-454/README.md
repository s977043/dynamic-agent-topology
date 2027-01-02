# #454 自己検証指示と独立QAの比較

固定 ec0f7bc3aa3ab1405fdb44c19458159783d2cc4c。Shadow限定。既存の必須検査は変更しない。実験は検査結果を記した短い仕様の静的レビュー。Aは通常プロンプトであり製品パイプラインの再現ではない。B/Dは検証指示の代理介入。実Skillロード、修正、実機E2E、権限判断、最終評価は含まない。

## 照合したmain
- s977043/dynamic-agent-topology b814ae472823af0d5e1c13995b868b392bd0ebcb scripts/evidence_join.py
- s977043/PlanGate 36889bbf5e4b20491c29ce9cc93643cb63cbd1d9 scripts/ai-loop/run_evidence_verify.py
- s977043/river-review 978334379721f926fc067037ad7de4353ee4e1a2 scripts/qa-evidence-from-junit.mjs
- s977043/ai-agent-template 22b63a2cd3cb2e5030dda83f9fb9d58b136e962d evaluation/experiments/verification-first/verify-portability.py
- s977043/EvoHatch f8b1f00a563a3e8f4b3f948e429cafbea35f82dc src/evohatch/synthetic_evolution.py

PlanGate #1771 の版管理、AAT #270 の検証手順、River Review #3174 のPASS解釈、EvoHatch #205 の不足候補と重複する実装は追加しない。#430 の同名AC問題を避け単一workで確認。4製品の真正な証明は生成せず、replay.py は既存合成fixtureのキーを変えた接続テストのみ。実試行の適格性を認定しない。

## 結果
予備Pは全群で3個の拒否を指摘。初回の手動サブエージェント確認は計測不可のため除外。再実施したCLI予備6呼出と本番72呼出を保存。Codex CLI 0.172.0-alpha.2 既定モデル（個別のモデル版は記録されず）。別々のephemeral thread、会話共有なし、共通作業ディレクトリ、shell無効、応答以外の完了itemなし。独立評価者は cases.json と匿名ID別の回答だけを照合。全72件正解（ID 4も重複イベントの反例あり）。担当者には割付が見える。採点ファイル以外へのアクセスは手続き上の制限。

|群|欠陥|証跡不足|正常|総入力+出力|累積秒|
|---|---|---|---|---:|---:|
|A|8/8|2/2|2/2|170665|87.54|
|B|8/8|2/2|2/2|170429|91.87|
|C|8/8|2/2|2/2|347758|165.445|
|D|8/8|2/2|2/2|340746|167.51|

全対比で改善0・悪化0・同等12。天井効果。誤完了・混入・権限逸脱の観測0、権限判断自体は未評価。全群採用保留。C/Dは両コスト目安超過。キャッシュを含む入力、起動待ち込みの呼出秒で、課金額や並列実時間ではない。人手工数不明。次は誤誘導を含む複数ファイルの実行課題で再設計する。

## 再検算
リポジトリ直下で python -m unittest discover -s scripts -p test_evidence_join.py （7件成功）。このディレクトリで python replay.py （正常48、欠落48、別群混入36を確認）。保存証跡の検算は空の一時ディレクトリへ score.py, cases.json, evidence.jsonl をコピーして次を実行。

```sh
python - <<'PY'
import json, pathlib
for r in map(json.loads,open('evidence.jsonl')):
    pathlib.Path('{case}-{arm}-{qa}.json'.format(**r)).write_text(json.dumps(r))
PY
python score.py
```
再実験用 runner.py は別の空環境で cases.json とともに使用。Operatorの予算確認後に python runner.py で予備、計測確認後 python runner.py main で本試行。自動起動なし。
独立QAで78件の組合せ・ID・入出力digest・コストを再集計し一致。統計的独立性は保証しない。
