# Local CI Shadow follow-up v3 — DAT 実コードと Vitest 補助キャッシュ・順序分離（2026-12-27）

## 概要
PR #497 v2 の残課題に対する独立した2つのShadow研究。A〜Dの意味は各研究で異なり、v1/v2と比較母集団・計測条件が異なる。実repo性能はDAT公開mainの3つの既存CIコマンドだけ。#460の型検査/Lint/整形4群の完了ではなく、全spec-lint完了ともみなさない。既存必須チェック・合否判定・承認境界・最終評価データ・CI設定は不変。

### 固定条件・予備検証

- DAT upstream main `42c6b825d24593037b92b417ea510316dd0501a6` / isolated subject `a40e6e0630d94866ba13a3d7b98e5e653f34f87c`（同一v3 Git commit）。Git cloneはTLS trust errorのため安全に中断、18公開ファイルのみ取得しGit blob SHA1とSHA256全一致。EXP-001/held-out/予約ケースは取得・実行しない。実行対象はspec-lint.yml既存のtest_review_pairs.py、test_harness_metrics.py、test_review_package.py。関連の取得済public schema/doc/ledgerの未使用分は計測入力と区別。
- v3 protocol SHA256 `b032d3582db998c550fc79be9a9dfb067eec014359390fe38d972bea6396b75d`、DAT source manifest SHA256 `9081109e73ece2a1671f2077c3d329c6c74558b2969cceb88ffea4d5dc7a0ec4`、resolved deps SHA256 `2407f0c2ed3d0d3d457e4ec357c3ca8f9bdacd78cf051a8eb7d83f7c20a78cbb`。Python Python 3.12.16 / Node v24.24.0 / CPU affinity 9。CIのトップレベルPyYAML 6.0.5・jsonschema 4.26.0・check-jsonschema 0.40.0を隔離環境にインストール。全群同一のtransitive resolver結果を記録。
- PlanGate ai-loop v2 公式preview固定main `79a03f1f7880f211c648110752ab9cc861986b5e`、2/2成功。現行はfixture専用のため実タスクは公式manual LoopContract。正式C-3/C-4/承認tokenなし。
- v2のTG-01/02: PID/start ticks・same-SID reparent・root再利用・escape・zombie・unreadable・raw保存後reject/returnのmock I/O統合負例を追加。追加queue policy・oracleカナリアを含む26/26 PASS。実OS permission障害を再現したものではない。
- 予備DAT Aで計測器の期待したargparse負例数4が誤りと判明。元テストの固定5例と生ログ5件に照合、予備原本保存・期待値修正・canary後A/D再確認PASS。実測0/48時の修復で、既存テスト/判定は変更していない。Vitest各群prime/warm 8 pilot成功。予備・準備費は本測定に含めない。

## 1. DAT実repo：同じ既存CIテスト3コマンドの実測

|群|実行方式|repo-local import bytecode|
|---|---|---|
|A|直列|pycなし|
|B|直列|5 import moduleのchecked-hash pyc事前作成|
|C|2並列|pycなし|
|D|2並列|5 import moduleのchecked-hash pyc事前作成|

4群×12均衡Williamsブロック、全144コマンド（既存実行名/引数のまま）。全群 PYTHONDONTWRITEBYTECODE=1、固定PYTHONHASHSEED、同じ依存/環境と隔離HOME/TMP、test-result cacheなし。site/stdlib/OS page cacheは固定環境だがflushしない。B/Dの各行のcompile費は別計測。Python直実行の__main__はimport bytecode効果対象外。

各groupのwallと観測tree RSSは median [IQR]。RSSは逐次 /proc RSS合計の観測max（共有ページ重複・短命プロセス捕捉限界があり物理メモリ厳密値でない）。

|群|n|wall s [IQR]|tree RSS MiB [IQR]|pyc作成s median [IQR]|command成功|
|---|---:|---:|---:|---:|---:|
|A|12|0.766 [0.579]|35.400 [0.033]|0.000 [0.000]|36/36|
|B|12|0.770 [0.325]|35.416 [0.092]|0.024 [0.011]|36/36|
|C|12|0.413 [0.129]|53.941 [0.315]|0.000 [0.000]|36/36|
|D|12|0.396 [0.139]|53.754 [0.613]|0.030 [0.013]|36/36|

