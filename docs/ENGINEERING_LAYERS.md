# Engineering Layer Diagnostics

DATのArchitecture Planeは**責務を分離するための構造**です。一方、この文書のEngineering Layerは、失敗が起きたときに**どこを直すべきかを診断するためのレンズ**です。

この2つを同じ階層モデルとして扱いません。

- Architecture Plane: Desired Organization / Control Plane / Runtime Mapping / Observed Execution / Evaluation
- Engineering Layer: Prompt / Context / Harness / Loop / Graph / Evaluation

Engineering Layerは成熟度順でも依存順でもありません。複数Layerにまたがる失敗もあります。

## Diagnostic layers

| Layer | 診断対象 | DATで主に対応する概念 |
|---|---|---|
| Prompt | 指示、Roleの責務、Task contractが曖昧・矛盾していないか | Role Contract, task/prompt contract |
| Context | 判断に必要な情報、Artifact、handoffが欠落・汚染していないか | Context Boundary, handoff artifact, project binding |
| Harness | 実際のCapability、Permission、Tool、CI、Evidence取得経路が意図どおりか | Permission Boundary, Runtime Adapter, Evidence binding, validator |
| Loop | Retry、停止条件、Budget、Escalation、状態遷移が制御されているか | Routing / Escalation policy, execution state |
| Graph | Node / Edge / Dependency / Branch / Joinなどの構造が問題に適合しているか | Topology, dependency, structural constraints |
| Evaluation | 成功判定、Evidence、Judgmentが分離され、観測可能か | Execution Trace, RunEvaluation, Verifier / Evidence separation |

`Harness` はDATの新しいArchitecture Planeではありません。複数の既存責務を横断して診断するための呼び名です。

また、この診断ラベルの `Harness` とRepository内の `harness/` ディレクトリは同義ではありません。現在の `harness/` はExperiment Artifactの検証・集計を行うtoolingであり、Agent Runtimeの実行Harnessを実装しているわけではありません。

### Runtime-specific guardrail candidates

Runtime固有のevent interception / permission enforcement / audit機構は、DATの新しいArchitecture Planeではなく、**Runtime MappingとHarness診断の実装候補**として扱います。Provider固有の機構が存在すること自体は採用根拠にせず、既存のnative controlやより小さい介入で不足することをEvidenceで確認してから評価します。

