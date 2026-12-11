# 分析専用データ辞書（Agent Engineering Analytics・仮称）

**G2 通過・G1 承認済み（2026-12-11）。** DAT 本体の新しい artifact kind ではなく、`schemas/` も増やさない。分析層が内部で使う契約で、DAT の 5 plane・Runtime Mapping・Control Plane は変更しない。基準 commit は `d7586e399583fa822c7ba061731bc7715f0ef4b7`。

機械可読な正本は次の 3 つ。本書は人間向けの対応表で、食い違ったら JSON と `tests/test_plan_contracts.py` を正とする。

| ファイル | 役割 |
| --- | --- |
| [public-field-allowlist.json](public-field-allowlist.json) | 送信してよいファイルとフィールド（fail-closed） |
| [curated-seed.json](curated-seed.json) | 人手確認済みの比較スコープ・除外理由・attempt・既存判断・環境レジストリ |
| [source-inventory.tsv](source-inventory.tsv) | 基準 commit の `experiments/EXP-001-t0-vs-t1` 配下 192 ファイルの blob SHA と分類（退避ディレクトリ名の session ID は `<session-dir>` に置換して記載） |

## 概念の区別

| 概念 | 何か | 何ではないか | 物理表 |
| --- | --- | --- | --- |
| Run | 完了し評価済みの 1 実行（evaluation.yaml 1 件）。成功率・平均の分母 | 失敗・中断した試行ではない | run |
| Attempt | 完了 Run にならなかった、記録のある試行（インフラ失敗・未起動・中断） | Run の分母ではない。記録のない試行の推定でもない | attempt |
| Paired Block | 同じ scenario・block の T0 と T1 の Run の組と、比較スコープ | 判断ではない。成立しても採用を意味しない | pair |
| Decision | 既存の判断記録（DECISION.md）の転記と適用範囲 | 分析結果から自動生成した採用・実行許可ではない | decision |
| Snapshot / Provenance | 取り込み元の commit・path・blob SHA・許可リスト版・変換版の固定 | 取り込み時刻で識別しない。別 snapshot と混ぜない | snapshot（+ 各行の `source_*`） |

混同しやすい 3 組:

- **完了 Run と失敗 attempt**: 成功率は完了 Run 18 件を分母にする。attempt は件数と分類を別に示し、分母に足さない（「18/18 成功」は「全試行が成功」ではない）。
- **欠測と 0**: 観測された 0 は `observed`。値がない（`missing`）・測っていない（`not_measured`）・構造上ない（`not_applicable`）は null と state で持ち、0 で埋めない。0 の分母は比を null にする。
- **比較が成立することと判断できること**: `comparable`（構造的に対になり環境が登録済み）は比較の前提にすぎない。判断できるかは、証拠の十分性（`evidence_gate_state`）と、既存判断の根拠スコープとの一致（`decision_scope_match`）で別に示す。成立していても判断の根拠がないスコープでは判断を表示しない。

## 0. 共通規約

- **既存の定義が正本**。指標の意味は `docs/METRICS.md`、集計は `scripts/summarize_experiment.py`、ペア比較は `scripts/compare_paired_blocks.py`。分析層は置き換えず、独立実装を持つ場合は正本との一致をテストする（[V02 設計](../verification/canonical-match-test-design.md)）。
- **値の状態（value_state）**を 4 つに分け、0 に潰さない。

| state | 意味 | 例 |
| --- | --- | --- |
| `observed` | 値が記録されている（0・false を含む） | `humanInterventions: 0` |
| `not_applicable` | 構造上あり得ない | T0 の `verifierFalseAccept: null`（Verifier がいない） |
| `not_measured` | あり得るが計測されていない（null） | `topologyAdherence: null`、T1 の `verifierFalseAccept: null` |
| `missing` | キーがない | `inputTokens` の欠落 |

- `run_kind` は `real` / `synthetic`。`experiment` が `SYN-` で始まるものは synthetic で、別テーブル（または別 Workspace）に置き、実測の集計・スコープ・snapshot に混ぜない。
- 浮動小数は rel_tol = abs_tol = 1e-9 で照合し、整数・真偽・文字列は完全一致（[設計](../verification/canonical-match-test-design.md)）。表示用の丸めとは分ける。
- 時刻は `snapshot.ingested_at` だけ。安定 digest・行・集計には使わない。
- **物理テーブルは 5 つ**（snapshot / run / attempt / pair / decision）。Issue のテーブル候補のうち `experiments` は run の distinct による view、`evidence` は run の `source_*` 列と `v_evidence_trace` view で代替する（独立した本文テーブルは作らない。evidence の本文は送信禁止）。