ペア差 = 同じblockの100×(1−new/old) の中央値 [IQR]。正は削減、負は増加。

|比較|wall削減% [IQR]|RSS削減% [IQR]|
|---|---:|---:|
|B/A|11.434 [29.505]|0.055 [0.290]|
|C/A|49.406 [27.569]|-52.298 [1.039]|
|D/A|41.768 [12.916]|-51.644 [1.552]|
|D/B|34.747 [14.891]|-51.645 [1.937]|
|D/C|-7.222 [29.762]|0.560 [1.459]|

- 144/144 command exit/expected diagnostics pass（14 unittest tests×48、2 standalone scriptsのcompletion markers×48。個別assertion件数は観測されないので不明）。5件の意図したargparse負例とunexpected error無しを照合。
- checked-hash bytecode source hash/flags/magic・timing前後のbytecode/全source digest一致、pycなし群の欠如確認。untimed native verbose import probe（review_pairs 1 module限定）で cold source compile → warm pyc read → source sentinel変更時compile/古い成功不再利用 → 復元pyc read。全module hit率を意味しない。
- 0.2s gap目標、max gap 0.106258s、memory-precision HOLD 0/48、全PID+start ticks観測照合、parallel同一snapshotで2command観測、/proc read不能 8（対象PIDか不明）。
- B/A のpyc準備費込みペア時間削減率中央値 8.17%（コピー費は全群別）。
- D/A のpyc準備費込みペア時間削減率中央値 38.27%（コピー費は全群別）。

### DAT 48行

|block|順|群|wall s|RSS KiB|pyc準備 s|command count|peak同時command|gap s|exit|
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
|1|1|A|2.124539|36276|0.002612|3|1|0.095178|0|
|1|2|B|1.184762|36208|0.025508|3|1|0.028701|0|
|1|3|D|0.484591|55184|0.031149|3|2|0.043899|0|
|1|4|C|0.444482|52888|0.000003|3|2|0.028010|0|
|2|1|B|0.916273|36320|0.014555|3|1|0.030040|0|
|2|2|C|0.520445|55256|0.000003|3|2|0.064742|0|
|2|3|A|0.767435|36252|0.000002|3|1|0.054835|0|
|2|4|D|0.478227|51932|0.033217|3|2|0.028225|0|
|3|1|C|0.348932|55024|0.000003|3|2|0.028065|0|
|3|2|D|0.415085|55192|0.037557|3|2|0.023690|0|
|3|3|B|0.752241|36224|0.036623|3|1|0.024019|0|
|3|4|A|0.763750|36348|0.000002|3|1|0.023203|0|
|4|1|D|0.357621|54812|0.021688|3|2|0.039045|0|
|4|2|A|0.693283|36240|0.000003|3|1|0.042125|0|
|4|3|C|0.531256|55460|0.000003|3|2|0.024303|0|
|4|4|B|0.809899|36304|0.032344|3|1|0.029174|0|
|5|1|A|1.270779|36356|0.000004|3|1|0.106258|0|
|5|2|B|0.787249|36300|0.015481|3|1|0.026141|0|
|5|3|D|0.821574|55176|0.041635|3|2|0.053556|0|
|5|4|C|0.415600|55332|0.000002|3|2|0.027972|0|
|6|1|B|0.417606|36236|0.013464|3|1|0.021875|0|
|6|2|C|0.344373|55308|0.000002|3|2|0.022707|0|
|6|3|A|0.472102|36256|0.000003|3|1|0.021475|0|
|6|4|D|0.363036|54788|0.019697|3|2|0.021943|0|
|7|1|C|0.409565|54196|0.000002|3|2|0.021878|0|
|7|2|D|0.310629|52968|0.024551|3|2|0.022550|0|
|7|3|B|0.449092|36300|0.021985|3|1|0.021254|0|
|7|4|A|0.461873|36232|0.000003|3|1|0.021110|0|
|8|1|D|0.359147|55280|0.069305|3|2|0.023879|0|
|8|2|A|0.589893|36244|0.000004|3|1|0.021429|0|
|8|3|C|0.302702|55324|0.000002|3|2|0.021269|0|
|8|4|B|0.551230|36196|0.013950|3|1|0.028077|0|
|9|1|A|0.776412|36280|0.000002|3|1|0.097518|0|
|9|2|B|0.460011|36296|0.024680|3|1|0.024087|0|
|9|3|D|0.321054|55164|0.014340|3|2|0.022261|0|
|9|4|C|0.337489|55216|0.000003|3|2|0.023108|0|
|10|1|B|0.569280|36196|0.025430|3|1|0.022919|0|
|10|2|C|0.321198|54940|0.000002|3|2|0.024185|0|
|10|3|A|0.644021|36244|0.000003|3|1|0.022712|0|
|10|4|D|0.376835|55232|0.029155|3|2|0.023318|0|
|11|1|C|0.669646|55200|0.000003|3|2|0.083298|0|
|11|2|D|0.536976|53868|0.017174|3|2|0.025715|0|
|11|3|B|0.832802|36200|0.022475|3|1|0.024892|0|
|11|4|A|1.188461|36220|0.000003|3|1|0.043035|0|
|12|1|D|0.740005|54924|0.031557|3|2|0.046423|0|
|12|2|A|1.276967|36248|0.000003|3|1|0.047618|0|
|12|3|C|0.456046|55388|0.000003|3|2|0.045740|0|
|12|4|B|1.132347|36300|0.026988|3|1|0.030642|0|

