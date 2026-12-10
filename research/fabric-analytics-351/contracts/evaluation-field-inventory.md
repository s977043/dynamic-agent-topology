# evaluation.yaml 18 件のフィールド別 公開可/不可 棚卸し

**G1 承認済み（2026-12-11）。W06 の開始条件（[PLAN.md §5](../PLAN.md)）を満たすまで、どのフィールドもクラウドへ送らない。**
基準 commit `d7586e399583fa822c7ba061731bc7715f0ef4b7`。対象は `experiments/EXP-001-t0-vs-t1/runs/pilot-codex/*/evaluation.yaml` の 18 件（読み取り専用）。

- 正本は [public-field-allowlist.json](public-field-allowlist.json)（`run-evaluation` source）。本表はその人間向け対応表で、`tests/test_plan_contracts.py` が「18 件に実在するリーフ全 29 件 = 本表の行 = 許可リスト + 明示拒否」を機械照合する。表と許可リストがずれるとテストが落ちる。
- 列の意味。**Bronze 送信**: Fabric（クラウド）へ送ってよいか（`可` / `検証のみ` = ローカルで形式検証に使うが保存・送信しない / `不可`）。**公開出力**: 記事・公開 Notebook・画像に出してよいか（Bronze 送信が `可` でも、出力側で再確認する）。
- 許可リストは**フィールド単位で fail-closed**。未知フィールドは「落とす」のではなくエラーにして、スキーマの追加に気づけるようにする。値は型・範囲・文字パターンも満たす必要がある。
- 観測値は 18 件の実データ。全 Run が天井値（成功・回帰 0・介入 0・適合 1.0）であることは、品質指標だけでは T0 と T1 を判断できないという Issue の問題設定そのもの。

| パス | 型 | null | 18 件の観測値 | Bronze 送信 | 公開出力 | 根拠・注意 |
| --- | --- | --- | --- | --- | --- | --- |
| `apiVersion` | string | 不可 | `dat/v1alpha1` 固定 | 検証のみ | 公開不可 | 形式検証にだけ使う。分析テーブルに列を作らない |
| `kind` | string | 不可 | `RunEvaluation` 固定 | 検証のみ | 公開不可 | 同上。別 kind の混入検出に使う |
| `metadata.runId` | string | 不可 | 18 種（一意） | 可 | 公開可 | 実験 ID 由来の名前。UUID・パス・空白を含む値は値パターンで拒否 |
| `metadata.experiment` | string | 不可 | `EXP-001-t0-vs-t1` | 可 | 公開可 | `SYN-` 接頭辞は synthetic と判定し別領域へ |
| `metadata.scenario` | string | 不可 | 3 種 | 可 | 公開可 | 比較キー |
| `metadata.condition` | string | 不可 | `T0` / `T1` | 可 | 公開可 | 比較キー |
| `metadata.blockId` | string | 不可 | 9 種 | 可 | 公開可 | paired block のキー。scenario と組で一意（block ID は scenario 間で再利用されうる） |
| `executionContext.runtime` | string | 不可 | `codex` | 可 | 公開可 | 環境差の判定軸。レジストリ外は UNKNOWN_ENVIRONMENT で比較不可 |
| `executionContext.model` | string | 不可 | `gpt-6.1-sol` | 可 | 公開可 | 同上 |
| `executionContext.effort` | string | 可（キー欠落可） | `high` | 可 | 公開可 | 欠落は `missing`。同一 effort 制御の検査対象 |
| `outcome.taskSuccess` | boolean | 不可 | 全 true | 可 | 公開可 | 成功率の分子 |
| `outcome.regressionDetected` | boolean | 不可 | 全 false | 可 | 公開可 | 回帰率の分子 |
| `outcome.acceptanceCriteriaPassed` | integer | 不可 | 3 または 4 | 可 | 公開可 | 整数は完全一致で照合 |
| `outcome.acceptanceCriteriaTotal` | integer | 不可 | 3 または 4 | 可 | 公開可 | 0 は分母 0 として扱う（V04） |
| `collaboration.topologyAdherence` | number（0〜1） | 可（null 許容） | 全 1.0 | 可 | 公開可 | null は `not_measured`。0 や平均への混入禁止 |
| `collaboration.boundaryViolations` | integer | 不可 | 全 0 | 可 | 公開可 | 観測された 0。未観測と区別 |
| `collaboration.handoffFailures` | integer | 不可 | 全 0 | 可 | 公開可 | 同上 |
| `collaboration.humanInterventions` | integer | 不可 | 全 0 | 可 | 公開可 | 回数のみ。注意負荷は表さない（METRICS.md） |
| `evidence.requiredGates` | integer | 不可 | 全 1 | 可 | 公開可 | 証拠の十分性（独立して表現） |
| `evidence.passedGates` | integer | 不可 | 全 1 | 可 | 公開可 | 同上 |
| `evidence.completeness` | number（0〜1） | 不可 | 全 1.0 | 可 | 公開可 | 浮動小数。照合は rel_tol = abs_tol = 1e-9 |
| `evidence.verifierFalseAccept` | boolean | 可（null 許容、キー欠落可） | T1 は false、T0 は null | 可 | 公開可 | T0 の null は `not_applicable`、T1 の null は `not_measured`、キー欠落は `missing` |
| `efficiency.agentInvocations` | integer | 不可 | 1 または 2 | 可 | 公開可 | 整数は完全一致 |
| `efficiency.coordinationTransitions` | integer | 不可 | 0 または 2 | 可 | 公開可 | 協調コスト |
| `efficiency.inputTokens` | integer | 不可（キー欠落可） | 59456〜183853 | 可 | 公開可 | 欠落は `missing`。片方だけでは total を作らない |
| `efficiency.outputTokens` | integer | 不可（キー欠落可） | 314〜1137 | 可 | 公開可 | 同上 |
| `efficiency.wallClockMs` | integer | 不可 | 26000〜92000 | 可 | 公開可 | run-kit-g の Run は秒精度の近似（DECISION.md 開示事項 6）。0 は分母 0 |
| `verdict` | string | 不可 | 全 `pass` | 可 | 公開可 | enum `pass` / `fail` / `inconclusive` のみ |
| `notes` | string | 可（キー欠落可） | 18 件すべて異なる自由文（502〜2810 文字） | 不可 | 公開不可 | **送信禁止**。Run ごとの観測詳細、時刻、内部の参照を含む自由文。UUID は検出されなかったが、検出されなければ送ってよい、とはしない（自由文は内容を保証できない）。`/work/AGENTS.md` 等のパスが 1 件含まれる |

## 取り込み側の扱い

- `notes` の代わりに、比較除外の理由は [curated-seed.json](curated-seed.json) の人手確認済み行（理由コードと出典アンカー付き）から付ける。自由文を要約して送る経路は作らない。
- 派生列（`total_tokens` など）は元の 2 列が両方 `observed` のときだけ作り、片方が欠けたら null と理由を保存する（`compare_paired_blocks.py` と同じ規則）。
- `run-meta.yaml` は `spec.repetition` / `spec.executionOrder` / `spec.freshWorkspace` だけ許可し、`spec.workspaceId` と `spec.promptSha256` は拒否する。`trace.yaml`・`execution-attestation.yaml`・`evidence.txt`・`prompt.md`・`patch.diff`・`runs/infrastructure-failures/**` はファイル単位で送信禁止（[data-dictionary.md](data-dictionary.md) §5）。