- **Fabric の Delta 表での型**: 列の型と null の可否は [fabric/v08_run.py](../fabric/v08_run.py) の `DDL` で宣言し、実際の表と照合する。snapshot の `sources`・`experiment_spec`・`curated_seed` は JSON 文字列で持つ。

## 1. snapshot（キー: `snapshot_id`）

| 列 | 型 | null | 出所 | 備考 |
| --- | --- | --- | --- | --- |
| `snapshot_id` | string | 不可 | 導出 | `snap-` + `stable_input_digest` 先頭 16 桁。synthetic は `snap-syn-` |
| `run_kind` | enum | 不可 | 導出 | real / synthetic |
| `source_repo` | string | 不可 | 固定 | `s977043/dynamic-agent-topology` |
| `source_commit` | string(40) | 不可 | 固定 | 取り込み前に基準 commit と一致を確認。main の更新は確認するが無断で変えない |
| `sources` | array<struct(path, blob_sha, source_class)> | 不可 | `git ls-tree` | 許可された取り込み元のみ（`ALLOW_FIELDS` と `CURATED_REF`）。view `v_snapshot_source` で展開 |
| `allowlist_version` | string | 不可 | allowlist | 変更したら snapshot_id が変わる |
| `transform_version` | string | 不可 | PR-B で固定 | 同上 |
| `stable_input_digest` | string(64) | 不可 | 導出 | sha256(source_commit, allowlist_version, transform_version, curated seed 投影の sha256, 昇順の `path NUL blob_sha`)。時刻・ファイル列挙の順序と重複を含まない。判断・attempt・環境などの訂正は seed の投影を通じて digest を変え、送らない自由文だけの変更では変わらない |
| `expected_run_count` / `expected_pair_count` | integer | 不可 | curated seed | 18 / 9。取り込み後の実数と照合（V01） |
| `experiment_spec` | struct | 不可 | experiment.yaml の許可フィールド | 条件と統制（同一 Runtime / Model / Effort）。書き出した表だけで再集計するために持つ（V09） |
| `curated_seed` | struct | 不可 | curated seed の投影 | 比較スコープ・除外理由。同上 |
| `ingested_at` | timestamp | 不可 | 取り込み時 | digest から除外する唯一の可変メタデータ |

snapshot の同一性（出典の同一性で決める。公開内容の同一性とは別）:

| 入力の変化 | `snapshot_id` | 理由 |
| --- | --- | --- |
| 同じ commit・同じ版で再投入（時刻・列挙順だけ違う） | 同じ | 冪等（V06） |
| 同じ blob 群を別の commit から取り込む | 別 | 出典の commit が違う。前の commit を出典として残さない |
| 取り込むファイルの blob が変わる（送らない `notes` だけの変更を含む） | 別 | 出典の blob SHA が違う。公開内容が同じかは digest では判断しない |
| seed の送らない自由文だけが変わる | 同じ | seed は投影を digest に入れる |
| 許可リスト版・変換版が変わる | 別 | |

公開内容が同じかは、`snapshot_id` ではなく行の内容を比べて確かめる（公開内容の digest 列は持たない）。

再投入規則: 同じ `snapshot_id` は upsert ではなく**置換しない**。`ingested_at` 以外の行と、行数・digest・集計が一致することを確認して終了する（V06）。保存済みの `ingested_at` は初回の値を残す。別 snapshot は別 `snapshot_id` として併存し、混同しない。

## 2. run（キー: `snapshot_id` + `run_id`）

出所は `evaluation.yaml` と `run-meta.yaml` の許可リスト済みフィールドのみ。`notes` などの拒否フィールドを持つ原本は**複写しない**。許可項目だけを再直列化したものを送り、原本はローカルから出さない。ID・runtime・model・effort と取り込み元の path は EXP-001 の実際の形か列挙値に限り、git mode が通常ファイル（100644 / 100755）でないもの（symlink など）は拒否する。別の環境は取り込みの時点で拒否されるので、追加する場合は許可リストの版を上げる。型・null・範囲は [evaluation-field-inventory.md](evaluation-field-inventory.md)。