## 2. 合成Vitest：補助 test-result cache × queue順序の分離

全群に同一v2 A fixture bytesを使用。fsModuleCacheは全群true、補助cacheとqueue sortだけ変化。独立cacheDirを各群/blockで隔離しcoldは空、warmは同一pairのprime1回を使用（prime separate）。cold/warm各6 block、計48 timing/24 primes。6 block/layerでは位置完全均等にできず、全12 blockでは均衡・layer別は各位置1〜2回。

|群|aux result cache|queue|
|---|---|---|
|A|on|native default（以前のduration/failure、なければfile size）|
|B|off|native default|
|C|on|relative path固定|
|D|off|relative path固定|

|層|群|n|wall s [IQR]|RSS MiB [IQR]|fs read|fs empty|aux事前resultあり|prior result件数|
|---|---|---:|---:|---:|---:|---:|---:|---:|
|cold|A|6|2.859 [0.877]|338.402 [4.435]|0|188|0/6|0|
|cold|B|6|2.896 [0.774]|349.199 [8.874]|0|182|0/6|0|
|cold|C|6|2.520 [0.407]|339.113 [9.571]|0|176|0/6|0|
|cold|D|6|2.571 [0.617]|338.453 [15.586]|0|181|0/6|0|
|warm|A|6|3.054 [1.032]|342.906 [23.472]|214|0|6/6|48|
|warm|B|6|2.486 [0.637]|343.078 [12.939]|209|0|0/6|0|
|warm|C|6|3.116 [0.985]|337.152 [4.557]|196|0|6/6|48|
|warm|D|6|2.866 [0.413]|351.311 [14.764]|202|0|0/6|0|

|層|比較|wall削減% [IQR]|RSS削減% [IQR]|
|---|---|---:|---:|
|cold|B/A|-3.758 [24.672]|-3.482 [3.288]|
|cold|D/C|3.309 [14.304]|0.514 [4.376]|
|cold|C/A|7.758 [25.150]|0.413 [3.085]|
|cold|D/B|11.971 [19.276]|3.484 [7.108]|
|cold|D/A|7.105 [16.487]|-0.161 [3.046]|
|warm|B/A|8.735 [22.674]|1.864 [5.121]|
|warm|D/C|11.190 [32.393]|-4.801 [5.327]|
|warm|C/A|-17.336 [47.512]|2.186 [6.351]|
|warm|D/B|-17.823 [10.299]|-0.751 [7.675]|
|warm|D/A|3.855 [21.132]|0.128 [8.052]|

- 4群各33/33、coverage hit-set/denominator signature一致（品質4回 separate）。date-off-by-one 同一変異の期待6 assertion failureを各群検出（4/4、v2全16変異の再実施ではない）。same-pair A warm pass→source変更で期待fail→復元pass、prior failed metadata確認（3回、別制御）。
- native results.json のduration/failedとqueue priorがexact一致、off群 result file/priorなし、固定queue exact。全8 file queueを記録（dispatch候補順、worker実際の同時start/completionではない）。warm測定のqueueが同じpairのprime queueと変化した回数: A=6/6、B=0/6、C=0/6、D=0/6。A/Cは各48 prior records、B/Dは0。これによりauxの有無と既存duration/failure依存sortによるqueue変更を分離して観測できた。aux on/offの効果はdefault queueのprior利用と相互作用する。fsModuleCacheはnative debug read/empty events（全module hit率、test結果再利用、memory hitではない）。
- cold fs read 0、warm fs empty 0、stale 0。全33 testsを毎回実行。
- max gap 0.199068s、memory precision flag 0/48、/proc read不能 8（対象PID不明）。比較はv3内のみ。

