# Dynamic Agent Topology (DAT)

[日本語](README.md) | [English](README_en.md)

> **AIソフトウェア開発のための、適応的かつEvidence-drivenなAgent Topology。**  
> **どのAgent Topologyが、どの条件で、どれだけのコストに対して有効なのか？**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Status: Manual adoption-ready](https://img.shields.io/badge/Status-Manual%20adoption--ready-green.svg)](docs/NORTH_STAR.md)
[![CI](https://github.com/s977043/dynamic-agent-topology/actions/workflows/spec-lint.yml/badge.svg)](https://github.com/s977043/dynamic-agent-topology/actions/workflows/spec-lint.yml)
[![CodeQL](https://github.com/s977043/dynamic-agent-topology/actions/workflows/codeql.yml/badge.svg)](https://github.com/s977043/dynamic-agent-topology/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/s977043/dynamic-agent-topology/badge)](https://scorecard.dev/viewer/?uri=github.com/s977043/dynamic-agent-topology)

**Dynamic Agent Topology (DAT)** は、AI Agent Teamの構造を設計・選択・評価・改善するための、Provider非依存の仕様と実験基盤です。

DATは、次の原則から始めます。

> **タスクを確実に解ける、最も単純なTopologyを使う。**  
> **追加の協調コストを正当化できるEvidenceがあるときだけ、Topologyを複雑化する。**

ここでいう協調コストには、TokenやLatencyだけでなく、人間の監督・割り込み・同時判断の増加も含みます。

AIエージェント（オーケストレーター）が、タスクに必要な最も単純なチーム構成を根拠付きで選び、実行を記録して振り返るための、ランタイム非依存の仕様とSkillです。構成を自動実行するものではありません。

初めてDATを知る方は、[図解アーキテクチャ解説・日本語リファレンス](docs/ARCHITECTURE_GUIDE.ja.md) から設計思想・実践例・実験結果を読めます。既存仕様の一覧は [Documentation](docs/README.md) を参照してください。

## Quick Demo｜独立した検証役を加えると何が変わる？

EXP-001 の3種類の課題では、単独のエージェント（T0）と独立した検証役を加えた構成（T1）の成功率はともに **100%** でした。T1 の平均トークン消費量は T0 の **2.21倍**。この条件では T0 を維持しました。[実験条件と判断の根拠](experiments/EXP-001-t0-vs-t1/DECISION.md)

公開済みの記録から結果を再集計できます。Python 3.12 を使った macOS / Linux の例です。セットアップ後はオフラインで実行でき、APIキーもモデルの起動も不要です。

```sh
git clone https://github.com/s977043/dynamic-agent-topology.git
cd dynamic-agent-topology
demo_env=$(mktemp -d)
python3.12 -m venv "$demo_env"
"$demo_env/bin/python" -m pip install -r requirements-ci.txt
"$demo_env/bin/python" examples/quick-demo/demo.py
```

最初の集計は完了した18件が対象です。実行環境が異なる1ペアを除いた16件でも、平均トークン比は **2.22倍** でした。ほかの課題やモデルでの効果は別途検証が必要です。

## 5 分で試す

Skill は 2 つだけです。`dat-select` が着手前に構成を選び、`dat-observe` が完了時に記録・集計します。Skill は構成を提案・記録するだけで、ランタイムの設定は変更しません。仕様と手動 adapter は下記を参照してください。

前提: `dat-select` は追加の道具なしで使えます。`dat-observe` の保存・集計には Python 3 と `jsonschema`・`pyyaml` が必要です（例: `python3 -m pip install jsonschema pyyaml`。ない場合は記録を表示するだけで保存しません）。保存にはファイル書き込みとコマンド実行の許可が要ります。プラグインの版（manifest の `version`）は Skill の更新に合わせて上がり、記録の `datVersion` に入る DAT 仕様の版（`CITATION.cff`）とは別です。

1. 入れる（Claude Code）

   ```text
   /plugin marketplace add s977043/dynamic-agent-topology
   /plugin install dat@dat-marketplace
   /reload-plugins
   ```

   Codex: `codex plugin marketplace add s977043/dynamic-agent-topology` に続けて `codex plugin add dat@dat-marketplace`。
2. 着手前に「dat-select でこのタスクの構成を選んで」と頼む。構成と理由が数行で返ります（設定は変えません）。
3. いつもどおり作業する。
4. 終わったら「dat-observe で記録して」と頼む。`scripts/run_observation.py` で検証した記録だけが、リポジトリの外（既定 `~/.dat/observations`、`DAT_OBSERVATION_STORE` で変更可）に保存されます。「dat-observe で集計して」で件数の表が出ます。
5. やめる: `/plugin uninstall dat@dat-marketplace` と `/plugin marketplace remove dat-marketplace`（Codex は `codex plugin remove dat@dat-marketplace`）を実行し、記録フォルダ（`~/.dat/observations` または `DAT_OBSERVATION_STORE`）を消します。

記録の項目と秘匿規則は [ウェーブ観察記録の設計案](docs/RUN_OBSERVATION_DESIGN.md) にあります。記録は観察件数であり、構成の優劣の根拠ではありません。

## DATが目指すもの

DATは、単に「複数Agentをどう並べるか」を定義するものではありません。

```text
Knowledge & Benchmarks
        ↓
Hypothesis
        ↓
Topology Specification
        ↓
Runtime Mapping
        ↓
Execution
        ↓
Evidence & Trace
        ↓
Evaluation
        ↓
Ablation
        ↓
Adopt / Reject / Evolve
```

Topologyを経験則だけで採用せず、**仮説 → 実行 → 証拠 → 評価 → 改善**のループで検証します。

## DATではないもの

- **固定Topologyのカタログではありません。** Canonical Topologyはベストプラクティスではなく、比較・検証するための仮説とBaselineです。
- **新しいAgent Runtimeではありません。** Claude Code / Codex / Gemini CLI / Antigravityなど、既存Runtime上での利用を想定しています。
- **Multi-Agent至上主義ではありません。** Deterministic PipelineとSingle Agentを第一級のBaselineとして扱います。
- **Agentの自己評価をGround Truthとはみなしません。** 利用可能な場合は、deterministic / observableなEvidenceを優先します。

## Topologyの中核要素

DATではTopologyを単なるPrompt Graphとして扱いません。

1. **Role Contract** — Agentが担う責務と期待される成果物
2. **Permission Boundary** — Prompt上の役割と、実際に許可されたCapabilityを分離
3. **Context Boundary** — AgentごとのContextとArtifactをスコープ
4. **Explicit Dependencies** — Agent間のhandoffや依存関係を明示
5. **Evidence** — deterministic / observable / judgment evidence
6. **Routing & Escalation** — Topologyそのものと、Topology選択ポリシーを分離
7. **Topology Adherence** — 宣言した組織構造と、実際の実行結果の一致度を評価

## Baseline / Canonical Topology

| ID | 構成 | 目的 |
|---|---|---|
| P0 | Deterministic Pipeline | Agentを使わない最小Baseline |
| T0 | Single Agent | 低coordination-costの標準Baseline |
| T1 | Worker → Verifier | 独立Verificationの価値を検証 |
| T2 | Worker → Reviewer → Verifier | 独立Judgmentの価値を検証 |
| T3 | Specialized Team | 高複雑度タスクでの専門化を検証 |

Dynamic RoutingはTopologyではなく、`policies/` 配下のControl Planeとして別に定義します。

## Dynamicとは何か

DATにおけるDynamicは、単にAgent数を増やすことではありません。

```text
Select
→ Observe
→ Escalate / De-escalate
→ Recompose
→ Evaluate
```

現在は、まず **Topology SelectionとEscalation** を中心に扱います。  
将来的には、実行中のDe-escalationやRecompositionまで検証対象にします。

## 既存プロジェクトへの導入

DAT導入は、Multi-Agent化と同義ではありません。

```text
A0 Assess
→ A1 Bind Evidence
→ A2 Observe
→ A3 Recommend
→ A4 Canary
→ A5 Dynamic
```

| Stage | 内容 |
|---|---|
| A0 Assess | Repository / CI / Runtime / 既存Agent設定を確認 |
| A1 Bind | Test / Lint / Buildなど既存Evidenceを接続 |
| A2 Observe | 現行Workflowを変更せずBaselineを取得 |
| A3 Recommend | Topologyの推奨だけを行う |
| A4 Canary | 限定したTaskでTopologyを実行 |
| A5 Dynamic | Evidenceに基づく動的なTopology適応 |

**A5に到達すること自体が成功ではありません。**  
A2 / A3 / 固定T0・T1が最適なProjectも想定しています。

まず試す場合は [Quick Start](docs/QUICKSTART.md)、設計詳細は [Brownfield Adoption Protocol](docs/ADOPTION.md) を参照してください。

失敗の切り分けと複雑化判断には [Engineering Layer Diagnostics](docs/ENGINEERING_LAYERS.md) を使います。

## 対象Runtime

DATはRuntime / Model / Roleを分離して扱います。

初期対象：

- Claude Code
- Codex
- Gemini CLI
- Antigravity

Runtime固有の差分は `adapters/` に閉じ込め、Canonical Topologyを特定Runtimeの設定形式に依存させない方針です。

## リポジトリ構成

```text
docs/         North Star / Architecture / Glossary / Metrics / Adoption
knowledge/    Source ledger / Research Note / 採用済み設計原則
schemas/      DATのMachine-readableな仕様
roles/        Canonical Role Contract
baselines/    Agentを使わないExecution Baseline
topologies/   Canonical Agent Topology
policies/     Routing / Escalation Policy
adapters/     Runtime Adapter
experiments/  実験定義・Scenario Set
fixtures/     再現可能な小規模Scenario fixture
harness/      Experiment Artifactの検証・集計Harness
examples/     Brownfield導入例
```

## Dogfooding

v0.2.1 Manual adoption kitは、外部Repository `s977043/notionnext-blog` にA2 Observe / Codex / T0固定で導入し、consumer PRとmerge後mainのDAT validationが成功しています。

詳細: [Dogfooding Evidence](docs/DOGFOODING.md)

## 最初の実験

[EXP-001: T0 vs T1](experiments/EXP-001-t0-vs-t1/README.md) では、Single Agentに独立Verifierを追加する価値を比較します。

同一Task / Runtime / Model / EffortでT0とT1を繰り返し実行し、Task SuccessだけでなくRegression、Human Intervention、Token、Latency、Topology Adherence、Verifier False Acceptを合わせて評価します。

Topology全体だけでなく、Role / Skill / Verifierなど**内部Capabilityの限界寄与**もpaired ablationで評価します。「呼ばれた」は効果の証拠ではありません。詳細は [Experiment Protocol — Capability-level ablation](docs/EXPERIMENTS.md#capability-level-ablation) と [Metrics — Capability contribution](docs/METRICS.md#capability-contributionderived-comparison) を参照してください。

全体の構成・Evidenceの到達点・Issueの関係は [Repository Guide](docs/REPOSITORY_GUIDE.md) を参照してください。

## Current Focus

EXP-001のPilot一次データ取得と結果レビューは完了しました。次の研究・実装は、検証済みEvidenceと承認済みの変更境界に基づいて個別に判断します。

- Execution tracking: Issue #15
- Empirical runs: **18 / 18 ACCEPT; 9 / 9 paired blocks** ([Issue #15](https://github.com/s977043/dynamic-agent-topology/issues/15))
- Feature Freeze: **COMPLETED**（revision 3 の実験スナップショットは保持）
- `DECISION.md`: **PILOT COMPLETE — Keep T0**（18 / 18 Run、[DECISION.md](experiments/EXP-001-t0-vs-t1/DECISION.md)）
- 新Topology / Routing拡張 / Research・Production Profile設計: **post-freeze研究候補として個別検証**（未採用）

Freeze policy: [EXP-001 Feature Freeze](experiments/EXP-001-t0-vs-t1/pilot/FREEZE.md)

Execution handoff: [EXP-001 Execution Handoff](docs/EXP-001_EXECUTION.md)

Artifact capture: [EXP-001 Artifact Capture Guide](docs/EXP-001_ARTIFACT_CAPTURE.md)

DATはいま仕様追加フェーズではなく、**Evidence acquisitionフェーズ**にあります。

## Evidence Base

DATは既存研究・公式知見をそのまま流用せず、**Source ClaimとDAT側の採用判断を分離**して管理します。

Sourceの参照・採用状態は [knowledge/sources.yaml](knowledge/sources.yaml) に記録します。`adopted` が空のSourceは参照・調査済みでも、現在のDAT契約へ採用されたことを意味しません。Research candidateと採用済み原則の境界、追加・再評価ルールは [Knowledge Base](knowledge/README.md) を参照してください。

## 現在の状態

**Manual adoption-ready（公開済みversionはGit tagとGitHub Releaseで確認してください）**

現在は、以下の土台を整備しています。

- North Star / Architecture / Glossary
- Role / Topology / Runtime / Evaluation Schema
- P0 Execution Baseline / Canonical Topology T0〜T3
- Routing / Escalation Policy
- Brownfield Adoption Protocol
- External Project Validator
- Runtime Binding / DAT Lock
- GitHub Actions integration template
- Runtime Adapter Contract
- Knowledge Base
- Schema / Semantic Validation CI
- EXP-001: T0 vs T1
- ExecutionTrace / RunEvaluation Schema
- Run Evaluationの条件別集計

別リポジトリへの手動導入と検証は可能です。Runtime Adapterの自動compile/applyとAgent実行オーケストレーションはまだ実装しません。

## Guiding Principle

> **Do not assume a topology is better. Test it.**

Topologyは「良さそうだから採用する」のではなく、Evidenceで比較し、必要ならAblationし、採用・棄却・改善を判断します。

## Contributing / Security

コントリビューションは [CONTRIBUTING.md](CONTRIBUTING.md) を参照してください。Bug / Proposal / Research Proposal / Usage Question は用途別のIssue Formを利用してください。利用・導入相談は [SUPPORT.md](SUPPORT.md)、コミュニティ基準は [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) を参照してください。

セキュリティ上の問題は公開Issueへ詳細を書かず、[SECURITY.md](SECURITY.md) の手順で報告してください。

## Changelog

公開済みversionと未Releaseの変更は [CHANGELOG.md](CHANGELOG.md) を参照してください。

## License

MIT
