# Vitest import / fixture 最適化 — 修正版 Shadow 再計測（2026-12-27）

## 判断対象

PR #497 の初回観測の修正版。同一合成 Vitest 5.1.2 fixture を A（barrel + shared fixture）、B（narrow imports）、C（fixture 分割）、D（B+C）で比較。DAT #460 の実リポジトリ型検査・Lint・整形4群の完了を意味しない。DAT・River Reviewおよび調査対象の非公開2プロジェクトへの Vitest 導入、既存必須テスト・合否条件・承認境界・最終評価データ・CI設定の変更は行わない。

## 1. 固定条件と失敗履歴

- Codex クラウド Linux / Node v24.24.0 / CPU affinity 9。合成対象 commit `b6dfeb6336c0cb36ed7d50c71bed8919c50699a7`（外部 repo の commit ではない）。pre_run_clean=true、終了後の Git clean・fixture SHA256・installed lock SHA256 を確認。
- 公式 PlanGate ai-loop v2 preview（main `79a03f1f7880f211c648110752ab9cc861986b5e`）を fixture 2/2、exit 0 で実行。現仕様は fixture 専用であり、実タスクには manual LoopContract を適用。承認 token / MERGE_READY は発行していない。
- 予備測定のみで (1) 0.2s sampling gap を超過（目標維持、メモリ精度 HOLD、独立した時間・cache は別評価）、(2) root package-lock.json が native metadata の参照ファイルでなかったため、pinned 実装を確認して npm installed lock に修正。2回の修正上限内。
- 最初の測定開始前 clean check が nested Vitest auxiliary cache の追跡で FAIL（0 trial）。原本保全、生成物のみ追跡から外し、installed lock 復元 digest 確認を追加して再固定。測定値の削除・再抽出なし。canary 17/17 PASS（モジュール名誤記による実行エラーは記録し正しいコマンドで確認）。
- 主測定は cold/warm 各6ブロック ×4群=48回、同一ブロックでペア。warm priming 24回、品質4回・変異16回・cache control 8回は性能標本に含めない。全コマンドは同じ計測器・新規プロセス。OS page cache はflushせず、Vitest の別の test-result / scheduling cache は制御していないため、時間差の原因を fsModuleCache 単独に帰属しない。v1 と v2 は観測器が違うため直接比較しない。

|固定物|SHA256|
|---|---|
|protocol_sha256|`cf4e9f61833378e4cc05dc23b83757a47768ece50a505934db21e2ead320cadf`|
|runner_sha256|`fd4e70072b24d1e13ebe3ab9b016552f40ca100e53420d133a42d60eb2121252`|
|generator_sha256|`52743a7085a01bfee1306685ec87f2b6fc873719f32122efd727cd32060b4a60`|
|measurement_wrapper_sha256|`6380fdb302672f528d3f32a29ee2dc1affaa807c15ef1690149c1827e060bf32`|
|tree_sampler_sha256|`4105c7e1cc42d4a057c47493b2599f961d306efb18af1fd90b2d42fa6833b6ee`|
|cache_parser_sha256|`1f6424423f87bc70d12448d0132628e3e520d1d5edf1a6ad1a07d85ecc82f969`|
|config_sha256|`70709dc44eb89f71116ef6ab2304e7853fec0a202c131e0223bf41c7fcd9cc79`|
|lock_sha256|`26b8ba9c15dd775fec3eec8382159ea2fdb111ace4906b25b926356a4cf86cfc`|
|installed_lock_sha256|`3810dfa8348c0d2f1386dd75e34953c99f0268a7a99387f2a45dc1b9fa4e850e`|
|debug_event_source_sha256|`ec71037bf16a77c400fa6d0226c00d98f1960fb4de80930793c1fafeb70483ac`|
|debug_cache_validation_source_sha256|`cc5776f799b5b26a95ba1c203b5f5a4f5a1dfd3cc6a7c1ea9227bc8a16c53477`|

## 2. 品質とキャッシュの制御検証

- 品質: 4群各33/33成功、skip/todoなし、テストIDと固定source coverage signature一致。変異: 16/16期待したテストIDと assertion failure を検出。
- cache control 8/8 PASS: cold → warm、source変更（意図したアサーション失敗）→復元、config変更→復元、native installed lock whitespace変更→復元。lock metadata hash 3810dfa8 → d35da09e → 3810dfa8、native clear eventを確認。依存グラフ変更なし。
- Hit/Miss は pinned Vitest の `DEBUG=vitest:cache:fs` の read/empty **イベント**。read=永続cacheのパース成功、empty=欠損/利用不可、write=書込み試行、stale=読込み後失効。繰返し照会を含み、プロセス内メモリcache・外部化module・Vite別cacheは対象外。read/(read+empty) はイベント比であり全module hit率ではない。

## 3. 本測定の集計

壁時間は秒、tree RSSはMiB（/proc RSS加算の観測最大値。共有ページ重複・逐次走査・20ms目標の標本なので物理メモリの正確な最大値ではない）。値は median [IQR]。

