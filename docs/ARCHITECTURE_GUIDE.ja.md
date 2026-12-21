# Dynamic Agent Topology｜アーキテクチャ解説と日本語リファレンス

**AIエージェントを増やす前に、その必要性を確かめる。**

DATは、ソフトウェア開発に使うエージェントの構成を選び、実際の動きを記録し、比較実験を通じて次の判断に役立てるための、特定ベンダーに依存しない仕様・実験基盤です。エージェントの数を増やすこと自体ではなく、仕事の成果に対して複雑さが見合うかを問い直します。

| 対象仕様 | 確認基準日 | 確認対象 | 文書の位置づけ |
| --- | --- | --- | --- |
| 0.7.0（CITATION.cff） | 2026-12-07 JST | main `d7586e3` | 非規範的な解説 |

> 対象は確認時点のmain（Unreleased変更を含み得る）です。仕様バージョンとプラグインのバージョンは別です。この表の版数はmainを公開リリースと同一視するものではありません。仕様と説明に差がある場合は、正本のArtifactとSchemaを優先してください。

**読み方** — 初めての方は[全体像](#01なぜdatが必要なのか)から03章まで読み、[バグ修正の例](#06具体例小さなバグ修正をどう扱うか)で流れを追ってください。日常の開発には04〜06章と[段階導入](#09既存プロジェクトへの段階導入)、実験の根拠には07章と[EXP-001の結果](#08実測exp-001でt0を維持した理由)を参照してください。用語索引は10章、既存文書の入口は[Documentation](README.md)です。

## 01｜なぜDATが必要なのか

複数のエージェントを置くと、並列作業や独立した検証が可能になります。しかし、作業の引き継ぎ、共有コンテキスト、統合、追加のトークン、人間の監督が必要になります。単独で十分に解ける仕事に複雑なチームを置けば、品質を改善せずコストだけ増えることがあります。

DATの出発点は、**タスクを確実に解ける最も単純な構成を使い、追加の協調コストを正当化できるEvidenceがある場合だけ、より複雑な構成を標準採用する**ことです。定型処理ならAgentを使わないP0も候補です。新しい構成の価値を確かめるための限定的な比較実験と、実務への標準採用は区別します。

```mermaid
flowchart TD
 A[選択] --> B[実行・観測] --> C[比較・評価] --> D[判断]
```

- **選択**：タスクの条件と既存のPolicyを照合する。
- **実行**：既存の開発環境で作業し、何が起きたかを観測する。
- **評価**：成果、品質、安全性、時間、トークン、協調負荷を比較する。
- **判断**：証拠の適用範囲を明示し、現行維持や再実験も選択肢にする。

DAT自体は実行ランタイムでも自律オーケストレーターでもありません。現行のSkill・Manual Adapterは構成の自動適用、権限の付与、既存のエージェント設定の上書きを行いません。実行を許すかどうかは導入先の制約・権限に従います。

Dynamicは選択・複雑化・単純化・再構成を意味します。現在の実装・評価は主にSelection / Escalationを扱い、De-escalation / Recompositionは将来の検証対象です。動的適応の全機能を実装済みとは扱いません（[North Star](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/NORTH_STAR.md)）。

出典：[README](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/README.md) ／ [Architecture](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/ARCHITECTURE.md)

## 02｜5つのPlaneで責務を分離する

DATは「どの構成を定義したか」「なぜその構成を選んだか」「実際にどう動いたか」を別々に扱います。この分離が、ランタイムの差や役割追加の効果を比較する土台になります。

```mermaid
flowchart TD
 A[Desired Organization] --> B[Control Plane] --> C[Runtime Mapping] --> D[Observed Execution] --> E[Evaluation]
```

この図は5つの責務と情報の流れを示す概念図であり、実行順・権限委譲・自動実行を保証するものではありません。

| Plane | 担う責務 | 主な正本 |
| --- | --- | --- |
| Desired Organization | 役割、ノード、関係、構造制約を定義 | `topologies/`, `roles/`, `baselines/` |
| Control Plane | RoutingとEscalationを制御 | `policies/` |
| Runtime Mapping | 抽象的な役割・Capabilityを実環境へ対応付ける | `adapters/` |
| Observed Execution | 実際のAction、引き継ぎ、レビュー、違反を記録 | ExecutionTrace |
| Evaluation | 成果、根拠、準拠度、コストから評価・判断を行う | `experiments/`、RunEvaluation |

特に重要な境界は、RoleとPermission、RoleとModel、ReviewerとVerifier、VerifierとEvidence、宣言されたTopologyと実際のExecutionを混同しないことです。Runtime MappingではManual Adapterが現行の方式であり、実行時の強制を証明するものではありません。Reviewerは問題・リスク・改善案を提示し、VerifierはEvidenceを用いて受入条件を検証する役割です。どちらの判断もそれ自体がGround Truthや実際のmerge権限になるわけではありません。

障害診断では別の軸として **Prompt / Context / Harness / Loop / Graph / Evaluation** を使います。これは5 Planeの置き換えではなく、失敗時に修正する最小の対象を探すための診断レンズです。リポジトリ内の `harness/` もエージェント実行ランタイムではなく、実験Artifactの検証・集計用です。

出典：[Architecture](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/ARCHITECTURE.md) ／ [Engineering Layer Diagnostics](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/ENGINEERING_LAYERS.md)

## 03｜P0と4種類のCanonical Topology

DATの比較対象は、Agentを使わないP0と、T0〜T3の4つのAgent Topologyです。これらは成熟度の階段ではありません。T3を目指す必要もありません。

```mermaid
flowchart TD
 subgraph P0["P0 · 非Agent baseline"]
 P[決定的処理]
 end
 subgraph T0["T0 · Single Agent"]
 W0[Worker]
 end
 subgraph T1["T1 · Worker + Verifier"]
 W1[Worker] --> V1[Verifier]
 end
 subgraph T2["T2 · Reviewer追加"]
 W2[Worker] --> R2[Reviewer] --> V2[Verifier]
 end
 subgraph T3["T3 · 専門チーム"]
 P3[Planner] --> W3[Worker] --> R3[Reviewer] --> V3[Verifier]
 end
 %% 各構成を縦に並べるための非表示リンク
 P ~~~ W0
 W0 ~~~ W1
 V1 ~~~ W2
 V2 ~~~ P3
```

| 構成 | 構造 | 比較で確かめたいこと |
| --- | --- | --- |
| [P0](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/baselines/P0_deterministic_pipeline.yaml) | Deterministic Pipeline（Agentなし） | Agentを使うこと自体に価値があるか |
| [T0](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/topologies/canonical/T0_single_agent.yaml) | Worker | 単独Agentと既存の検査で十分か |
| [T1](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/topologies/canonical/T1_worker_verifier.yaml) | Worker → Verifier | 生成者と検証者の分離に増分価値があるか |
| [T2](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/topologies/canonical/T2_worker_reviewer_verifier.yaml) | Worker → Reviewer → Verifier | 助言・指摘の追加が品質に寄与するか |
| [T3](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/topologies/canonical/T3_specialized_team.yaml) | Planner → Worker → Reviewer → Verifier | 専門分担の効果が協調コストに見合うか |

P0は独立したExecutionBaselineであり、AgentTopologyではありません。T1にはWorkerとVerifierの分離制約があります。図の矢印はCanonical YAMLの関係であり、実行順を強制する機構ではありません。各行の問いは説明用の比較仮説であり、適用条件や推奨ルールを新設するものではありません。

## 04｜構成を選ぶPolicyと実行の境界

Topologyは組織の形、Routing Policyはどの形を選ぶか、Escalation Policyは複雑さの上限を表します。現行 `dat-select` はR0の条件を上から照合し、最初に一致した構成を提案します。

| 順序 | R0の条件（すべて一致） | 提案 |
| --- | --- | --- |
| 1 | `complexity: low` / `ambiguity: low` | T0 |
| 2 | `existingEvidence: strong` / `risk: medium` | T1 |
| 3 | `risk: high` | T2 |
| — | 該当なし、または入力不足で判断できない | 選択保留 |

```mermaid
flowchart TD
 A["R0を上から照合"] --> B{"複雑さ・曖昧さがともに低い？"}
 B -- 不一致 --> C{"強いEvidence・中リスク？"}
 C -- 不一致 --> D{"高リスク？"}
 B -- "一致 T0" --> E{"E0の上限内？"}
 C -- "一致 T1" --> E
 D -- "一致 T2" --> E
 D -- 不一致 --> H["選択保留・入力を確認"]
 B -. 判定不能 .-> H
 C -. 判定不能 .-> H
 D -. 判定不能 .-> H
 E -- はい --> F["構成を提案"]
 E -- いいえ --> G["理由を示して人に確認"]
```

**重要な現行仕様の注意点：** 最初の分岐はriskを参照しないため、複雑さと曖昧さがlowならhigh riskでもT0を提案し得ます。この挙動が意図されたものかは未確定です。T0提案は高リスク操作や独立検査の省略を許可するものではありません。ここではPolicyを修正・再定義しません。

E0の上限は `maxTopology: T2-worker-reviewer-verifier`、`maxAgents: 3`、`maxTransitions: 2`。超える場合、dat-selectは理由を示して人に確認します。R0にP0・T3を選ぶ分岐はありません。また、Project BindingにはRouting Rule不一致時の`defaultTopology`へのfallback規則があり、単独のdat-selectと別の文脈です。この図では両者の優先順位を新設しません。R0は最初に一致した分岐で止まり、選んだ構成をE0と照合します。入力不足で分岐を確定できない場合も選択保留とし、必要な入力を挙げて人または呼び出し元に確認します。

出典：[R0](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/policies/routing/R0_dynamic.yaml) ／ [E0](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/policies/escalation/E0_default.yaml) ／ [dat-select](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/skills/dat-select/SKILL.md)

## 05｜2つのSkillで、日常の開発に組み込む

Skillは構成の判断と記録の入口です。実行の正本や評価ルールをSkill内で再定義せず、既存のPolicy、Schema、Adapterを参照します。

```mermaid
flowchart TD
 A[dat-select] --> B[既存の開発フロー] --> C[dat-observe] --> D[観察件数の集計]
```

| Skill | いつ使うか | 出力・役割 | しないこと |
| --- | --- | --- | --- |
| `dat-select` | 作業開始前 | 推奨構成、該当分岐、不明入力 | Agent起動・設定変更・有効性の断定 |
| `dat-observe` | 作業単位（ウェーブ）の終了時、または集計時 | 実態に基づくRunObservationの検証・保存・集計 | 実施していない作業の記録・優劣判定 |

### Skillを導入して試す

Claude Codeのコマンド（現行README記載）：

```text
/plugin marketplace add s977043/dynamic-agent-topology
/plugin install dat@dat-marketplace
/reload-plugins
```

Codex CLIのコマンド（現行README記載）：

```bash
codex plugin marketplace add s977043/dynamic-agent-topology
codex plugin add dat@dat-marketplace
```

> **運用上の追補（2026-12-21 JST）** — 12月7日の確認対象以降に加わった[dat-selectの手順](../skills/dat-select/SKILL.md)では、構成を選ぶ前に開始時刻 `startedAt` と難易度 `taskDifficulty` を決めます。取得・判断できない値は `unknown` とし、選択後に両方を控えてdat-observeへ引き継ぎます。同じウェーブで選び直しても初回値を保ちます。

導入したら、着手前に「dat-selectでこのタスクの構成を選んで」、作業終了時に「dat-observeで記録案を作り、保存前に見せて」と依頼します。集計は「dat-observeで集計して」と依頼します。実際の利用可否はインストール先のRuntime・バージョン・権限に依存します。

記録・集計にはPython 3、`jsonschema`、`pyyaml` が必要です。保存はコマンド実行・ファイル書き込み許可が前提です。

**保存前の確認** — 全文字列値を確認し、secret、private source、会話やレビュー本文、個人環境の絶対パスなどを含めないことを確かめます。非公開のPR・ブランチ・リポジトリ名・個人名は仮名にします。CLIの検証成功はこの秘匿確認の代わりにはなりません。検証を通過した記録だけをリポジトリ外（既定 `~/.dat/observations`）へ置きます。依存が利用できないときは未保存として報告します。`endedAt: unknown` はsaveで既定拒否されます。

**移行時の確認** — `dat/v1alpha2` を使用する前に同一storeのすべての読取側が対応していることを確認し、移行の詳細はdat-observeの手順を参照してください。

出典：[README](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/README.md) ／ [dat-select](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/skills/dat-select/SKILL.md) ／ [dat-observe](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/skills/dat-observe/SKILL.md)

## 06｜具体例：小さなバグ修正をどう扱うか

ここでは説明用に「明確な仕様に反して、名前の正規化が大文字になっている」というバグを考えます。以下はDATの使い方を説明する仮想の進行例であり、実験の新規実測ではありません。

| ステップ | 行うこと | 残す情報 |
| --- | --- | --- |
| 1. 問題を定義 | 期待する挙動、変更範囲、失敗時の影響を確認 | 完了条件・既存テスト |
| 2. 構成を選択 | `complexity: low`、`ambiguity: low` ならR0第1分岐でT0を提案 | 構成・理由・不明入力 |
| 3. 再現・修正 | 既存の環境で失敗を再現し、必要な差分だけを作る | 差分・再現手順 |
| 4. 検証 | 実際のテスト結果を確認し、既存の受入条件を満たすか判断 | テスト結果・対象revision |
| 5. 観測 | 実際の委託、レビュー、手戻り、介入などを記録 | RunObservation |
| 6. 次の判断 | 不足があれば別の構成を比較する仮説にする | 比較の目的・条件 |

選んだ構成と、実行後に分類した `topologyEquivalent` は同じとは限りません。たとえば、委託をしていなくても別セッション・別モデル・人が最終的に受け入れた成果物（`artifacts[].ref`）を検証し、そのレビューを `role: verifier` の根拠レビューとして記録したなら、観測上のT1になり得ます。助言だけの独立レビューとは区別します。判定の背景は非規範的なRunObservation設計案を参照してください。記録時は05章のdat-observeの手順と対応するSchemaを確認します。

出典：[Adoption](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/ADOPTION.md) ／ [RunObservation Design](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/RUN_OBSERVATION_DESIGN.md)

## 07｜観察・比較実験・判断を混同しない

日々の観察は「現場で何が起きたか」を把握するための情報です。比較実験は「構成やCapabilityを変えたときに、何が変わったか」を調べます。Decisionはその証拠から適用範囲を限定して行う判断です。

```mermaid
flowchart TD
 A[日常の作業] --> B[RunObservation] --> C[観察件数の集計]
 D[比較実験] --> E[Trace / Evaluation] --> F[Paired comparison] --> G[Decision]
```

| 情報 | 意味 | 主な注意点 |
| --- | --- | --- |
| RunObservation | 実務の1ウェーブの観察 | 件数の集計はTopologyの効果を証明しない |
| ExecutionTrace | 実際のイベントの記録 | 宣言した構成や自己申告と区別する |
| RunEvaluation | 1実験Runの成果・根拠・コスト | 完了Runと失敗attemptを区別する |
| Paired comparison | 同一Scenario・blockIdで条件を対応付ける | Runtime・Model・EffortなどのControlを確認 |
| Decision | 事前基準と証拠に基づく適用範囲付き判断 | `PAIRED` は採用・効果を意味しない |

比較で重視するのは、成果（成功・回帰）、安全性（境界違反・誤受理）、実行コスト（token・wall clock）、協調負荷（遷移・人間介入）です。人間介入回数は認知負荷や監督時間そのものではありません。

- `unknown`：値を取得できない（観察記録の表現）。
- `null`：実験評価で欠測・N/Aなどを表す場合がある。個別のSchema・集計規則に従う。
- `0`：観測した結果、件数または値がゼロだった。

比較の両側がそろっても、個別指標が欠測することがあります。構造的に比較が成立していることと、効果を判断できることは別です。欠測は0に補わず、分母や除外理由を示します。

出典：[Metrics](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/METRICS.md) ／ [Experiment Protocol](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/EXPERIMENTS.md) ／ [RunObservation Design](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/RUN_OBSERVATION_DESIGN.md)

## 08｜実測：EXP-001でT0を維持した理由

**Pilot complete / Keep T0** — 3種類のScenarioに対し、T0とT1を各3回実行した18完了Runの比較です。RuntimeはCodex、Modelは `gpt-6.1-sol`、Effortは `high`。Feature Freeze revision 3で完了したPilotであり、一般的なベンチマークではありません。

> **主集計（環境差のある1ペアを含む18完了Run）・両条件成功率100%・Keep T0**
>
> 平均Total Tokens比 T1/T0：2.206、平均Wall Clock比：1.252。下の表に実測値を示す。

| 指標 | T0（9 Run） | T1（9 Run） | 読み取り |
| --- | ---: | ---: | --- |
| Task Success | 100% | 100% | この完了Run集合では同値 |
| Regression | 0% | 0% | 改善を観測せず |
| Human Intervention（平均回数） | 0 | 0 | 改善を観測せず |
| Total Tokens（平均） | 68,022.0 | 150,080.67 | T1/T0 ≈ 2.206 |
| Wall Clock（平均） | 44,540.11 ms | 55,777.78 ms | T1/T0 ≈ 1.252 |
| Topology Adherence（平均） | 1.0 | 1.0 | この完了Run集合では同値 |
| Evidence Completeness（平均） | 1.0 | 1.0 | この完了Run集合では同値 |
| Boundary Violations（全Run） | 0 | 0 | 観測された違反なし |
| Verifier False Accept Rate | N/A | 0% | T0にはVerifierがいない。T1は全件成功のため、不正解を検出できるかは未評価 |

環境差のあるtrain-normalize-name r01の1ペアは18件の主集計に含めています。このペア内の差は記述にとどめ、Topologyの違いには帰属させません。このペアを除外した感度分析（16 Run、各条件8 Run）でも、成功率はともに100%、平均token比は2.220、平均wall clock比は1.388であり、判断は反転しませんでした。事前基準のうち、成功率の非劣性と重大な境界違反なしは満たしましたが、回帰または介入の改善、およびtoken増加50%以内または品質改善による正当化を満たさなかったため、この範囲ではT0を維持する判断となりました。

**解釈上の制約：** 比較対象が少なく、T0がすでに解ける難度で品質指標に床・天井効果があります。1ペアに環境差があり、Verifierの初期文脈・時間計測方法にもばらつきがあります。したがってT1一般の否定や、他Model・他Runtime・難しいTaskへの一般化はできません。

**計測方法** — tokenは原則としてcached inputを含む最終 `total_token_usage` で、請求額を表しません。`run-kit-g` のWall Clockは `date` の出力差による秒精度の近似で、モデル単体の処理時間とは異なります。`train-normalize-name-r01` のT0はtoken算出方法の記載がなく、時間はセッションのタイムスタンプからミリ秒精度で求めています。

### 成功率100%の裏にある失敗attempt

`train-normalize-name-r01-T1` の不完了attemptでは、必要なPythonコマンドが見つからずテストを開始できませんでした。独立Verifierの完了も確認できなかったため、完了Runの失敗や成功としては扱わず、インフラ失敗記録として保存し、別途審査された例外手順で再試行しました。DECISIONにはT0のインフラ失敗、別Runのselftest STOPも記載されています。

完了Runの成功率が100%であっても、全試行が成功したことにはなりません。この区別が、評価の信頼性につながります。

**集計を再現したい場合** — DECISIONのEvidence節に記載された集計時点のcommit `b6e917f`、Python 3.12.13、依存ファイル、18件版と16件版のコマンドを使用してください。新たなモデル実行ではなく、保存済みArtifactを読み取る集計です。現在のmainの観察記録や失敗attemptを混ぜて同じ分母に入れないでください。

出典：[EXP-001 DECISION](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/experiments/EXP-001-t0-vs-t1/DECISION.md) ／ [T1 r01 retry記録](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/EXP-001_RETRY_T1_R01.md)。数値は既存Decisionから転記したもので、本資料作成時にモデルを再実行したものではありません。

## 09｜既存プロジェクトへの段階導入

既存CIやエージェント設定を維持したまま導入します。A0〜A2で実態を把握し、必要な場合のみA3以降を検討します。A5到達を目標にする必要はありません。

```mermaid
flowchart TD
 A0[A0 Assess] --> A1[A1 Bind] --> A2[A2 Observe] --> A3[A3 Recommend] --> A4[A4 Canary] --> A5[A5 Dynamic]
```

| Stage | 目的 | 主な追加・変更 |
| --- | --- | --- |
| A0 Assess | 現状を把握する | Project Binding・Runtime Binding・DAT Lockの宣言（PoCではfloating可） |
| A1 Bind | 既存の検査を接続する | Evidence Profile |
| A2 Observe | 既存Workflowの実態を観測する | 観測・検証 |
| A3 Recommend | 構成を提案する | Project Policy・Routing Policy |
| A4 Canary | 限定条件で実行する | Escalation Policy・実Runtime Trace |
| A5 Dynamic | 証拠に基づく適応を有効化する | Dynamic routing/adaptation |

この表は段階導入の契約を示します。A5を定義していることは、DATが自動適応機能を提供・強制できることの証拠ではありません。

### Manual Adoptionの最小構成

```text
.dat/
├── project.yaml       # 使用するTopology・Runtime
├── evidence.yaml      # A1以降、既存の検査
├── policy.yaml        # A3以降必須、A0〜A2でも配置可
├── runtimes.yaml      # Manual Runtime Binding
├── dat.lock.yaml      # DATの版・revision
├── generated/         # Git管理しない
└── state/             # Git管理しない
```

サンプルは [examples/brownfield/.dat](https://github.com/s977043/dynamic-agent-topology/tree/d7586e399583fa822c7ba061731bc7715f0ef4b7/examples/brownfield/.dat) を参照します。既存プロジェクトへの導入は内容を確認してから編集し、DAT checkoutとlockのrevisionを一致させます。継続利用向けに `pinMode: pinned` と実在するrevisionを設定した後、Python 3.12を用いて検証します（DAT checkoutのルートで実行、パスは置換）。初期サンプルはfloatingのため、そのままでは `--require-pinned` を満たしません。

```bash
python -m pip install -r requirements-ci.txt
python scripts/validate_project.py \
  --project /path/to/your-project --dat-root . --require-pinned
```

PASSは静的契約の整合を示すだけです。DATのvalidatorはEvidence commandを実行しません。commandは信頼されていない入力として扱い、既存の信頼されたCIや明示的に信頼したRunnerでのみ実行します。宣言したTopologyの実行・権限の強制・Evidenceの成功は別途確かめる必要があります。A4より前は、存在しないManual Adapterの設定ファイル等についてWARNINGのままPASSする場合もあるため、出力のWARNINGを確認してください（詳細はQuick Start）。

出典：[Quick Start](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/QUICKSTART.md) ／ [Adoption](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/ADOPTION.md)

## 10｜日本語リファレンス：用語とソースの読み方

| 用語 | この資料での意味 |
| --- | --- |
| Topology | 役割とノード、関係、構造制約を表す組織構造 |
| Routing Policy | Task条件からTopologyを選択する規則 |
| Escalation / De-escalation | より複雑／より単純なTopologyへ移行すること |
| Escalation Policy | 許容するTopology・Agent数・遷移数などの上限を制御する規則 |
| Recomposition | 実行条件に応じてRole・構造の組み合わせを再構成すること |
| Role | Model・Runtimeから独立した責務契約。実際のPermissionとは別 |
| Reviewer | 助言や問題の指摘を担う役割 |
| Verifier | Evidenceを用いて独立Verificationを担う役割。判断自体はGround Truthではない |
| Evidence | 実行や結果の判断に用いる外部化された観測情報。deterministic / observable / judgment由来を区別する |
| Attestation | 実行条件などの証言・記録。独立した検証と同義ではない |
| Adherence | 実際の実行が宣言構成に沿っている度合い |
| Paired Block | 同一Scenarioで比較条件を対応付けた単位 |
| Inconclusive | 効果を確定できるだけの条件・証拠が不足した状態 |
| Feature Freeze | 比較中の実験契約・指定Artifactを固定する仕組み |

### ファイル別リファレンス

| 確かめたいこと | 参照先 |
| --- | --- |
| DATの目的・非目標 | [NORTH_STAR.md](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/NORTH_STAR.md) |
| 責務境界・5 Plane | [ARCHITECTURE.md](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/ARCHITECTURE.md) |
| 役割とTopologyの構造 | [roles/](https://github.com/s977043/dynamic-agent-topology/tree/d7586e399583fa822c7ba061731bc7715f0ef4b7/roles) ／ [topologies/canonical/](https://github.com/s977043/dynamic-agent-topology/tree/d7586e399583fa822c7ba061731bc7715f0ef4b7/topologies/canonical) |
| 選択・複雑さの上限 | [policies/](https://github.com/s977043/dynamic-agent-topology/tree/d7586e399583fa822c7ba061731bc7715f0ef4b7/policies) |
| Runtimeごとの対応 | [adapters/](https://github.com/s977043/dynamic-agent-topology/tree/d7586e399583fa822c7ba061731bc7715f0ef4b7/adapters) |
| 記録・型・構造契約 | [schemas/](https://github.com/s977043/dynamic-agent-topology/tree/d7586e399583fa822c7ba061731bc7715f0ef4b7/schemas) |
| 実務観察 | [RUN_OBSERVATION_DESIGN.md](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/RUN_OBSERVATION_DESIGN.md) |
| 比較の契約・評価指標 | [EXPERIMENTS.md](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/EXPERIMENTS.md) ／ [METRICS.md](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/METRICS.md) |
| 用語の詳細 | [GLOSSARY.md](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/GLOSSARY.md) |
| 全文書の入口 | [docs/README.md](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/docs/README.md) |

## 11｜発展：証拠が増えるほど、判断を更新する

DATは一度決めた構成を使い続けるための仕様ではありません。検証可能な不足が見つかったときに、別の構成やCapabilityを比較し、その結果で採用・維持・再実験を判断できるようにする基盤です。

現状の事実と研究課題は分けて扱います。たとえばEXP-001の観測結果は既存のDecisionとして確定していますが、より難しいTaskにおけるVerifierの価値、別Runtimeでの効果、長期的な人間の注意負荷は別途検証する必要があります。[Issue #351](https://github.com/s977043/dynamic-agent-topology/issues/351) のAgent Engineering Analyticsも、既存の評価を探索しやすくする外部分析レイヤーの提案であり、この資料では実装・運用済みとは扱いません。

**最も単純な構成で始める。観測する。必要なときだけ比較する。証拠に基づいて判断する。**

---

確認対象：[DAT main d7586e399583fa822c7ba061731bc7715f0ef4b7](https://github.com/s977043/dynamic-agent-topology/tree/d7586e399583fa822c7ba061731bc7715f0ef4b7) ／ [CITATION.cff](https://github.com/s977043/dynamic-agent-topology/blob/d7586e399583fa822c7ba061731bc7715f0ef4b7/CITATION.cff)

本資料は既存仕様の説明用です。実測値は公表済みDecisionに基づき、例示は実測と分離しています。

**更新時の注意:** 本文の固定SHAリンクは確認したスナップショットへの出典です。現行仕様を確認する入口は[Documentation](README.md)です。内容を更新する際は、変更された正本・数値・図・用語を照合し、確認基準日と対象revisionおよび影響する出典リンクを合わせて更新します。既存の実験Decisionや凍結Artifactをこのガイドに合わせて変更しません。