| 列 | 出所 | 備考 |
| --- | --- | --- |
| `experiment`, `scenario`, `block_id`, `condition` | evaluation `metadata.*` | block_id は scenario と組でのみ一意 |
| `runtime`, `model`, `effort` | evaluation `executionContext.*` | `effort` はキー欠落可。`env_key` = 3 者の連結。レジストリ外は `UNKNOWN_ENVIRONMENT` |
| `repetition`, `execution_order` | run-meta `spec.*` | `workspaceId`・`promptSha256` は取り込まない |
| `task_success`, `regression_detected`, `acceptance_passed`, `acceptance_total` | evaluation `outcome.*` | |
| `topology_adherence` + `topology_adherence_state` | evaluation `collaboration.topologyAdherence` | null は `not_measured` |
| `boundary_violations`, `handoff_failures`, `human_interventions` | evaluation `collaboration.*` | 観測された 0 を保持 |
| `required_gates`, `passed_gates`, `evidence_completeness` | evaluation `evidence.*` | 証拠の十分性（比較の成立とは独立） |
| `verifier_false_accept` + `verifier_false_accept_state` | evaluation `evidence.verifierFalseAccept` | T0 の null は `not_applicable` |
| `agent_invocations`, `coordination_transitions`, `wall_clock_ms` | evaluation `efficiency.*` | |
| `input_tokens`, `output_tokens`, `total_tokens`, `total_tokens_state` | evaluation `efficiency.*` | `total_tokens` は両方が `observed` のときだけ導出。欠けたら null + `missing` |
| `verdict` | evaluation `verdict` | |
| `run_kind` | 導出 | |
| `source_path`, `source_blob_sha` | evaluation.yaml | 公開指標の追跡の起点（V07）。`evidence.txt` 等の本文・パスは持たない |
| `run_meta_blob_sha` | run-meta.yaml | |

## 3. attempt（キー: `snapshot_id` + `attempt_id`）

完了 Run の分母に入れない。**記録があるものだけ**を持ち、記録のない attempt を推測で補わない。curated seed も原本は複写せず、許可リストの `curatedSeed` に列挙した列の投影だけを送る（`reasonText`・`localOnlyArtifactDir`・`note` などは落とす。未知の列と不正な値は seed 全体を拒否）。区切り文字（`.`・`[`・`]`）を含むキーや文字列でないキー、必須列の欠落、空であってはならない表（`nonEmptyArrays`）が空のものも拒否する。原本の evaluation / run-meta にも同じキー検査をかける。出所は [curated-seed.json](curated-seed.json) の人手確認済み行（出典 `docs/EXP-001_RETRY_51_ATTEMPTS.md`・`docs/EXP-001_RETRY_T1_R01.md`・`DECISION.md` の開示事項）。

| 列 | 型 | 備考 |
| --- | --- | --- |
| `attempt_id` | string | 明示的な識別子 `ATT-<runId>-<連番>`。session ID・thread ID・退避ディレクトリ名は使わない |
| `run_id` | string | 対象の Run（完了 Run と同じ ID。attempt 自体は完了 Run ではない） |
| `record_level` | enum | `artifact_backed`（退避ファイルが存在）/ `mention_only`（文書の言及のみ） |
| `failure_class` | enum | `infrastructure_failure` / `model_not_started` / `aborted` / `unknown`。記録のない分類を推測しない |
| `excluded_from_complete_denominator` | boolean | v1 は常に true |
| `source_path`, `source_anchor`, `source_blob_sha` | string | 公開文書への参照のみ |
| `counts_as_attempt` | enum | `true` / `false` / `UNDECIDED`。curated seed に記載がなければ null（推測で埋めない）（レビューで決める。[PLAN.md](../PLAN.md) §未決事項） |

表示規則: 件数は「記録済み N 件」と書き、`record_level` の内訳を必ず併記する。EXP-001 では `mention_only` の `counts_as_attempt` が `UNDECIDED` の間、「記録 3 件（artifact あり 2 件・言及のみ 1 件）」と表示し、成功率の分母は完了 Run 18 件のままにする。全 attempt の網羅率・失敗確率・成功確率を出さない。未記録分は `unknown`（0 ではない）。

## 4. pair（キー: `snapshot_id` + `experiment` + `scenario` + `block_id` + `comparison_scope`）

比較の**構造的成立**、**証拠の十分性**、**判断の有無と適用範囲**は別の列で持ち、1 つのスコアに潰さない。