|層|群|n|wall s [IQR]|tree RSS MiB [IQR]|read|empty|write|stale|read比|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|cold|A|6|2.743 [0.385]|379.5 [16.1]|0|173|156|0|0.0%|
|cold|B|6|2.326 [0.220]|306.1 [3.1]|0|161|156|0|0.0%|
|cold|C|6|2.679 [0.118]|357.9 [6.3]|0|170|150|0|0.0%|
|cold|D|6|1.791 [0.486]|299.8 [6.8]|0|150|150|0|0.0%|
|warm|A|6|2.853 [0.627]|362.6 [14.1]|184|0|0|0|100.0%|
|warm|B|6|2.518 [0.311]|302.5 [18.2]|157|0|0|0|100.0%|
|warm|C|6|2.512 [0.107]|355.0 [1.3]|194|0|0|0|100.0%|
|warm|D|6|2.121 [0.282]|296.1 [3.7]|150|0|0|0|100.0%|

同じ block 内の短縮率中央値（各pairで 100×(1−new/old) を計算後の中央値）とIQR。

|層|比較|wall短縮率 [IQR]|tree RSS削減率 [IQR]|
|---|---|---:|---:|
|cold|B/A|16.5% [14.1pp]|19.0% [3.0pp]|
|cold|C/A|0.6% [17.7pp]|5.3% [3.5pp]|
|cold|D/A|28.3% [19.9pp]|19.2% [2.2pp]|
|cold|D/B|11.3% [23.8pp]|1.9% [2.3pp]|
|cold|D/C|35.7% [5.4pp]|15.8% [3.0pp]|
|warm|B/A|12.7% [9.5pp]|16.6% [8.4pp]|
|warm|C/A|20.8% [16.2pp]|2.2% [4.1pp]|
|warm|D/A|27.2% [10.8pp]|19.4% [2.4pp]|
|warm|D/B|20.9% [25.8pp]|2.9% [4.4pp]|
|warm|D/C|15.6% [18.1pp]|16.7% [1.6pp]|

- max sample gap 0.182s; max sequential scan 0.150s; threshold 0.200s; 超過 0/48。超過行: なし。/proc stat 読込不能イベント計16（全PID走査中、対象PIDかは区別不可）、最低nonempty sample 74。短命プロセスを全て捕捉した保証ではない。

### 48件の観測行

|block|層|順|群|wall s|tree RSS KiB|single max RSS KiB|read|empty|write|stale|gap s|exit|
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1|cold|1|A|2.664732|387256|119964|0|28|26|0|0.069342|0|
|1|cold|2|B|2.113621|316040|117440|0|27|26|0|0.062550|0|
|1|cold|3|D|1.737105|309892|116576|0|25|25|0|0.027929|0|
|1|cold|4|C|2.736088|365312|116364|0|29|25|0|0.104544|0|
|2|warm|1|A|4.269130|369536|122308|29|0|0|0|0.140986|0|
|2|warm|2|B|3.489232|333836|110368|26|0|0|0|0.148354|0|
|2|warm|3|D|2.222790|310568|108104|25|0|0|0|0.045489|0|
|2|warm|4|C|2.547971|364740|114412|34|0|0|0|0.134111|0|
|3|cold|1|B|2.934920|312360|115644|0|26|26|0|0.136949|0|
|3|cold|2|C|2.601394|363432|116852|0|29|25|0|0.077804|0|
|3|cold|3|A|2.871887|389996|119512|0|31|26|0|0.081986|0|
|3|cold|4|D|1.605757|310904|113616|0|25|25|0|0.042126|0|
|4|warm|1|B|2.675350|307124|105488|27|0|0|0|0.117528|0|
|4|warm|2|C|2.475288|360472|115708|32|0|0|0|0.086108|0|
|4|warm|3|A|3.080875|388240|121368|26|0|0|0|0.066603|0|
|4|warm|4|D|2.018577|303540|108448|25|0|0|0|0.081142|0|
|5|cold|1|C|2.712244|367644|115988|0|26|25|0|0.118824|0|
|5|cold|2|D|2.286984|301140|116316|0|25|25|0|0.055575|0|
|5|cold|3|B|2.400843|315124|116464|0|26|26|0|0.057897|0|
|5|cold|4|A|2.822012|391828|120388|0|29|26|0|0.075895|0|
|6|warm|1|C|2.976783|363608|118824|29|0|0|0|0.077150|0|
|6|warm|2|D|2.253579|291340|107548|25|0|0|0|0.122804|0|
|6|warm|3|B|1.937310|332288|107872|26|0|0|0|0.077089|0|
|6|warm|4|A|2.205996|361728|123124|34|0|0|0|0.046329|0|
|7|cold|1|D|1.675338|303532|115712|0|25|25|0|0.043503|0|
|7|cold|2|A|2.847655|368208|120012|0|30|26|0|0.096741|0|
|7|cold|3|C|2.575770|371784|117204|0|28|25|0|0.109596|0|
|7|cold|4|B|2.335623|314480|116556|0|27|26|0|0.053698|0|
|8|warm|1|D|2.412104|303000|108332|25|0|0|0|0.075365|0|
|8|warm|2|A|3.181897|372208|123660|31|0|0|0|0.090926|0|
|8|warm|3|C|2.462158|363044|116272|33|0|0|0|0.081900|0|
|8|warm|4|B|2.385145|310524|106588|26|0|0|0|0.107355|0|
|9|cold|1|A|2.386127|391548|119788|0|28|26|0|0.031648|0|
|9|cold|2|B|2.316700|311588|116872|0|28|26|0|0.104920|0|
|9|cold|3|D|2.897980|319332|115692|0|25|25|0|0.048796|0|
|9|cold|4|C|4.589952|372312|119112|0|29|25|0|0.119739|0|
|10|warm|1|C|2.580458|364732|115892|32|0|0|0|0.149423|0|
|10|warm|2|D|1.834105|303408|106156|25|0|0|0|0.043783|0|
|10|warm|3|B|2.651053|307956|108784|26|0|0|0|0.112090|0|
|10|warm|4|A|2.626097|390244|123676|34|0|0|0|0.086163|0|
|11|cold|1|C|2.645788|363968|116988|0|29|25|0|0.076747|0|
|11|cold|2|D|1.845763|304076|117116|0|25|25|0|0.038276|0|
|11|cold|3|B|1.863205|309896|116712|0|27|26|0|0.069808|0|
|11|cold|4|A|2.362286|370464|119864|0|27|26|0|0.044187|0|
|12|warm|1|A|2.497202|370488|122956|30|0|0|0|0.061255|0|
|12|warm|2|B|2.349585|308996|108500|26|0|0|0|0.182401|0|
|12|warm|3|D|1.945624|298560|108436|25|0|0|0|0.080750|0|
|12|warm|4|C|1.950235|363372|114524|34|0|0|0|0.066367|0|