Claude Code Modsについては [research note](../knowledge/research/claude-code-mods-runtime-guardrails.md) と [Issue #59](https://github.com/s977043/dynamic-agent-topology/issues/59) で追跡しています。EXP-001 Feature Freeze中はResearch candidateのままとし、Runtime behaviorは変更しません。

### Persistent knowledge integrity candidates

永続化・コンパイルされたKnowledgeの障害は、**Context / Harness / Evaluation** を横断して現れます。Sourceや派生Contextが破損・孤立し、抽出Toolが意味的な欠損を含んだままsuccessを返し、完了条件が生成Artifactを過信する可能性があります。Knowledgeの接続性はcoverage / integrationのEvidenceにはなりますが、correctnessのEvidenceとして扱いません。

これは新しいArchitecture Planeの提案ではありません。post-EXP-001の評価候補として [research note](../knowledge/research/evidence-backed-compiled-knowledge-integrity.md) と [Issue #63](https://github.com/s977043/dynamic-agent-topology/issues/63) で追跡します。EXP-001 Feature Freeze中はResearch candidateに留め、Schema、validator behavior、Runtime behavior、evaluation semanticsを変更しません。

### Adversarial judgment candidates

反証に特化したReview objectiveや、特定の判断点だけで追加Reviewを起動する仕組みは、新しいEngineering Layerではありません。

主な診断位置は次です。

- **Evaluation** — ReviewerのJudgment、VerifierのVerification、外部化されたEvidenceが分離されているか。Adversarial reviewの意見自体をGround Truthとして扱っていないか。
- **Loop** — repeated failureやcompletion前などのtrigger / escalation条件が観測可能で、無制限な追加ReviewやPermission escalationへ変質していないか。

contract lockのような個別Gateで実際に壊れているWork UnitがPrompt / Context / Graphなど別Layerにある場合は、その最小Layerを優先して診断します。Adversaryを追加すること自体を既定の修正にしません。

この候補は [research note](../knowledge/research/adversarial-judgment-gates.md) と [Issue #82](https://github.com/s977043/dynamic-agent-topology/issues/82) で追跡します。EXP-001 Feature Freeze中はResearch candidateに留め、Role、Topology、Routing / Escalation Policy、Runtime behavior、evaluation semanticsを変更しません。

#82はAdversarial Judgmentの価値と起動条件を評価します。新しい汎用Loop / Graph contractが必要かは [Issue #42](https://github.com/s977043/dynamic-agent-topology/issues/42) の責務であり、repeated-failure gateの存在だけを理由に新contractを追加しません。

### Adaptive execution strategy candidates

1つのTask内で `single / cascade / critique` のようなcompound workflowを選ぶ仕組みも、新しいEngineering LayerやArchitecture Planeとして先に固定しません。

主な診断位置は次です。

- **Loop** — quality gate、escalation、retry / fallback、timeout / cancellation、停止条件がboundedか。
- **Evaluation** — CritiqueやCascadeの追加legが実際に品質へ寄与したかを、activationとeffectivenessを分けて評価できるか。
- **Harness / Context** — isolated criticのtool / write boundaryや入力Contextが、意図したTreatmentとして再現されているか。
- **Runtime Mapping** — concreteなModel / capability / tool bindingをprovider-independentなDAT coreと混同していないか。

この候補は [HydraFusion research note](../knowledge/research/hydrafusion-adaptive-execution-strategy.md) と [Issue #93](https://github.com/s977043/dynamic-agent-topology/issues/93) で追跡します。EXP-001 Feature Freeze中はResearch candidateに留め、Schema、Canonical Topology、Routing Policy、Runtime behavior、evaluation semanticsを変更しません。

責務境界は次のように分けます。

- genericなretry / stop / state / branch / recovery contractの必要性は [#42](https://github.com/s977043/dynamic-agent-topology/issues/42)
- adversarial falsificationというJudgment objectiveは [#82](https://github.com/s977043/dynamic-agent-topology/issues/82)
- model / capability escalationとcompact handoffは [#88](https://github.com/s977043/dynamic-agent-topology/issues/88)
- compound execution strategy自体を独立contractとして表現する価値は [#93](https://github.com/s977043/dynamic-agent-topology/issues/93)

HydraFusionという外部実装が存在すること自体は、DAT coreへExecution Strategy contractを追加するEvidenceではありません。既存のTopology + Routing Policy + Runtime Mappingで十分に表現できるなら、新しい抽象は追加しません。

## Crosswalk

| Architecture Plane | Prompt | Context | Harness | Loop | Graph | Evaluation |
|---|---:|---:|---:|---:|---:|---:|
| Desired Organization | ✓ | ✓ |  |  | ✓ |  |
| Control Plane |  | ✓ |  | ✓ | ✓ |  |
| Runtime Mapping |  |  | ✓ |  |  |  |
| Observed Execution |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| Evaluation |  |  | ✓ |  |  | ✓ |

この表は所有権を示すものではなく、**一次診断で確認しやすい交点**を示します。

## Diagnostic contract

障害や設計課題を議論するときは、可能な範囲で次を明示します。

1. **Affected Engineering Layer** — どのLayerが主な疑いか
2. **Broken Work Unit** — 何が壊れたか。Role、adapter、handoff、policy、validatorなど、最小の作業単位で記述する
3. **Expected Invariant** — 本来守られるべき性質
4. **Observed Evidence** — 実際に観測された事実
5. **Verification Method** — 修正後にInvariantをどう検証するか

例:

```text
Affected Engineering Layer: Harness
Broken Work Unit: verifier capability binding
Expected Invariant: verifier has no write capability
Observed Evidence: runtime trace shows a write-capable tool binding
Verification Method: capability manifest validation + runtime trace
```

## Diagnosis order

失敗を見つけたとき、最初からTopologyを複雑化しません。

```text
Observable failure
  ↓
Identify the smallest broken work unit
  ↓
Locate the affected Engineering Layer
  ↓
State the expected invariant
  ↓
Apply the smallest corrective change
  ↓
Verify with deterministic / observable evidence
  ↓
Escalate complexity only if a smaller intervention cannot address the failure
```

次のような短絡を避けます。

- Promptの曖昧さをAgent追加で隠す
- Context不足をRetry回数の増加で隠す
- Permission欠陥をRole instructionだけで補う
- Harness欠陥をModel性能の問題と決めつける
- Evaluation不足をReviewerの主観的承認で補う
- 単発Failureだけを根拠にGraphを複雑化する

## Deferred evolution

Loop / Graphの診断項目が存在することは、DAT coreへ汎用Loop engineやGraph recovery contractを追加する根拠にはなりません。

EXP-001完了後に、実測したfrictionから停止条件、retry、budget、persistent state、branch/join、recovery semanticsの必要性を評価します。追跡は [Issue #42](https://github.com/s977043/dynamic-agent-topology/issues/42) で行います。

Issue #42はroadmap commitmentではなく、**既存のより単純な契約で十分なら棄却・延期するための評価課題**です。

## Relationship to EXP-001

この診断レンズは既存概念の整理であり、EXP-001のPrompt、Topology、Role、Scenario、Fixture、Schema、validator、Run Matrix、Metric、Decision semanticsを変更しません。

新しいLoop contract、state model、branch/join semantics、recovery edgeなどのMachine-readable contractは、この文書の導入だけを根拠に追加しません。必要性をEvidenceで確認し、active experiment freezeと通常のResearch Proposalプロセスに従って別途検討します。

## Software Factory における Graph Engineering（設計案）

ソフトウェア開発では、人間の意図を検証可能な成果に変え、運用結果から工程を改善する仕組みを Software Factory と呼ぶ。Graph Engineering はその中で、工程ごとの入力・出力、分岐条件、合流に必要な証跡、停止と復旧の経路を設計する。知識検索のグラフとは区別する。

[5つのPlane](ARCHITECTURE.md) に沿って、DAT は構成候補と観測結果を比較する。実行・永続化・復旧は利用側の責務とする。[#42](https://github.com/s977043/dynamic-agent-topology/issues/42) の保留判断を維持し、既存の Routing・Escalation・Trace と局所修正で表現できない障害が再現した場合のみ汎用契約を再検討する。

### 既存実験を使った検証順序

1. PR [#445](https://github.com/s977043/dynamic-agent-topology/pull/445)・[#446](https://github.com/s977043/dynamic-agent-topology/pull/446) の4群比較を参照し、各群の必須検査と追加検査の差を整理する。知識グラフの #431 は別実験とする。
2. 例えば実装後にレビューと QA が分岐したら、両方の必須証跡が揃うまで合流を成功扱いしない。失敗履歴から提案した追加検査は Shadow で観測し、必須検査を代替しない。
3. 同一課題・同一予算で基準群との差をケース別に記録する。新規検出・見逃し・誤検出・追加時間・費用を分け、欠測は別記する。必須検査の脱落や新規回帰があれば推奨を保留する。

この計画では最終評価ケースを隔離し、既存の合否・承認条件を維持する。自動適用や本番統合は対象外とする。

### 工程の失敗を切り分ける例

QA の結果が届かない場合、まず同じモデル・入力・予算で実行記録を追う。

- Harness — QA が必要なツールを使え、結果を保存できたか。
- Loop — 結果待ちの再試行や停止条件が早すぎなかったか。
- Graph — QA が起動され、合流側が同じ試行の結果を待ったか。

証跡が足りなければ原因は未確定とする。既存の6層から最小の修正箇所を選び、一度に一条件だけ変えて再現を確認する。モデル変更も独立した比較条件として扱う。

参考にした [akari の投稿](https://x.com/akarixbt/status/2129927765109416007) は3層を診断の入口とする着想に限る。上記はこの設計での例であり、各原因の発生頻度は未測定。
