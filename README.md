# Dynamic Agent Topology (DAT)

[日本語](README.md) | [English](README_en.md)

> **そのタスク、AIエージェントをもう1人増やす価値はありますか？**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Status: Manual adoption-ready](https://img.shields.io/badge/Status-Manual%20adoption--ready-green.svg)](docs/NORTH_STAR.md)
[![CI](https://github.com/s977043/dynamic-agent-topology/actions/workflows/spec-lint.yml/badge.svg)](https://github.com/s977043/dynamic-agent-topology/actions/workflows/spec-lint.yml)
[![CodeQL](https://github.com/s977043/dynamic-agent-topology/actions/workflows/codeql.yml/badge.svg)](https://github.com/s977043/dynamic-agent-topology/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/s977043/dynamic-agent-topology/badge)](https://scorecard.dev/viewer/?uri=github.com/s977043/dynamic-agent-topology)

Dynamic Agent Topology（DAT）は、タスクを確実に解決できる最も単純なチーム構成を選ぶための、プロバイダーに依存しない仕様とSkillです。検証役やレビュー担当を加えたときの成果を、トークン消費量・所要時間・人間の確認負担と照らし合わせます。実行方法は利用者が決めます。DATがエージェントを起動したり、設定を自動変更したりすることはありません。

DATは他の関連プロジェクトや非公開リポジトリを前提としない独立したOSSを目指します。[設計方針](docs/ARCHITECTURE.md#standalone-oss-design)

- **結果を確かめる** — [Quick Demo](#demo) で公開記録を再集計（APIキー不要）
- **自分で試す** — [最初のタスク](examples/first-task/README.md) · [Claude Code](docs/guides/claude-code.md) · [Codex](docs/guides/codex.md)
- **仕組みを知る** — [図解ガイド](docs/ARCHITECTURE_GUIDE.ja.md) · [ドキュメント一覧](docs/README.md)
- [よくある質問とトラブルシューティング](docs/FAQ.md)

<a id="demo"></a>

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

[出力例](examples/quick-demo/README.md) と見比べたら、[最初のタスク](examples/first-task/README.md) で構成を選んでみましょう。デモは公開記録を読み取ります。自分のタスクでAIを使う際には、利用環境に応じて料金が発生することがあります。

## 5 分で試す

Skill は 2 つだけです。`dat-select` が着手前に構成を選び、`dat-observe` が完了時に記録・集計します。Skill は構成を提案・記録するだけで、ランタイムの設定は変更しません。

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

## 構成の選び方

固定手順で解けるなら、まず自動処理（P0）を検討します。判断が必要な作業は単独エージェント（T0）を基準に、独立した検証役の追加（T1）、レビュー担当の追加（T2）、専門チーム（T3）を比較します。複雑な構成を採用するのは追加の負担に見合う根拠があるときだけです。

| 構成 | 中身 | 位置づけ |
|---|---|---|
| [P0](baselines/P0_deterministic_pipeline.yaml) Deterministic Pipeline | エージェントを使わず、スクリプトやツールだけで処理する | 比較の基準 |
| [T0](topologies/canonical/T0_single_agent.yaml) Single Agent | 1人のエージェントが作業する | 比較の基準 |
| [T1](topologies/canonical/T1_worker_verifier.yaml) Worker → Verifier | 作業役に、独立した検証役を加える | 検証する仮説 |
| [T2](topologies/canonical/T2_worker_reviewer_verifier.yaml) + Reviewer | T1 にレビュー担当を加える | 検証する仮説 |
| [T3](topologies/canonical/T3_specialized_team.yaml) Specialized Team | 専門の役割に分かれたチーム | 検証する仮説（既定にしない） |

T1〜T3 はおすすめの構成ではなく、効果を確かめる対象です。構成を選ぶ条件は [Routing Policy](policies/routing/R0_dynamic.yaml) に分けて定義しています。現行の R0 が持つのは T0・T1・T2 を選ぶ条件だけで、どれにも合わなければ `dat-select` は構成を推測せず選択保留にします。

- [設計](docs/ARCHITECTURE.md) · [用語集](docs/GLOSSARY.md) · [リポジトリ構成](docs/REPOSITORY_GUIDE.md)
- [既存プロジェクトで試す](docs/QUICKSTART.md) · [段階的な導入](docs/ADOPTION.md) · [問題の切り分け](docs/ENGINEERING_LAYERS.md)

## DAT に含まれるもの

| 提供物 | 場所 | 用途 |
|---|---|---|
| 仕様 | [topologies/](topologies/canonical/) · [roles/](roles/) · [baselines/](baselines/) · [policies/](policies/) · [schemas/](schemas/) | 構成・役割・選択ルールを YAML で定義し、JSON Schema で検証する |
| Skill | [skills/](skills/) | `dat-select` と `dat-observe`。Claude Code と Codex のプラグインとして配布 |
| 手動アダプター | [adapters/](adapters/) | Claude Code / Codex / Gemini CLI / Antigravity の機能との対応表。設定の自動適用はしません |
| 導入キット | [examples/brownfield/](examples/brownfield/README.md) · [CI の例](examples/github-actions/dat-validate.yml) | 既存プロジェクトに `.dat/` を置き、検証スクリプトで整合を確かめる |
| 実験基盤 | [experiments/](experiments/) · [記録の例](examples/experiment-run/README.md) | 実行記録（Trace）と評価（Evaluation）の形式、検証・集計スクリプト |

## これまでに分かったこと

DAT は「確かめられたこと」と「まだ分かっていないこと」を分けて公開します。

| 対象 | 確かめられたこと | まだ分かっていないこと |
|---|---|---|
| [EXP-001: T0 vs T1](experiments/EXP-001-t0-vs-t1/README.md)（18 Run・9 ペア） | 3種類の課題で T0・T1 とも成功率 100%。T1 の平均トークン消費量は 2.21倍。この条件では T0 を維持（[判断の根拠](experiments/EXP-001-t0-vs-t1/DECISION.md)） | T0 が失敗する難しい課題や、ほかのモデル・ランタイムでの効果 |
| [外部プロジェクトへの導入](docs/DOGFOODING.md) | PR とマージ後の main で検証に成功 | 生産性への効果 |

EXP-001 では、課題・ランタイム・モデル・Effort をそろえて T0 と T1 を繰り返し実行し、成功率のほかにリグレッション、人間の介入、トークン、所要時間、構成どおりに動いたか、検証役の見逃しを評価しました。DAT は構成全体だけでなく、役割・Skill・検証役といった**個々の要素がどれだけ効いたか**も、要素の有無だけを変えた対比較で評価する方針です。「呼ばれた」は効果の証拠ではありません。[実験の進め方](docs/EXPERIMENTS.md#capability-level-ablation) · [指標](docs/METRICS.md#capability-contribution)

## 現在の状況

DAT はいま、仕様を増やす段階ではなく**根拠を集める段階**にあります。EXP-001 の Pilot は実測と結果レビューを終えました。

- 実測: **18 / 18 ACCEPT、9 / 9 ペア**（[Issue #15](https://github.com/s977043/dynamic-agent-topology/issues/15)）
- 判断: **PILOT COMPLETE — Keep T0**（[DECISION.md](experiments/EXP-001-t0-vs-t1/DECISION.md)）
- Feature Freeze: **COMPLETED**（revision 3 の実験スナップショットは保持。[Freeze policy](experiments/EXP-001-t0-vs-t1/pilot/FREEZE.md)）
- 新しい構成・選択ルールの拡張・Research / Production Profile の設計: **研究候補として個別に検証**（未採用）

EXP-001 の実測で使った実行と記録の手順は [EXP-001 Execution Handoff](docs/EXP-001_EXECUTION.md) と [Artifact Capture Guide](docs/EXP-001_ARTIFACT_CAPTURE.md) に残しています。

## 根拠の扱い方

DATは既存研究・公式知見をそのまま流用せず、**Source ClaimとDAT側の採用判断を分離**して管理します。

Sourceの参照・採用状態は [knowledge/sources.yaml](knowledge/sources.yaml) に記録します。`adopted` が空のSourceは参照・調査済みでも、現在のDAT契約へ採用されたことを意味しません。Research candidateと採用済み原則の境界、追加・再評価ルールは [Knowledge Base](knowledge/README.md) を参照してください。

## 参加する

試した結果の共有がいちばんの貢献です。うまくいかなかった例や、構成を増やしても効果がなかった例も歓迎します。[Issue Form](https://github.com/s977043/dynamic-agent-topology/issues/new/choose) を用途で選んでください。

- **First use feedback** — 初めて試した感想、迷った箇所
- **Usage or adoption question** — 使い方や導入の相談（[SUPPORT.md](SUPPORT.md)）
- **Bug report** — 仕様・検証スクリプト・例・ドキュメントの不具合
- **Proposal / Research or design proposal** — 課題や研究に基づく変更の提案

Pull Request の前に [CONTRIBUTING.md](CONTRIBUTING.md) を、コミュニティ基準は [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) を参照してください。

セキュリティ上の問題は公開Issueへ詳細を書かず、[SECURITY.md](SECURITY.md) の手順で報告してください。

## 引用

研究や公開する技術文書で DAT を使う場合は、[CITATION.cff](CITATION.cff) の情報で引用してください。GitHub の「Cite this repository」からも取得できます。

## Changelog

公開済みversionと未Releaseの変更は [CHANGELOG.md](CHANGELOG.md) を参照してください。

## License

MIT