## 4. Review / QA

- RR main `1d3b92410e8b52d73c15c4b01136c32d633ec192` の公式 review-team Skill の Host-model routing で独立3ロール（bug-hunter / test-gap / security-scanner）、非該当3ロール skip。各roleの根拠・severity・対応と重複条件を記録。Host上の手動集約であり、公式LLM CLIを実行したとは主張しない。モデル系統が別であること・trusted execution identity は未証明。10所見中9対応済/core-resolved、active critical/major 0、minor 1（process identity/reparent/zombie等の独立snapshot fixture不足）。raw保存/raiseのI/O 統合canaryも残余。security confirmed 0。Tech Lead: 観測文書の公開を妨げるblockingなし、採用HOLD。別ロールの結果 sanity 13/13、公開表48行/8集計/10ペア照合一致。
- RR QA: 同mainの公式 JUnit converter / plugin launcher `review-qa-only` 実行（76 upstream blobs照合、Node 22.24.0、各exit 0）。4群それぞれ accepted=true、6 ACのstatus=PASS、verified=0/6、completion=**UNVERIFIED**。理由: QA_AC_POPULATION_UNKNOWN / QA_VERIFICATION_ASSERTIONS_MISSING / QA_ARTIFACT_UNRESOLVED / QA_TARGET_EXPECTED_DERIVED / QA_INDEPENDENCE_UNKNOWN。accepted/PASSは検証済保証や採用承認ではない。Codex Cloud Linux のRR native artifact resolverは macOS 11+ の安全なpath resolutionが必要と報告し、存在するJUnitもUNRESOLVED。コピー・原本・evidence hash一致は別の独立QAで確認したが、RRの安全境界を回避しない。
- 独立QA: `PASS_EVIDENCE_ONLY`。候補計測器/パーサーをimportせず、100実行（48+24+4+16+8）の生JSON/JUnit/native debug event/全時系列RSSを照合、33 exact test ID、15 coverage source、56 expected mutation assertion failures、cache key・hash・統計の再計算一致。静的ソースdigestとfreeze commit整合、git clean。初回QA oracleがVitest固有の assertion 文言suffixを取りこぼしたため失敗を保全し、oracle文言だけ厳密補正して再検証した。候補データ・測定は変更なし。独立した二回目の48実行や実行主体の認証ではない。

## 5. 3軸判定（Shadow）

|軸|参考目標|結果|
|---|---|---|
|品質|同一ID/coverage/4変異全検出|PASS（合成のみ。RR正式 completion は別記）|
|時間|cold/warm各30%減|HOLD|
|メモリ|cold/warm各20%減、gap 0.2s以内|HOLD|

**総合 HOLD（実repo採用なし）**。合成の定点観測であり、既存 gate の変更・正式承認・実運用への外挿を認めない。RR QA の UNVERIFIED、物理メモリ未測定、auxiliary cache/scheduling 計測限界、実 repo 非適用を維持。追加比較は別計画で、実運用で以下を確認（固定サンプリング精度、result cache/順序分離、適用可能な実 repo における既存テストの同等性）。

検証原本（全runのJSON/JUnit/raw cache log/時系列PID・RSS、preflight失敗、レビュー、QA、計画記録）は非公開アーカイブに保全。公開文書には個人情報・秘密・ホスト絶対パス・実業務ソースを含めない。
