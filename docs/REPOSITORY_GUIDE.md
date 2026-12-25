# Repository Guide — 仕様・Evidence・Issueの読み方

このガイドはDATの構成とIssueの関係を説明する入口です。実装契約は各Artifact、実行の最新判断は追跡Issue、公開versionはtag / Releaseを確認してください。

## 目的と利用の流れ

DATの問いは「どのAgent Topologyが、どの条件で、どれだけのコストに対して有効か」です。P0 Deterministic PipelineとT0 Single Agentを起点に、追加Roleや協調を比較実験で正当化します。詳細は [North Star](NORTH_STAR.md) と [Architecture](ARCHITECTURE.md) にあります。

既存プロジェクトのEvidenceを接続し、実行を観測して、候補構成とBaselineを比較します。静的validationのPASS、実Runtimeでの成功、Topologyの有効性には、それぞれ別のEvidenceが必要です。

## 構成と正本

| 関心 | 読む場所 | 確認すること |
|---|---|---|
| 構造・責務 | [topologies](../topologies/canonical/)、[roles](../roles/)、[baselines](../baselines/) | Node / Edge / RoleとP0の区別 |
| 選択・上限 | [policies](../policies/) | RoutingとEscalation。Topologyとは別契約 |
| Runtime対応 | [adapters](../adapters/) | [Capability status](../schemas/runtime-capability.schema.json) のnative / experimental / emulated / degraded / unsupported / unknown。宣言と権限強制の区別 |
| 契約の形・整合 | [schemas](../schemas/)、[scripts](../scripts/) | Schema検証とcross-file semantic validation |
| 外部導入 | [Quick Start](QUICKSTART.md)、[brownfield example](../examples/brownfield/) | Project / Evidence / Policy / Runtime Bindingとrevision pin |
| 観測・評価 | [experiments](../experiments/)、[Metrics](METRICS.md) | Trace、Attestation、Evaluation、比較判断 |
| Sourceと仮説 | [Knowledge Base](../knowledge/README.md)、[Research Notes](../knowledge/research/README.md) | Source claim、DAT解釈、採用状態 |
| 公開・運用 | [Public Repository Policy](PUBLIC_REPOSITORY_POLICY.md)、[Release Readiness](RELEASE_READINESS.md) | GitHub設定、candidate SHA、tag / Release |

現行 [harness](../harness/README.md) はArtifact検証・集計用です。外部導入では既存Runtime設定をManual Adapterで対応付け、Evidence commandの実行は信頼した既存CI / Runnerが担当します。DATはRuntime設定を自動compile/applyしたりAgentを起動したりしません。

### Harnessという語の範囲

