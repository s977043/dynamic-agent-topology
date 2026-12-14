# 正本一致テスト設計（float 許容誤差 rel_tol = abs_tol = 1e-9）

**G2 通過（2026-12-11）。** 実行計画 v1.0 §5 の案（`rel_tol=1e-9, abs_tol=1e-9`、表示丸めと分離）を実装前に確定するための設計。試作は `scripts/aea_contract.py` の `values_match` / `diff_trees` と `tests/test_plan_contracts.py` の F・H。

## 1. 正本と比較対象

| 正本（変更しない） | 比較対象（分析側の独立実装） |
| --- | --- |
| `scripts/summarize_experiment.py` の JSON（condition 別の runs・各 mean・rate） | `aggregate_by_condition`（`sum / len`。正本は `statistics.fmean`。**別経路で実装**し、同じ関数を呼ばない） |
| `scripts/compare_paired_blocks.py` の JSON（pairedBlocks の delta・ratio、`meanTotalTokensRatio`、`meanWallClockMsRatio`、null 理由） | `derived_pairs`（block ごとの delta・ratio と平均比） |
| `DECISION.md` の表示値（18 件・16 件） | 正本の出力を表示桁で丸めた値（§4） |

分析側が Spark / SQL になる PR-C でも、比較対象を差し替えるだけで同じテストを使う。正本を呼び出す側（テスト）は正本に触れず、`PYTHONDONTWRITEBYTECODE=1` と `-B` で凍結ディレクトリに `__pycache__` を作らない。

## 2. 比較規則

| 値の型 | 規則 | 理由 |
| --- | --- | --- |
| 整数（件数、token、ms、gate 数、delta の整数） | 型も値も**完全一致**。int と float の取り違えは不一致 | 整数は誤差を許す理由がない。`1e12` と `1e12 + 1` は相対誤差では一致してしまう（テスト F に明示）ため、整数値の指標を float で比較しない |
| 真偽値 | 型も値も完全一致（`True` と `1` は不一致） | |
| 文字列 | 完全一致 | |
| null | null 同士のみ一致。null と 0・0.0 は不一致 | 欠測を 0 にしない |
| 浮動小数 | `math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)` | |
| NaN / inf | 常に不一致（正本側・分析側のどちらでも） | 異常値の素通しを防ぐ |
| キー集合 | 完全一致。余分・不足のキーは不一致 | 独立実装の取りこぼしを検出 |

`math.isclose` の定義: `|a - b| <= max(rel_tol * max(|a|, |b|), abs_tol)`。

### 許容誤差の根拠（実測値に対する余裕）

- 平均・比の演算順序の違い（`fmean` と `sum / len`、Spark の `avg`）による差は、値が 1e5 前後で 1e-11 程度以下（倍精度の丸め）。1e-9 の相対許容より十分小さい。
- 1e-9 は、意味のある差（例: token 平均 68022.0 と 68022.0004、相対 6e-9）を**検出する**大きさ。テスト F に `68022.0 vs 68022.0004 -> 不一致` を入れてある。
- 0 付近では相対許容が効かないため `abs_tol = 1e-9` が支配する（`0.0` と `5e-10` は一致、`2e-9` は不一致）。

## 3. 表示丸めとの分離

- 照合は**丸める前の値**で行う。`DECISION.md` が表示する `150080.67` と、正本の `150080.66666666666` を許容誤差で比較しない（差 3.3e-3 は許容外で、不一致になる。これは正しい動作）。
- 表示値の照合は別の検査にする: `round(正本の値, 文書の桁数) == 文書の値`。桁数は文書ごとに固定する（token 平均・wallClock 平均は小数 2〜3 桁、比は 3 桁）。試作は `tests/` H の display 検査（8 値）。
- 丸めた値を保存・集計の入力にしない（丸めの再丸めで誤差が積み重なる）。

## 4. 実データでの合格条件（試作の結果）

- 18 件: `summarize_experiment.py` の condition 別 JSON と `aggregate_by_condition` の全キーが一致。`compare_paired_blocks.py` の 9 ペアの delta・ratio・平均比が一致。

照合済みの範囲（試作）と未照合の範囲:

| 正本 | 本 PR で照合したキー（`tests/` H） | 未照合（設計のみ。PR-B・PR-C の合格条件） |
| --- | --- | --- |
| `summarize_experiment.py` | condition 別の全キー（`runs`、`taskSuccessRate`、`regressionRate`、`meanHumanInterventions`、`meanTopologyAdherence`、`meanEvidenceCompleteness`、`meanTotalTokens`、`meanWallClockMs`、`verifierFalseAcceptRate`） | なし |
| `compare_paired_blocks.py` | `pairedBlockCount`、ブロックごとの `delta.totalTokens`・`delta.wallClockMs`・`totalTokensRatio`・`wallClockMsRatio`、`meanTotalTokensRatio`、`meanWallClockMsRatio`、`invalidBlockCount` = 0、除外ブロック ID | 上記以外の `delta.*`、`nullReasons`、invalid・excluded の理由、`status` |

上表は PR-A の試作の範囲。PR-B の `tests/test_local_pipeline.py` では、右列を含む両スクリプトの全キーが 18 件・16 件で一致した（[記録](../evidence/pr-b-local.md)）。

欠測・分母 0（fixture `na-null-missing-zero`・`zero-denominator`）は、PR-A では**正本の出力**を `expect.json` と照合しただけで、分析側の変換が同じ null・理由・集計対象を出すことは検査していない。PR-B と PR-C の合格条件に次を入れる（PR-B のローカル分は 7 ケースすべて合格）: 同じ fixture を分析側の変換（ローカル・Spark）に通し、ペアの delta・ratio の null、`null_reasons`、集計に含めた Run の集合を正本の出力と照合する。
- 16 件: `summarize_experiment.py` は除外ブロックを外した 16 ファイルで実行（除外オプションがない）。`compare_paired_blocks.py` は 18 ファイルに `--exclude <blockId>=<理由>` を付けて実行（除外ブロックが入力にないとエラーになるため）。両者の入力が異なることを手順に明記する。
- 件数: run 18 / ペア 9 / 16 件は run 16 / ペア 8。各 condition 9 と 8。

## 5. 負例（テストが落ちるべき入力）

| 変更 | 期待 |
| --- | --- |
| 分析側の整数を 1 つ変える | 不一致 |
| 整数を float にする（`5` → `5.0`） | 不一致（型） |
| float を 1e-8 ずらす | 不一致 |
| float を 1e-12 ずらす | 一致 |
| null を 0 にする | 不一致 |
| キーを 1 つ足す / 落とす | 不一致 |
| NaN | 不一致 |

## 6. 範囲外・未確定

- Fabric（Spark / Delta）側の型の割り当て: token・ms・件数は BIGINT、比・平均は DOUBLE にする案。DECIMAL は使わない（正本が float のため）。G3 通過後の smoke test（W04）で確認する。
- `meanTopologyAdherence` と `verifierFalseAcceptRate` は現データでは定数（1.0 / 0.0 / null）で、許容誤差の試験としては弱い。許容誤差の挙動は synthetic の数値（テスト F）で補う。