| 列 | 型 | 出所 | 備考 |
| --- | --- | --- | --- |
| `comparison_scope` | enum | curated seed | `all_18`（記述的。既存判断の基礎）/ `excl_env_confounded_16`（感度分析） |
| `baseline_run_id`, `candidate_run_id` | string | run | 片側欠落なら null |
| `structural_status` | enum | 独立実装（`compare_paired_blocks.py` と全キー照合） | `paired` / `invalid` / `excluded` |
| `comparable` | boolean | 導出 | `structural_status = paired` かつ環境レジストリ内 |
| `reject_reasons` | array<enum> | 導出 | `DUPLICATE_CONDITION`, `MISSING_OR_UNEXPECTED_CONDITION`, `CONTROL_MISMATCH_RUNTIME` / `_MODEL` / `_EFFORT`, `CONTROL_MISSING_EFFORT`, `UNKNOWN_ENVIRONMENT`, `EXCLUDED_BY_SCOPE`, `UNMAPPED_PROBLEM`。正本のメッセージを対応づけ、未対応の文言は `UNMAPPED_PROBLEM` で拒否（無視しない） |
| `exclusion_reason_code`, `exclusion_ref` | string | curated seed | 例 `environment_confounded` + DECISION.md の節。自由文は送らない |
| `evidence_gate_state` | enum | run | `all_gates_passed` / `gates_not_passed` / `not_recorded`（両側の gates と completeness の記述。良否の判定ではない）。両側とも `passed_gates = required_gates` かつ completeness 1 なら `all_gates_passed`、Run が 2 件そろわなければ `not_recorded` |
| `decision_ref` | string | decision | 最終判断（`#judgment`）の参照。判断の根拠スコープ（`all_18`）の行にだけ入れ、それ以外は null。16 件の行に 18 件の判断を紐付けたら拒否（V03） |
| `decision_scope_match` | enum | 導出 | `basis`（判断の根拠スコープ。`decision_ref` あり）/ `sensitivity_only`（判断の感度分析スコープ。`decision_ref` は null で、判断行の `sensitivity_scopes` から「判断は 18 件版」と併記する）/ `none`（該当する記録なし） |
| `delta_*` | number/int | 正本と同じ式 | 片側が null なら null + 理由 |
| `total_tokens_ratio`, `wall_clock_ms_ratio` | double | 正本と同じ式 | 分母 0・欠測は null + `null_reasons`（0 や推定で埋めない） |
| `null_reasons` | array<string> | 正本の文言 | |
| `baseline_source_*`, `candidate_source_*` | string | run | 両 Run の evaluation.yaml の path / blob SHA。commit は snapshot の `source_commit` |

## 5. decision（キー: `snapshot_id` + `decision_ref`）

既存の判断記録の**転記のみ**。分析結果から採用・棄却・実行許可を自動生成しない。

| 列 | 型 | 備考 |
| --- | --- | --- |
| `decision_ref` | string | 例 `EXP-001/DECISION#judgment`、`...#criterion-2@all_18` |
| `kind` | enum | `existing_record` のみ |
| `target`, `value`, `criterion` | | 判断対象・値（`Keep T0`、基準ごとの PASS / FAIL）・基準番号（最終判断は null）。基準 1〜4 を 2 スコープ分と最終判断の計 9 行 |
| `scope` | enum | その行が記録された集計。最終判断は根拠の `all_18`。基準行は DECISION.md の照合表の列（18 件版 / 16 件版）で、16 件版は感度分析 |
| `sensitivity_scopes` | array<enum> | 最終判断だけが持つ。判定が反転しないことを確認した感度分析（`excl_env_confounded_16`）で、判断の適用範囲ではない |
| `source_path`, `source_anchor`, `source_blob_sha` | | `DECISION.md` は本文を送らず参照のみ |

16 件の図に判断を併記する場合は、判断の根拠が 18 件版で 16 件版は感度分析であることを `scope` と `sensitivity_scopes` で明示する。

## 6. 送信禁止（fail-closed の対象）

公開リポジトリのデータでも、次は Fabric に送らない。ローカルの分析・検証のためにも、許可リストにないファイルは読み込み対象にしない。

| 対象 | 理由 |
| --- | --- |
| `runs/**/evidence.txt`, `prompt.md`, `patch.diff` | 原本全文・プロンプト・差分。個人・環境のパスや内部手順を含みうる |
| `runs/**/trace.yaml`, `execution-attestation.yaml` | raw trace、session ID、thread ID |
| `runs/infrastructure-failures/**`（`evidence.txt`・`prompt.md`・`patch.diff`・`STOP-REPORT.md`・`SHA256SUMS`・`event-summary.json`・`run-meta.yaml` を含む全ファイル） | 退避した失敗 attempt の原本。**ディレクトリ名自体が session ID** |
| `evaluation.yaml` の `notes` | 自由文（Run ごとの観測詳細・時刻・参照） |
| `run-meta.yaml` の `workspaceId`, `promptSha256` | 不要。プロンプトとの紐付けを避ける |
| `DECISION.md` 本文、`experiment.yaml` の自由文 | 参照（path と blob SHA）と人手確認済みの行だけを使う |
| 隔離（quarantine）済み証拠、秘密、個人情報、モデルの生出力・内部推論 | 禁止 |
| 許可リストにない新しいファイル種別 | 既定で拒否（`DENY_UNCLASSIFIED`） |

実データでの確認: 基準 commit の 192 ファイルのうち取り込み可能なのは 37（evaluation 18 + run-meta 18 + experiment 1）。`DECISION.md` は参照のみ、107 は常時拒否、47 は未分類として拒否（[source-inventory.tsv](source-inventory.tsv)）。