`harness/` は実験Artifactのtoolingです。[PR #85](https://github.com/s977043/dynamic-agent-topology/pull/85) のAgent Development Harnessは、このリポジトリを開発するAgentのguidance・Guard・学習記録の運用です。mainへの採用状態はPRと対象revisionで確認します。[Issue #21](https://github.com/s977043/dynamic-agent-topology/issues/21) のExecutable Configuration evolutionは構成改善の研究候補で、EXP-001完了後の棚卸しによりnot plannedでcloseされています。開発環境のGuard導入を、実験Runtimeの改善Evidenceやconfiguration promotionの採用と扱いません。

## Evidenceの到達点

[Issue #5](https://github.com/s977043/dynamic-agent-topology/issues/5) はManual Adoption Kit、[#7](https://github.com/s977043/dynamic-agent-topology/issues/7) は最初の外部dogfood、[#3](https://github.com/s977043/dynamic-agent-topology/issues/3) は比較実験基盤の履歴です。[Dogfooding Evidence](DOGFOODING.md) は一つのconsumerにおけるA2 / Codex / T0導入を支持します。T1の優位性や他Runtimeでの再現を証明する記録ではありません。

EXP-001は独立Verifier追加の限界効用を比較するPilotで、18 / 18 Runの受理をもって完了しています。判断は [DECISION.md](../experiments/EXP-001-t0-vs-t1/DECISION.md) のKeep T0で、Pilot observationとして読み、他のTask・Runtime・Modelへ一般化しません。Experiment全体のRuntime候補と、Codexに固定したPilot条件を混同せず、[pilot.yaml](../experiments/EXP-001-t0-vs-t1/pilot/pilot.yaml) と [run matrix](../experiments/EXP-001-t0-vs-t1/pilot/run-matrix.yaml) を確認します。

## Issueの責務と依存関係

以下は2026-12-25にIssueのstateと本文を確認した責務マップです。closedのIssueも履歴として残しています。openのIssueをすべて載せた一覧ではありません。進捗、次の作業、CIは各Issue / PRで再確認します。

| Issue | 所有する問い・仕事 | 着手条件・最小の次アクション |
|---|---|---|
| [#15](https://github.com/s977043/dynamic-agent-topology/issues/15) | EXP-001実測・attempt disposition・Run acceptance | closed（completed）。18 / 18 Run受理、9 / 9 paired blocks、DecisionはKeep T0。T1 r01の[one-time retry](EXP-001_RETRY_T1_R01.md)は実施済みの履歴で、次アクションなし |
| [#31](https://github.com/s977043/dynamic-agent-topology/issues/31) | Git外の公開設定・ruleset・Release整合 | open。[audit_repository_settings.py](../scripts/audit_repository_settings.py) で確認できるのはメタデータ・機能・merge設定・default branchのrulesetまで。secret scanningなどのsecurity設定は監査対象外で、別に確認する。公開versionはtag / GitHub Releaseで確認する。Releaseを実験成功と扱わない |
| [#21](https://github.com/s977043/dynamic-agent-topology/issues/21) | Executable Configurationの改善・評価・昇格 | closed（not planned）。研究仮説は未検証。再開条件は、小さいPrompt / Context / Harness / 既存Policyの介入で表現・制御できない保存済みの実例が登録されること |
| [#42](https://github.com/s977043/dynamic-agent-topology/issues/42) | retry / stop / state / branch / recovery契約 | closed（not planned）。新しい契約は追加していない。再開条件は、既存のRouting / Escalation / Traceでbounded stop / retry / stateを表現できない保存済みの実例、またはそれに起因する反復的な運用負荷が観測されること |
| [#57](https://github.com/s977043/dynamic-agent-topology/issues/57) | cross-artifact provenance検証の自動化 | closed（completed）。読み取り専用の補助監査と負側testsを継続する。新しいRun acceptance gateの採用ではなく、次ExperimentのSchema変更は延期 |
| [#59](https://github.com/s977043/dynamic-agent-topology/issues/59) | Claude Code Modsの権限・監査機構 | closed（not planned）。Modsは採用していない。再開条件は、権限制御・監査でRuntimeの不足が実際に観測されること |
| [#63](https://github.com/s977043/dynamic-agent-topology/issues/63) | 永続・compiled Knowledgeのintegrity | closed（not planned）。研究ノートは残る。再開条件は、実際の作業で永続知識の不整合による失敗が観測されること |
| [#82](https://github.com/s977043/dynamic-agent-topology/issues/82) | adversarial Judgmentと疎なchallenge gate | closed（not planned）。#93のCritique比較の候補として統合され、以後の検討は#93で行う |
| [#88](https://github.com/s977043/dynamic-agent-topology/issues/88) | model escalationとcompact handoff | open。比較は未実行。EXP-001の18 Runはすべて成功したため失敗回復の母集団に転用しない。再現可能なbaseline失敗と事前登録した比較条件がそろうまで開始しない |
| [#93](https://github.com/s977043/dynamic-agent-topology/issues/93) | compound execution strategyと選択的multi-model orchestration | open。比較は未実行で、研究候補の記録が続いている。CritiqueとCascadeを分け、事前登録・独立レビュー・Operatorの条件がそろうまで実モデル比較を開始しない。Humanが同意しているのは、混合母集団の比較を#88の回復比較より先に行う順序だけ |

#21はconfiguration promotion、#42はexecution control、#82はJudgment objective、#88はmodel / context handoff、#93はcompound execution strategyの独立性を扱います。実測した最小Work Unitごとに採用・棄却・延期を判断します。研究候補の文書化は、契約の採用や実装の許可を意味しません。

## EXP-001の状態を読む際の注意

[Issue #16](https://github.com/s977043/dynamic-agent-topology/issues/16) のcloseはFreeze導入作業の完了です。Feature Freezeはrevision 3のままCOMPLETEDで、状態は [freeze.yaml](../experiments/EXP-001-t0-vs-t1/pilot/freeze.yaml) と [Freeze policy](../experiments/EXP-001-t0-vs-t1/pilot/FREEZE.md) で確認します。完了はlifecycleの状態変更であり、凍結したArtifactやEvidenceを書き換える許可ではありません。

Pilotは18 / 18 Runの受理で完了し、判断は [DECISION.md](../experiments/EXP-001-t0-vs-t1/DECISION.md) のKeep T0です。Issue #15はclosedで、受理記録と経緯の参照先として残っています。

以下は履歴です。Issue #15のT1 r01 original attemptは **ABORTED / not accepted** のまま永久保存されています。[PR #86](https://github.com/s977043/dynamic-agent-topology/pull/86) はarchive retentionのみです。その後、[#97](https://github.com/s977043/dynamic-agent-topology/issues/97) / [PR #100](https://github.com/s977043/dynamic-agent-topology/pull/100) でレビューした手順に従い、同じmatrix slotに対する**一度限りのfresh retry**を実施し、その結果が受理されました。original attemptは上書きせず、complete Runにも数えていません。このretryを含むblockの扱いと制約はDECISION.mdの開示事項にあります。

PR #100は18 / 18 complete、paired comparison、Feature Freeze revision 3、最終validation PASSという条件を変更していません。本ガイドはRun数変更、validator迂回、既存Runの再実行、または一般的なretry権限を認めるものではありません。

## 更新時の確認順

1. Issue本文の最新判断と、過去コメント・checkpointを区別する。矛盾が残る場合は正本を確認してから実行する。
2. 対象Artifact、validator、Freeze manifestを読み、変更が実験意味論に影響するか確認する。
3. Source claim、観測Evidence、解釈、判断を分けて記録する。UNKNOWNやabortedを成功へ変換しない。
4. [Contribution Guide](../CONTRIBUTING.md) とPR templateに従い、差分、根拠、検証結果を残す。
5. 実行進捗はIssueへ集約し、文書には手順・保証範囲・履歴へのリンクを残す。