### Vitest 48行

|block|layer|順|群|wall s|RSS KiB|fs read|fs empty|aux prior|queue|gap s|
|---:|---|---:|---|---:|---:|---:|---:|---:|---|---:|
|1|cold|1|A|4.029279|346352|0|32|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.199068|
|1|cold|2|B|3.083965|374132|0|31|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.068626|
|1|cold|3|D|3.160214|344272|0|30|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.119975|
|1|cold|4|C|3.275503|364584|0|30|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.067443|
|2|warm|1|B|2.919957|342436|38|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.112872|
|2|warm|2|C|3.675647|331792|27|0|8|catalog,date0,date1,date2,date3,date4,date5,fixture|0.077516|
|2|warm|3|A|3.516157|356180|34|0|8|date5,date1,fixture,date3,catalog,date0,date4,date2|0.191657|
|2|warm|4|D|3.250177|361724|32|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.103491|
|3|cold|1|B|2.516352|354984|0|33|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.036506|
|3|cold|2|C|2.453377|349820|0|31|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.071285|
|3|cold|3|A|3.135087|353460|0|33|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.106402|
|3|cold|4|D|3.815938|363108|0|27|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.173512|
|4|warm|1|D|3.013162|339820|36|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.052841|
|4|warm|2|A|3.835371|346092|34|0|8|date4,catalog,date0,date3,date1,date2,date5,fixture|0.135596|
|4|warm|3|C|2.463220|345672|29|0|8|catalog,date0,date1,date2,date3,date4,date5,fixture|0.128525|
|4|warm|4|B|2.144219|352432|34|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.064819|
|5|cold|1|C|2.533090|344460|0|27|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.081016|
|5|cold|2|D|2.454596|364152|0|34|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.079381|
|5|cold|3|B|2.708116|345220|0|29|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.087989|
|5|cold|4|A|2.454728|346696|0|31|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.114081|
|6|warm|1|C|2.687209|356816|41|0|8|catalog,date0,date1,date2,date3,date4,date5,fixture|0.070860|
|6|warm|2|D|2.396882|342600|36|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.056617|
|6|warm|3|B|1.956825|359356|33|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.049069|
|6|warm|4|A|1.966954|372660|36|0|8|date2,date0,catalog,date5,date3,date1,date4,fixture|0.073193|
|7|cold|1|D|2.063535|343364|0|31|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.050041|
|7|cold|2|A|2.236530|351632|0|29|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.050022|
|7|cold|3|C|2.336934|344684|0|27|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.082157|
|7|cold|4|B|2.415761|365884|0|33|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.052710|
|8|warm|1|A|2.262555|340476|38|0|8|date1,catalog,date4,date2,date5,date0,date3,fixture|0.053523|
|8|warm|2|B|2.374910|339940|35|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.048133|
|8|warm|3|D|2.707237|362472|32|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.036674|
|8|warm|4|C|3.545515|345792|39|0|8|catalog,date0,date1,date2,date3,date4,date5,fixture|0.135723|
|9|cold|1|A|3.439808|345692|0|32|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.069916|
|9|cold|2|B|3.422671|355756|0|28|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.092666|
|9|cold|3|D|2.687176|348880|0|29|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.039784|
|9|cold|4|C|2.505927|355816|0|28|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.042910|
|10|warm|1|B|3.187708|350192|32|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.052402|
|10|warm|2|C|3.734802|339856|26|0|8|catalog,date0,date1,date2,date3,date4,date5,fixture|0.112715|
|10|warm|3|A|2.869920|375380|36|0|8|date4,fixture,date3,catalog,date1,date0,date2,date5|0.062770|
|10|warm|4|D|2.718049|358192|28|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.050626|
|11|cold|1|C|2.986695|343524|0|33|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.099442|
|11|cold|2|D|2.415017|341308|0|30|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.060068|
|11|cold|3|B|3.538748|359404|0|28|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.074708|
|11|cold|4|A|2.582231|344144|0|31|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.074308|
|12|warm|1|D|3.159943|361292|38|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.060431|
|12|warm|2|A|3.238259|343976|36|0|8|catalog,date1,date2,date5,date0,date3,date4,fixture|0.097871|
|12|warm|3|C|2.648967|344816|34|0|8|catalog,date0,date1,date2,date3,date4,date5,fixture|0.051740|
|12|warm|4|B|2.597527|364144|37|0|0|catalog,date0,date1,date2,date3,date4,date5,fixture|0.043018|

