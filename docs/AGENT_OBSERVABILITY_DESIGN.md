# Agent Observability: 読み取り専用 projection の O0 照合（#357）

状態: **PROPOSED / O0（照合・設計）のみ。実装・実モデル起動・課金・新 Artifact は含まない。**
基準 main: `c2d65d8`（2026-12-15 取得）。追跡: [Issue #357](https://github.com/s977043/dynamic-agent-topology/issues/357)。
本書は採用、新しい正規 Artifact・schema 改定、Runtime 実行の許可ではない。

## 1. 問い

実行中または再生時の Agent の状態（実行・検証・許可・鮮度）と依存関係を、既存の契約だけで読み取り専用に表示できるか。表示できない部分はどこか。

## 2. 既存契約との照合

| 照合した正本 | 状態の表現に使えるもの | 使えないもの |
| --- | --- | --- |
| [`execution-trace.schema.json`](../schemas/execution-trace.schema.json) | `events[].sequence`・`type`（start / action / handoff / review / verify / evidence / violation / finish）・`actor`・`target`・`artifact`、`metadata.runId`・`blockId`、`runtime`、`executionSubject` | `timestamp` は任意。`attempt`・`retry`・状態・許可・採取時刻の項目がない。EXP-001 凍結原本は変更できない |
| [`run-observation.schema.json`](../schemas/run-observation.schema.json) | 完了時の `outcome`・`startedAt`・`endedAt`・`artifacts[].state`・`reviews[]`・`topologyEquivalent` | ウェーブ完了時に観測できた事実を 1 件記録する（[設計 §4](RUN_OBSERVATION_DESIGN.md)）。実行中の状態を持たず、attempt 単位の項目もない |
| [`runtime-capability.schema.json`](../schemas/runtime-capability.schema.json) | Runtime が機能を持つかの宣言（`native` / `unknown` など） | 実行時の許可状態ではない |
| `topologies/canonical/`・`baselines/` | 宣言された構成（P0 / T0〜T3） | 観測された構成ではない |
| [HUMAN_ATTENTION_PILOT](HUMAN_ATTENTION_PILOT.md)（#287） | 注意時間の手動 worksheet と paired 比較の手順 | projection の入力ではない。H1 の測定にだけ使う |

`adapters/claude-code/capabilities.yaml` と `adapters/codex/capabilities.yaml` は `runtime_hooks`・`permission_scoping` を `native` と宣言するが、実行時のイベントや許可状態の記録形式は定めていない。取り込み方は O4 で別途確かめる。2026-12-15 時点の open PR は #376（Quick Demo の回帰テスト）で、projection と対象が重ならない。#349・#351・#268 は、本書の対象（実行状態の読み取り専用表示）と責務が別で、#349 は RunObservation の比較品質、#351 は Agent Engineering Analytics の PoC、#268 は Evidence-first 方針である。

リポジトリ内に、Issue #357 のコメントにある SG-55〜60 や permission-change の語彙は見つからなかった。外部 Host の合成ケースは未照合で、本書では前提にしない。Codex の開発版 PR（コメントに挙がる #67507 など）も未確認のため、Runtime 取り込みの根拠にしない。

## 3. view model の項目と出所

projection の出力は決定論的な view model とする。項目名は候補で、既存 schema には足さない。

| view model の項目 | 出所 | 出所がないとき |
| --- | --- | --- |
| `runRef`・`blockRef` | trace `metadata.runId`・`blockId` | `unknown` |
| `actorRef` | trace `events[].actor` | `unknown` |
| `sequence` | trace `events[].sequence` | 入力順を使わず `unknown` |
| `observedAt` | trace `events[].timestamp` | `unknown`。採取時刻で代用しない |
| `collectedAt` | projection 実行時に渡す評価時刻（as-of） | 必須（再現性のため引数で固定） |
| `attemptRef` | 既存契約に項目なし | 常に `unknown`。retry を推測で作らない |
| Execution | `start` / `finish` イベントの有無 | `finish` がなければ `unknown`。`failed` / `cancelled` は `details` の自由記述に頼らず `unknown` |
| Verification | `verify` イベントと対象 `artifact` | 対象 artifact・head と証拠が一致しなければ `unknown` |
| Authorization | 既存契約に項目なし | 常に `unknown`（B1 の対象外） |
| Freshness | `observedAt` と `collectedAt` の差 | `observedAt` がなければ `unknown`。閾値の根拠がなければ `stale` と言わない |
| 宣言された依存 | `topologies/canonical/` の edge | 該当 Topology がなければ空 |
| 観測された依存 | `handoff` イベントの `actor` → `target` | なければ空。edge を補わない |

## 4. 判定: B1 で足りるか

暫定判定は次のとおり。独立レビュー後に確定する。

- **B1（静的な状態表・CLI 要約）を先に進める。** 既存の trace・RunObservation・Topology の読み取りだけで、実行（粗い）・検証・依存関係・鮮度（`observedAt` がある範囲）を出せる。
- **Authorization と attempt は既存契約で表現できない。** B1 では常に `unknown` とし、足すかどうかは schema 改定を伴うため Human 判断に回す（§8）。
- **ライブ表示は成立しない。** heartbeat も有効な閾値もない静的記録は「再生」または「静的」と明示し、ライブとして表示しない。
- C1（ローカル HTML）は、B1 を O3 で測った後に、操作負担が残る場合だけ検討する。

## 5. 変更予定・変更しないもの

| 区分 | 内容 |
| --- | --- |
| 変更予定（O1 以降、別 PR） | 非凍結の合成 fixture と期待値、決定論的な projection スクリプトとそのテスト、`spec-lint.yml` への配線（required CI workflow の変更になるため、その PR は rule-change PR として Human が merge する） |
| 変更しない | `schemas/`・`fixtures/exp-001/`・EXP-001 凍結ファイル・既存 validator の判定・Runtime 設定・権限 |
| やらない | 常駐サーバー・新 DB・LLM 呼び出し・外部 OSS の実行や依存追加・自動復旧や自動 merge・許可の付与や推論 |

## 6. 欠測と責務の境界

- 既存 log が正本。projection は再構築可能で、同じ入力と評価時刻なら同じ結果を返す。
- 根拠がない状態を成功・合格・許可済みと表示しない。矛盾する入力は `unknown` と診断にする。
- raw 入力の自由記述（`details` を含む）は出力しない。許可リストの項目だけを表示する。
- 実行完了、検証合格、承認を別の軸で保つ（Reviewer ≠ Verifier、Attestation ≠ Verification の既存分離を守る）。

## 7. O1 の実装

`python scripts/agent_observability.py <trace> --as-of <ISO 時刻> [--topology <yaml>] [--stale-after-seconds N] [--format json|table]`

- 入力は保存済みの trace 1 件で、出力は常に「再生」（`mode: replay`）。同じ入力・topology・`--as-of` なら同じ出力になる。入力ファイルは変更しない。
- §3 からの具体化: Execution は `start` と `finish` が両方あり、矛盾（`finish` 後のイベント、同じ sequence の内容違い）がないときだけ `completed`。それ以外は `unknown`。`running`・`failed` は出さない。Verification は `verify` イベントの件数だけを出し、結果は常に `unknown`（trace に合否の項目がない）。Freshness は `--stale-after-seconds` を渡し、時刻の診断がないときだけ `current` / `stale` を出す。
- 診断コードは `no_start_observed`・`no_finish_observed`・`event_after_finish`・`sequence_conflict`・`duplicate_event_ignored`・`events_out_of_order`・`timestamp_invalid`・`timestamp_after_as_of`・`timestamp_regression`・`handoff_without_target`・`violation_observed`・`topology_mismatch`・`identifier_rejected`・`input_unparseable`・`schema_invalid`。
- `details`・`artifact` は読まず、識別子（英数字と `_.:-`、64 文字以内）以外の文字列は出力しない。
- 合成ケースと期待値は [fixtures/agent-observability/cases.yaml](../fixtures/agent-observability/cases.yaml)、テストは `scripts/test_agent_observability.py`（`spec-lint.yml` に配線）。既存のサンプル trace（`examples/experiment-run/`）では、actor 数が `summary.agentInvocations`、観測した handoff 数が `summary.coordinationTransitions` と一致することも確かめる。
- 限界: 識別子の形式を満たす秘密値は出力に残り得る。実ランタイムのイベントは扱わない（O4）。

## 8. 決定待ち

| 項目 | 決める人 | 推奨 |
| --- | --- | --- |
| Authorization・attempt を表す項目を既存 schema に足すか | Human | 足さず、B1 では `unknown` のまま測る。必要性が実測で出たら別 Issue |
| O3（合成 fixture での故障注入・再生と、非機密の既存記録での shadow 比較）への着手 | Operator | O1 の PR が merge されたあと、対象記録を Operator が許可する |
| 実モデル起動・課金・Runtime 取り込み（O4） | Human / Operator | 本書の範囲外 |
