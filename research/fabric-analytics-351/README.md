# Agent Engineering Analytics（仮称）：Fabric PoC のローカル計画・契約（#351）

**PROPOSED / G2 通過 / G1 承認 / G3 GO（W04・V08 合格）、[PLAN.md §5](PLAN.md)。** 正本は [#351](https://github.com/s977043/dynamic-agent-topology/issues/351)。正式な Experiment・Runtime Adapter・DAT 既定契約ではない。EXP-001 の凍結データ、`schemas/`、`scripts/`、必須 CI、権限は変更しない。Fabric に送ったのは、W04 の合成データ 8 行と、承認済み許可リストを通した EXP-001 の snapshot（5 表）、分析コード、V06 用の合成データ 2 行、V04 の合成 fixture 28 行とその期待値だけで、原本・拒否フィールドは送っていない。モデル実行・新規依存は 0 件。

DAT の実行証拠（EXP-001 の 18 Run、paired block、失敗 attempt、既存の判断）を、DAT 本体の依存にしない外部の分析層で取り込み・比較・追跡できるかを検証する。計画・契約・検証設計と合成データだけの Fabric 動作確認（W04）が PR-A、許可リストによるローカル抽出と検証が PR-B、実測データの Fabric への取り込みと照合（V08）が PR-C、V04・V09 の Fabric 分と V03・V05 の表示が PR-D。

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
| `fabric/prepare_upload.py` | 送信前検査。許可リストを通した snapshot だけを Notebook のセルに変換する。送信はしない |
| `fabric/v08_run.py` | Fabric Notebook で動かす V08 のコード（取り込み・Delta 往復・再投入・集計・SQL 照合・図） |
| `fabric/prepare_followup.py`・`fabric/followup_run.py` | 2 つ目の Notebook セル（V04 の合成ケース、V03・V05 の表示、V09 の書き出し）を作る。実測データは含めない |
| `fabric/verify_export.py` | ダウンロードした Notebook から取り出したものだけで主要集計を再現し、このリポジトリの正本と照合する（V09） |
| `tests/test_plan_contracts.py` | 契約・許可リスト・fixture の機械検査 |
| `tests/test_local_pipeline.py` | 抽出と集計の検証（V01・V02・V04・V06・V07、V09 のローカル分） |
| `tests/test_fabric_upload.py` | 送信前検査の正常系と負例、Notebook コードのうち Spark を使わない部分（型・行・SQL 結果の照合、再投入の判定）の検査 |
| `fabric/approved-fixtures.json` | Fabric に送ってよい fixture ファイルの SHA-256。fixture を変えたらここも変わり、レビューを通る |
| `tests/test_fabric_followup.py` | 2 つ目のセルのうち Spark を使わない部分と、エクスポート検証の正常系・負例 |
| `evidence/pr-b-local.md` | PR-B のローカル検証の実行記録 |
| `evidence/pr-c-fabric.md` | PR-C の送信前検査と Fabric 実行の記録 |
| `evidence/pr-d-fabric.md` | PR-D の Fabric 実行と、エクスポートからの再現の記録 |

## 検証（Python 3.12、`requirements-ci.txt` のみ）

```bash
python -m pip install -r requirements-ci.txt
PYTHONDONTWRITEBYTECODE=1 python research/fabric-analytics-351/tests/test_plan_contracts.py   # exit 0 = 全件 PASS
PYTHONDONTWRITEBYTECODE=1 python research/fabric-analytics-351/tests/test_local_pipeline.py
PYTHONDONTWRITEBYTECODE=1 python research/fabric-analytics-351/tests/test_fabric_upload.py
PYTHONDONTWRITEBYTECODE=1 python research/fabric-analytics-351/tests/test_fabric_followup.py
python -B research/fabric-analytics-351/scripts/aea_extract.py --out /path/outside/repo   # ローカルに書き出すだけ
```

実測データ（`experiments/`）は読み取り専用。テストは基準 commit `d7586e399583fa822c7ba061731bc7715f0ef4b7` との差分が 0 であることも確認する。CI へは配線していない（`spec-lint.yml` の変更は規則変更 PR になるため）。

## 言えること・言えないこと

- 言えること: 許可リストと fixture が設計どおりに働くこと、既存の summarizer / compare の出力を独立実装が許容誤差内で再現できること（実データ 18 件・16 件は両スクリプトの全キー、異常系 fixture 7 ケースは `compare_paired_blocks.py` の全キー。[記録](evidence/pr-b-local.md)）。EXP-001 の主要集計が Fabric 上でもローカルと同じ値になること（[記録](evidence/pr-c-fabric.md)）。異常系 fixture が Fabric 上でも同じ判定になることと、Fabric からエクスポートした Notebook の中身だけで主要集計を再現できること（[記録](evidence/pr-d-fabric.md)）。
- 言えないこと: 分析層が新しい発見を生むこと、EXP-001 の結論の一般化。EXP-001 の結論そのものを新規発見とは主張しない。
