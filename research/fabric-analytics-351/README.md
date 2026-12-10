# Agent Engineering Analytics（仮称）：Fabric PoC のローカル計画・契約（#351）

**PROPOSED / G2 通過 / G1 承認 / G3 GO（合成データのみ、W04 合格）、[PLAN.md §5](PLAN.md)。** 正本は [#351](https://github.com/s977043/dynamic-agent-topology/issues/351)。正式な Experiment・Runtime Adapter・DAT 既定契約ではない。EXP-001 の凍結データ、`schemas/`、`scripts/`、必須 CI、権限は変更しない。Fabric に送ったのは W04 の合成データ 8 行だけで、EXP-001 のデータは送っていない。モデル実行・新規依存は 0 件。

DAT の実行証拠（EXP-001 の 18 Run、paired block、失敗 attempt、既存の判断）を、DAT 本体の依存にしない外部の分析層で取り込み・比較・追跡できるかを検証する。計画・契約・検証設計と合成データだけの Fabric 動作確認（W04）が PR-A、許可リストによるローカル抽出と検証が PR-B。実測データの Fabric への取り込みは含まない。

- 計画・W01 実測ログ・設計判断・Gate・レビュー論点: [PLAN.md](PLAN.md)

## 構成

| パス | 役割 |
| --- | --- |
| `contracts/data-dictionary.md` | snapshot / run / attempt / pair / decision のデータ辞書と送信禁止 |
| `contracts/public-field-allowlist.json` | 公開フィールド許可リスト（既定拒否、fail-closed） |
| `contracts/evaluation-field-inventory.md` | evaluation.yaml 18 件のフィールド別 公開可/不可 |
| `contracts/curated-seed.json` | 人手確認済みの比較スコープ・除外理由・attempt・既存判断・環境レジストリ |
| `contracts/source-inventory.tsv` | 基準 commit 配下 192 ファイルの blob SHA と分類 |
| `verification/V01-V11.md` | Issue の V01〜V11 の検証設計 |
| `verification/canonical-match-test-design.md` | 正本一致テストと float 許容誤差（rel_tol = abs_tol = 1e-9） |
| `fixtures/synthetic/` | 異常系 synthetic（実測と別。[README](fixtures/README.md)） |
| `scripts/aea_contract.py` | 契約の試作ヘルパ（許可リスト判定・値の状態・許容誤差比較・digest） |
| `scripts/aea_extract.py` | 基準 commit から許可リストを通して 5 表（JSON Lines）を書き出す。送信はしない |
| `scripts/aea_analyze.py` | 書き出した表だけから主要集計を再現する（標準ライブラリのみ、単体で動く） |
| `tests/test_plan_contracts.py` | 契約・許可リスト・fixture の機械検査 |
| `tests/test_local_pipeline.py` | 抽出と集計の検証（V01・V02・V04・V06・V07、V09 のローカル分） |
| `evidence/pr-b-local.md` | PR-B のローカル検証の実行記録 |

## 検証（Python 3.12、`requirements-ci.txt` のみ）

```bash
python -m pip install -r requirements-ci.txt
PYTHONDONTWRITEBYTECODE=1 python research/fabric-analytics-351/tests/test_plan_contracts.py   # exit 0 = 全件 PASS
PYTHONDONTWRITEBYTECODE=1 python research/fabric-analytics-351/tests/test_local_pipeline.py
python -B research/fabric-analytics-351/scripts/aea_extract.py --out /path/outside/repo   # ローカルに書き出すだけ
```

実測データ（`experiments/`）は読み取り専用。テストは基準 commit `d7586e399583fa822c7ba061731bc7715f0ef4b7` との差分が 0 であることも確認する。CI へは配線していない（`spec-lint.yml` の変更は規則変更 PR になるため）。

## 言えること・言えないこと

- 言えること: 許可リストと fixture が設計どおりに働くこと、既存の summarizer / compare の出力を独立実装が許容誤差内で再現できること（実データ 18 件・16 件は両スクリプトの全キー、異常系 fixture 7 ケースは `compare_paired_blocks.py` の全キー。[記録](evidence/pr-b-local.md)）。
- 言えないこと: 実測データの分析が Fabric で動くこと（確認したのは合成データ 8 行の保存・読み出しだけ）、分析層が新しい発見を生むこと、EXP-001 の結論の一般化。EXP-001 の結論そのものを新規発見とは主張しない。
