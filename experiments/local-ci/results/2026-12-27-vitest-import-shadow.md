# Vitest import 最適化の合成 Shadow 観測 (2026-12-27 JST)

Refs #460, #407. 既存 DAT のローカル CI 方針を参考にした **独立した合成 fixture の観測**。DAT 本体の実測結果ではない。対象repoへの外部OSSコード取り込みなし。Vitestは隔離fixtureの依存のみ。

## 調査と適用範囲

- DAT main 確認基点: `42c6b825d24593037b92b417ea510316dd0501a6`。既存 #460 / PR #472 は Python/YAML spec-lint の計測。今回の 4 群は #460 の実プロジェクト別 4 群と別物。
- RR main 確認基点: `1d3b92410e8b52d73c15c4b01136c32d633ec192`。RR は Node test runner。ほかに調査した2つの非公開プロジェクトも主要テストは Node test runner。非公開ソースは公開しない。
- Vitest 移行なし。必須検査/評価/最終ケース/承認/設定を変更しない。観測用に限る。
- 出典: [VoidZero](https://perf.voidzero.dev/prompts/vitest-imports) / [Vitest profiling](https://vitest.dev/guide/profiling-test-performance.html)。

## 事前固定の比較設計

仮説: barrel import と共通fixtureの不要な初期化を削減すると、同一テストID・coverage・期待変異失敗を維持しつつ wall time が短縮される。反証条件: 品質不一致・欠測・測定汚染、または事前の効果目標を下回る場合は実導入を提案しない。

| 群 | 変更 |
| --- | --- |
| A | barrel import + 共有fixture（baseline） |
| B | 直接importのみ |
| C | 軽量/重いfixtureのimport分離のみ |
| D | B+C |

- 12完全ブロック×4群=48回。cold/warm各6ブロック、同一ブロック内ペア比較。順序は固定（下記全試行）。各群固有の新規永続Vitest cache、warmは同条件の事前1回を除外計上。OS page cacheのflushなし。cache hit率未計測。
- 合成ソースは date / total / 12 catalog modules / barrel、8テストファイル33ケース。catalogは全群で別テストによりカバー。fixtureは大きい配列の生成・JSON処理を模擬し、sleepなし。実コードの分布を代表しない。
- Codex cloud Linux x86_64; Python 3.12; Node v24.24.0; Vitest 5.1.2 / @vitest/coverage-v8 5.1.2; forks 2 workers, isolate=true, CPU affinity count 9。他負荷の厳密な隔離なし。
- 品質検証は4回のcoverage、4群×4変異16回。48タイミングはcoverage/profile無し。なおJUnit/JSONレポーターは全群同一。warm priming24回は別計上。失敗した初期実行（GNU time欠落）は性能試行開始前の環境準備失敗として保全し、分母に入れていない。
- メモリは Linux wait4 の単一プロセス最大RSS (KiB)。tree全体の同時peak、非wait子孫は表さない。CPUは wait4 user/system時間。下表CPUは各値の中央値の和（合計時間自体の中央値ではない）。

## 品質結果

- 33 tests ×4 = 132 PASS、test ID/status一致、skip/todo/失敗なし。
- coverage 署名（statement/function/branch locationとhit有無・固定15ソースファイル）一致: True。hit数や本番品質の証明ではない。
- 変異: 16/16 expected killed (date off-by-one、normalization case、sum subtraction、catalog rule; 全群)。同一期待失敗ID。合成4変異限定。

## 性能結果（記述統計）

| cache | 群 | n | wall秒中央値 | IQR秒 | maxRSS MiB中央値 | IQR MiB | CPU秒 (user median + system median) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cold | A | 6 | 3.010 | 0.157 | 117.346 | 0.592 | 7.272 |
| cold | B | 6 | 2.553 | 0.503 | 114.000 | 1.051 | 5.683 |
| cold | C | 6 | 2.980 | 0.287 | 113.863 | 1.105 | 7.044 |
| cold | D | 6 | 1.986 | 0.205 | 112.922 | 3.022 | 4.203 |
| warm | A | 6 | 3.168 | 0.205 | 119.086 | 3.080 | 7.496 |
| warm | B | 6 | 2.698 | 0.684 | 105.795 | 0.507 | 6.164 |
| warm | C | 6 | 2.394 | 0.843 | 113.244 | 2.747 | 6.048 |
| warm | D | 6 | 1.757 | 0.092 | 104.670 | 2.107 | 3.532 |

各ブロックで 100×(1−candidate/reference) を計算し、cold/warm層ごとに中央値と IQR（inclusive quartiles、percentage points）を記述。正は削減、負は悪化。

| cache | 比較 | wall削減中央値 | IQR | RSS削減中央値 | IQR |
| --- | --- | ---: | ---: | ---: | ---: |
| cold | B/A | 18.9% | 25.0pp | 3.0% | 0.8pp |
| cold | C/A | -0.9% | 9.9pp | 3.0% | 1.5pp |
| cold | D/A | 32.6% | 19.4pp | 4.0% | 2.7pp |
| cold | D/B | 19.7% | 7.7pp | 0.7% | 3.2pp |
| cold | D/C | 32.7% | 4.7pp | 2.0% | 3.0pp |
| warm | B/A | 11.6% | 14.4pp | 11.2% | 3.2pp |
| warm | C/A | 17.4% | 25.1pp | 4.2% | 1.3pp |
| warm | D/A | 44.7% | 8.9pp | 11.6% | 3.2pp |
| warm | D/B | 31.5% | 22.8pp | 1.1% | 2.3pp |
| warm | D/C | 26.7% | 7.1pp | 7.4% | 3.8pp |

- 有効性能試行 48/48; priming 24回 / wall合計 66.05秒（性能比較外）。
- #460 の時間30%・メモリ20%は参考目標であり本PoCの必須CI判定に使わない。合成限定・各層6ペア、小標本・共有hostで、一般化/統計的有意性/コスト削減を主張しない。採否: 実運用適用はHOLD。Vitestを現行利用している対象が見つかった場合のみ別の実コードPoCを検討。

## 全48試行（観測専用）

| block | cache | position | group | wall秒 | maxRSS KiB | user CPU秒 | system CPU秒 | exit | test count |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | cold | 1 | A | 4.047712 | 118864 | 7.509115 | 2.119090 | 0 | 33 |
| 1 | cold | 2 | B | 2.721545 | 116420 | 4.782645 | 1.525549 | 0 | 33 |
| 1 | cold | 3 | D | 1.985559 | 116176 | 3.149987 | 0.985805 | 0 | 33 |
| 1 | cold | 4 | C | 2.867940 | 117404 | 5.072383 | 1.702079 | 0 | 33 |
| 2 | warm | 1 | A | 3.395934 | 123152 | 6.348435 | 2.159421 | 0 | 33 |
| 2 | warm | 2 | B | 2.602581 | 105440 | 4.637741 | 1.248771 | 0 | 33 |
| 2 | warm | 3 | D | 2.370134 | 108024 | 3.905237 | 0.937036 | 0 | 33 |
| 2 | warm | 4 | C | 3.620483 | 115172 | 6.681200 | 2.003520 | 0 | 33 |
| 3 | cold | 1 | B | 2.935860 | 117356 | 5.038697 | 1.460414 | 0 | 33 |
| 3 | cold | 2 | C | 3.396216 | 115508 | 5.847941 | 2.284498 | 0 | 33 |
| 3 | cold | 3 | A | 2.959557 | 121212 | 5.553223 | 1.524601 | 0 | 33 |
| 3 | cold | 4 | D | 2.217852 | 116120 | 3.830298 | 0.992909 | 0 | 33 |
| 4 | warm | 1 | B | 3.214702 | 108624 | 5.864091 | 1.604144 | 0 | 33 |
| 4 | warm | 2 | C | 3.266428 | 114912 | 6.436055 | 1.896656 | 0 | 33 |
| 4 | warm | 3 | A | 3.368391 | 119940 | 5.897830 | 1.617384 | 0 | 33 |
| 4 | warm | 4 | D | 1.813165 | 108500 | 2.735213 | 0.711501 | 0 | 33 |
| 5 | cold | 1 | C | 3.117793 | 116084 | 5.843803 | 1.700316 | 0 | 33 |
| 5 | cold | 2 | D | 1.563237 | 115804 | 2.536422 | 0.669915 | 0 | 33 |
| 5 | cold | 3 | B | 1.976049 | 113396 | 3.315435 | 0.734991 | 0 | 33 |
| 5 | cold | 4 | A | 2.999688 | 119728 | 5.530765 | 1.655924 | 0 | 33 |
| 6 | warm | 1 | C | 2.148557 | 116200 | 4.128615 | 1.118194 | 0 | 33 |
| 6 | warm | 2 | D | 1.593440 | 106184 | 2.445502 | 0.599949 | 0 | 33 |
| 6 | warm | 3 | B | 3.736925 | 108616 | 7.183709 | 1.652709 | 0 | 33 |
| 6 | warm | 4 | A | 3.156285 | 123340 | 5.671190 | 1.649388 | 0 | 33 |
| 7 | cold | 1 | D | 1.986764 | 111988 | 3.397395 | 0.731425 | 0 | 33 |
| 7 | cold | 2 | A | 3.161127 | 120516 | 5.883663 | 1.386190 | 0 | 33 |
| 7 | cold | 3 | C | 3.091510 | 116880 | 5.076268 | 1.403798 | 0 | 33 |
| 7 | cold | 4 | B | 2.336026 | 117052 | 4.092877 | 0.996822 | 0 | 33 |
| 8 | warm | 1 | D | 1.701595 | 106340 | 2.584166 | 0.691054 | 0 | 33 |
| 8 | warm | 2 | A | 3.102818 | 119492 | 5.920202 | 1.774081 | 0 | 33 |
| 8 | warm | 3 | C | 2.128562 | 118764 | 4.277279 | 1.049794 | 0 | 33 |
| 8 | warm | 4 | B | 2.038364 | 108556 | 3.254112 | 0.919283 | 0 | 33 |
| 9 | cold | 1 | A | 2.704120 | 120132 | 4.648318 | 1.146606 | 0 | 33 |
| 9 | cold | 2 | B | 2.385367 | 115956 | 4.414842 | 1.208939 | 0 | 33 |
| 9 | cold | 3 | D | 1.944697 | 115460 | 3.252583 | 0.771043 | 0 | 33 |
| 9 | cold | 4 | C | 2.810252 | 118940 | 5.156461 | 1.744369 | 0 | 33 |
| 10 | warm | 1 | C | 2.403418 | 119536 | 4.950651 | 1.327737 | 0 | 33 |
| 10 | warm | 2 | D | 1.739770 | 105884 | 3.072878 | 0.693767 | 0 | 33 |
| 10 | warm | 3 | B | 2.366916 | 108072 | 4.041049 | 1.142935 | 0 | 33 |
| 10 | warm | 4 | A | 2.662448 | 124524 | 5.358863 | 1.299783 | 0 | 33 |
| 11 | cold | 1 | C | 2.804139 | 116312 | 5.528218 | 1.348598 | 0 | 33 |
| 11 | cold | 2 | D | 2.704468 | 112108 | 4.403643 | 1.428602 | 0 | 33 |
| 11 | cold | 3 | B | 2.894894 | 117180 | 4.511674 | 1.231037 | 0 | 33 |
| 11 | cold | 4 | A | 3.021253 | 120192 | 5.810988 | 1.664049 | 0 | 33 |
| 12 | warm | 1 | A | 3.179477 | 120736 | 5.392668 | 1.811162 | 0 | 33 |
| 12 | warm | 2 | B | 2.793538 | 108112 | 5.194977 | 1.246995 | 0 | 33 |
| 12 | warm | 3 | D | 1.774429 | 108504 | 2.943116 | 0.623256 | 0 | 33 |
| 12 | warm | 4 | C | 2.384916 | 115724 | 4.699143 | 1.097561 | 0 | 33 |

## 再現・証跡

以下のSHA256は測定前 manifest のもの。wrapper hashのみ測定開始後・終了前に別途観測して事後照合したもの（事前固定のmanifestには欠落、後付けで事前固定扱いしない）。合成スナップショットのローカルGit revision は品質測定後に作成し事前manifestと全ソースハッシュを照合したもの。

| 対象 | SHA256 |
| --- | --- |
| protocol_sha256 | `0a1181b7e034636dbf287354a62e6072cbb3b34c0e9c238b335e74aca395d653` |
| generator_sha256 | `52743a7085a01bfee1306685ec87f2b6fc873719f32122efd727cd32060b4a60` |
| runner_sha256 | `91710820c8b63b4802a68d5af8e886d58d28814506cb49e076d50c0aab9cc68e` |
| config_sha256 | `70709dc44eb89f71116ef6ab2304e7853fec0a202c131e0223bf41c7fcd9cc79` |
| lock_sha256 | `26b8ba9c15dd775fec3eec8382159ea2fdb111ace4906b25b926356a4cf86cfc` |
| measurement wrapper (観測後照合) | `6380fdb302672f528d3f32a29ee2dc1affaa807c15ef1690149c1827e060bf32` |

公開PR単独では完全再実行できない（公開表から集計は再現可）。再現用完全コードと private raw reports（JUnit, JSON, coverage, mutations, timing, runner log）を別の保存成果物として保全。公開PRには非公開情報や未整形ログ・絶対パスを含めない。npm lock固定、`npm ci --ignore-scripts` → `python generate.py` → `python benchmark.py`。v1 timeout処理に弱点あり、次回は修正案を適用・再検証してから実行。

## RRレビュー・QA / 独立レビュー

### RR Review（独立エージェントによる公式 Skill 実行）

- RR main `1d3b924...` の River Review SKILL / ROUTING / VERIFICATION を読んで Testing + Performance、報告書は Docs の観点でレビュー。追加API・別モデルの呼び出しなし。独立セッションだが同系統モデルであり、RR の外部 LLM レビュー CLI を実行したという意味ではない。
- R1 major: v1 timeout が wrapper 親のみ停止して子孫を残す可能性。全92実行に timeout はない。独立した負例では旧方式で子孫2/2が残存し、後始末を確認。分離したv2候補で process group 停止を追加。
- R2 minor: 計測wrapperの事前manifest digest欠落。後からSHA256を照合し、v2候補に事前記録を追加。
- R3 minor: 変異の失敗ID集合・意図した失敗理由の突合不足。独立QAで元の16変異の全ID集合と期待した56件のAssertionErrorを照合し、runner errorなし。旧classifierが期待ID上の誤理由TypeErrorをkill扱いする負例を再現し、v2候補で拒否。
- v2は元の計測を上書きせず、正常・timeout子孫停止・誤理由・ID差分・runner error・timeout・生存変異を含む8件のcanaryに合格（先行試行の設定ファイル欠落は別記録）。v2による48回の再測定は未実施。
- Unknown: tree同時peak未測定、実cache hit数未測定、実リポジトリ互換性未測定。採用や既存の合否判定には反映しない。

### RR QA（公式同梱CLI）

GitHubからRR mainの同梱CLI・スキーマ等を取得し、Git blob SHA/byte数を照合。Node 22.24.0で、各群の実JUnit→同梱変換器 `qa-evidence-from-junit` → `river run --entry review-qa-only` を実行。外部APIなし。QA-onlyでレビュー実行は対象外。

| 群 | JUnitケース | reported AC PASS | verified AC | CLI accepted | completion |
| --- | ---: | ---: | ---: | --- | --- |
| A | 33 | 6 | 0 | true | UNVERIFIED |
| B | 33 | 6 | 0 | true | UNVERIFIED |
| C | 33 | 6 | 0 | true | UNVERIFIED |
| D | 33 | 6 | 0 | true | UNVERIFIED |

全群 converter/QA CLI exit 0。理由: QA_AC_POPULATION_UNKNOWN、QA_ARTIFACT_UNRESOLVED（Linux）、QA_INDEPENDENCE_UNKNOWN、QA_TARGET_EXPECTED_DERIVED、QA_VERIFICATION_ASSERTIONS_MISSING。assertion数はJUnitから捏造せずnull。予備対照では存在しないACをNOT_RUNとしUNVERIFIEDのまま。acceptedは証拠の受領を意味し、QA完了/承認ではない。ローカルsnapshot revision `fc37aa14db3ac214b245820b348ea32ac300a5da` はpre-runソースdigestとの事後一致のみ。

### 独立QA（別セッションによる再集計）

PASS_EVIDENCE_ONLY。92実行（48タイミング、24 priming、4品質、16変異）の実JSON/JUnit・資源ログ、全33 ID、104 source hashes、固定順序、時系列非重複、48 cache path、15 source coverage署名、56期待AssertionError、中央値/IQRを再計算し一致。別の48回再実行、別モデルによる独立性証明、実製品ACの完了は行っていない。

## 3軸判定と次のアクション

| 軸 | 観測 | 判定 |
| --- | --- | --- |
| 品質 | 合成33 ID/15 file/16 kill一致、RR QA UNVERIFIED | 合成証跡整合・本採用保留 |
| 時間 | D/A cold 32.6%, warm 44.7%（ペア中央値） | 合成目標達成 |
| メモリ | D/A 単一RSS cold 4.0%, warm 11.6%; tree同時peak未測定 | 目標未立証・HOLD |

**総合: HOLD（Shadow維持）。** #460本体の実プロジェクト評価やACを完了にしない。時間削減の仮説は合成環境で支持されたが、全リポジトリの主要runnerがVitestではなく、メモリ目標も示せない。実repoへの依存追加・テスト/ゲート変更・マージなし。RRへレビューで見つかった測定ハーネス観点、AC←→変異の証拠対応と未検証理由の可視化をフィードバック候補として渡す。既存Skill/QA契約を自動変更しない。