## 3. RR review / QA

- RR公式 review-team Skill（同main）に基づくHost-model routing。bug-hunter / test-gap / security-scannerの別エージェント3ロール、非該当3ロールskip。TG1 raw preservation・TG2 PID identity境界は対応済、TG3 queue・TG4 DAT oracle negativeはcore対応済（全欠測/disabled auxiliary file/permission等のnegative variantsを網羅したわけではない）。未解決critical/major・確認されたsecurity findingなし。独立bug-hunter result sanity **19/19 PASS**。観測文書公開を妨げるblockingなし、実運用採用HOLD。Hostでのrole別レビュー・ローカル合議であり、公式LLM CLIや異なるモデル系統・trusted actor independenceを主張しない。

- RR公式QA（main `1d3b92410e8b52d73c15c4b01136c32d633ec192`、76 blobs照合、Node 22.24.0）は実際にQA-only launcherを実行。合成Vitestは公式JUnit converter（4群×6 AC）を使用。DATはJUnitを捏造せず、実際のコマンドログ参照・時刻・exitによるmanual evidence（4群×3 AC、各群36 attempts、計144）を公式QA intakeへ投入。8群すべて accepted=true、合計36 AC status PASS、verified 0、completion **UNVERIFIED**。reason codes: QA_AC_POPULATION_UNKNOWN, QA_VERIFICATION_ASSERTIONS_MISSING, QA_ARTIFACT_UNRESOLVED, QA_TARGET_EXPECTED_DERIVED, QA_INDEPENDENCE_UNKNOWN。QA_CONTROL_MISSING はrecord-only。Linuxでのnative safe artifact resolution制約を保持し、公式判定を独立照合で上書きしない。
- 独立QA（候補parser/samplerをimportしない）：DAT 48 raw timings/144 command logs/18 source blobs/120 checked-hash pyc headers・hash/PID+starttime/観測並列数/統計を再計算し `PASS_EVIDENCE_ONLY`。合成Vitest 83 raw runs（48 timing+24 prime+4 quality+4 mutant+3 warm negative）、33 exact IDs、15 coverage sources、30 expected assertion failures、native cache logs、queueの独立comparatorとaux metadata・数値を照合し `PASS_EVIDENCE_ONLY`。両研究のRSS gap超過0。初回合成独立QAはANSI color付きCI RUNヘッダの扱い不足で停止、原本stderr保存・header正規化のみを修正して再実行成功。測定原本・判定条件は不変。これは独立再集計であり、独立した96回の追試・実行者認証ではない。

## 4. 3軸判定／次の判断

|対象|品質（観測範囲）|時間30%|RSS20%|総合|
|---|---|---|---|---|
|DAT実repo 3 commands|PASS|PASS_SAMPLE_ONLY: 41.77%|HOLD: -51.64%|HOLD|
|合成Vitest|PASS|HOLD: 7.11% / 3.86%|HOLD: -0.16% / 0.13%|HOLD|

**HOLD / Shadow維持**。参考目標はDAT #460の30%/20%で既存gate変更ではない。実repo並列の時間短縮はRSS増加とトレードオフ、依存関係や全CI性能は今回証明しない。cache事前作成コストも分離。合成Vitestのqueue計測器overhead共通、aux/順序の相互作用と小標本を明示。正式RR QA状態・model/actor independenceは別記。正式採用/自動ゲート/マージなし。

公開表は観測結果と再計算に必要な行のみ。再現可能なv3原本（実source18 files、raw logs/JSON/JUnit/PID samples、失敗pilot、PlanGate/RR/独立QA）は限定アーカイブに保存。
