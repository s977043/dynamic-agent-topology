# #481 公開合成証跡の対応と検証範囲

対象 DAT main は `5eac96775a4a4757d424ffc92ba760ff2af6cf81`。判定の仮説は、固定した公開証跡を再採点すれば元の結果と一致し、欠測・版不一致・実装不一致の理由を区別できること。EvoHatch は別プロセスの mock 実行を比較する。

## RunEvaluation への対応

|項目|対応と集計条件|
|---|---|
|experiment / scenario|今回の調査上の識別子は `481-evohatch-mock` / `search-synthetic`。登録済みの experiment と scenario への参照を作るまでは、正規の RunEvaluation の識別子として使わない。|
|blockId / condition|同一課題・同一反復で比較する条件を同じ block に置く。EvoHatch の観測は mock 1条件のみ。負の対照は入力が異なるため同一 block の比較条件に含めない。|
|runId / 反復 / attempt|EvoHatch の run ID は実行単位の候補。正常2回は反復1と2の初回試行。再試行は同じ反復に別 attempt として紐づけ、保存履歴の再採点は元の run ID を参照するだけ。|
|版と証跡|EvoHatch コミット、mission と registry の SHA-256 は検証器出力にある。mock の prompt 生成・ツール・内部採点器の実装版は同じ EvoHatch コミット。River Review の採点版と入出力 SHA-256 は下記。EvoHatch の個別トレース digest は `trace_sha256_by_run_id` に出力する。対象アプリの実行 SHA は実アプリを対象にする検証で取得する。|
|executionContext / verdict|runtime は EvoHatch、モデルは mock registry 内の役割別ルート。`review_passed` と `inconclusive` は候補値で、DAT の verdict には所定の判定条件が別途必要。欠測・判定不能は成功率の分母から区別する。|
|outcome / collaboration / evidence / efficiency|観測したのは合成 oracle の判定、E3 の参照、mock 呼び出し6回。AC 全数、権限境界違反、必須ゲート充足、実時間は検証結果から確定できない。必須値を 0 で埋めず、正規 RunEvaluation の生成を保留する。|

集計前には run ID の重複、同じ block 内での条件重複、比較予定外の版混在を除き、理由を残す。版差そのものを測る採点器比較では、同一証跡を結合キーにして採点版を明示する。既存の [ペア集計器](../../scripts/compare_paired_blocks.py) のキーと欠測規則を使う。

## 5階層の観測

|階層|入力と期待値|観測元と結果|残り|
|---|---|---|---|
|単一判断|PlanGate の合成ケース01と02。正常と実装不一致を区別|固定の PlanGate 証跡を River Review で採点。01 は指摘なし、02 は `implementation`|PlanGate 本体の実際の承認判定は未実行|
|複数ターン|PlanGate の合成仕様履歴。06と10の旧版参照を検出|同じ採点で06・10は `expired`。仕様の版履歴を照合| 対話ターンをまたぐ判断の実行・再採点は未実施|
|単一ツール|EvoHatch の公開合成タスクから1操作の前後状態を照合|今回の出力はタスク単位の mock 判定とイベント。個別ツールの副作用は未観測|1操作ごとに期待状態、実行結果、独立した前後状態を記録する公開 fixture が必要|
|1タスク|EvoHatch の正常2回と負の対照。正常は一致、対照は棄却|2回とも `review_passed`、23イベント一致。負の対照は `inconclusive`|実環境の副作用照合・実モデル反復は未実施|
|保存履歴の再採点|River Review の同じ10件を再採点し、欠測・版不一致を分ける|2回の出力が保存済みファイルとバイト一致。05は `missing`、07は `revision`、08は `review`|採点版 A/B の理由差と、非合成履歴での再採点は未実施|

## 再検証

- PlanGate の [固定入力生成器](https://github.com/s977043/PlanGate/blob/b01ed57c30b662b775395c6b03f0816af909a41f/examples/behavior/trace.py) を Python 3.12 で実行。出力 SHA-256 は `b6a5ad7a2645ea7465aa30f905ac7c770dd87a4779f3d010869261fe93f54055`。
- River Review の [固定採点器](https://github.com/s977043/river-review/blob/b9ed8519e9f7e68e84255200d3a7514f04574a3a/scripts/experiments/behavior-shadow.mjs) に同じ JSON を標準入力で2回渡す。採点器 SHA-256 は `3f820bf248b710a8016b238a8a47f68f4795a3f027604d5ea1577ef3ae251df3`。出力は両回とも [保存済み出力](../graph-shadow/rr-synthetic.json) と一致し、SHA-256 は `4c01a0c8e966b6965dece32b41c42304e60e7fff7d2ff686cb761424659bdc6a`。
- DAT のルートで `python3.12 experiments/evohatch-replay/check.py --fetch`。固定の合成実行と棄却対照が通過。

5階層の表は既存証跡による確認範囲を示す。合成結果から実モデルの安定性、隔離の実効性、構成の優劣を推定しない。

## 3反復の合成対照

`python3.12 experiments/evaluation-coverage/repetition.py` で、111・110・000・欠測の合成4ケースを集計する。完全3ケースを分母とし、1回以上の成功は2/3、全成功は1/3、混在は1/3、試行成功は5/9を期待する。欠測1ケースは理由付きで出力し、そのケースの観測済み試行も完全ケースの分母から除く。完全ケースがなければ比率の値は理由付きの `null` を返す。110の `(2/3)^3 = 8/27` は独立同確率を仮定した推定であり、観測された全成功率の集計には使用しない。

## 同一証跡の採点版 A/B 比較

Graph Shadow の同一公開合成入力 `rr-synthetic.json`（SHA-256 は上記保存済み出力と同じ）を、DAT `782692a5c73348a98962aae3365edd8c72f2d47a` と [PR #490 の head](https://github.com/s977043/dynamic-agent-topology/pull/490/commits/2c061f4b3e92b2a6a12b9e88cac691046082d608) の `experiments/graph-shadow/run.py` に渡す。

```sh
# 上記2版を checkout したパスを BEFORE と AFTER に設定する。
python3.12 -B "$BEFORE/experiments/graph-shadow/run.py" < experiments/graph-shadow/rr-synthetic.json > before.json
python3.12 -B "$AFTER/experiments/graph-shadow/run.py" < experiments/graph-shadow/rr-synthetic.json > after.json
python3.12 -B experiments/evaluation-coverage/rescore.py before.json after.json
python3.12 -B experiments/evaluation-coverage/test_rescore.py
```

比較は task・variant・arm で対応付け、base と extra の同名判定を区別する。両方の観測が揃う行で、警報なし→ありを追加、あり→なしを喪失、双方ありで内訳が変わる場合を理由変更とする。どちらかの行・判定が欠落または unknown なら、その行を欠測として報告する。入力の同一性は再採点時に同じファイルを渡して確保する。保存済みの別々の出力を比較する場合は、入力の同一性を別途照合する。

固定入力については、両版とも168行で出力はバイト一致。検出追加・喪失・理由変更は各0件、欠測行は18件だった。18件は両版に共通する合成欠測で、再採点による新規実行数は0件。

## #481 の確認状況

DAT `148c65305d78604ca9e7c9894c919f1a3ca8c129`、Python 3.12.14 で以下を再確認した。

|項目|確認できたこと|残り|
|---|---|---|
|P0 RunEvaluation 対応|上記のフィールド対応に加え、EvoHatch の入力・実行 ID・トレースを保存し、オフラインで照合できる。正常2回と対照1回の生成 ZIP は、3実行・3入力の照合と `--require-pass` を通過した。[証跡の生成・照合手順](../evohatch-replay/README.md)|実アプリの対象 SHA、独立反復と再試行の識別、版混在の除外記録、正規 RunEvaluation の必須項目を揃える。|
|P0 5階層|上記の表に公開合成証跡の観測を記録した。|複数ターンの実行、単一ツールの前後状態と副作用、実モデルの同一条件反復。|
|P1 固定3反復|完全3ケース・欠測1ケース、1回以上成功2/3、全成功1/3、混在1/3、試行成功5/9を再現した。|実測ではケース単位でペアを作り、再標本化による区間を報告する。|
|P2 採点版比較|同じ合成入力を上記 DAT の採点器と #490 の採点器で再採点し、両版168行の出力が一致した。検出追加・喪失・理由変更は各0件、共通の欠測は18件。比較器の合成対照も通過した。|この判定は固定の公開合成入力に限る。別履歴への一般化は未確認。|

回帰テストは証跡 ZIP 照合7件、採点版比較2件が通過した。単一ツールについては、下記の公開合成ケースで、ツールの応答とは別に実行後の状態を確認し、観測できない場合は判定不能として保持する。

## 単一ツールの副作用照合

`python3.12 -B experiments/evaluation-coverage/tool_side_effect.py` で、固定の公開合成入力4件を実行する。仮説は、同じ成功応答が返る場合も、実行後の状態を別接続で読むと更新漏れ・余計な更新・観測不能を区別できること。各ケースは別の一時 SQLite データベースで始め、ツール呼び出しは1回。期待状態は対象行だけが変わること。実行前後は書き込み接続を閉じた状態で読み取り専用接続から確認する。

|ケース|期待判定|Python 3.12 での観測|
|---|---|---|
|期待どおりの更新|pass|対象だけ更新|
|更新漏れ|fail|両行の値が開始時と同じ|
|余計な更新|fail|対象と別の行を更新|
|実行後の観測を省略|inconclusive|実行後状態は null|

ツールは4件とも `ok` を返した。全体の終了コード0は、4件の観測判定が事前の期待判定に一致したことを示す。この対照は DAT 内の合成ツールの観測方法を検証する。EvoHatch への接続、実アプリの副作用、対象テーブル外の変化は未検証。

### EvoHatch 経由の実行可否

固定版 [f4d2532](https://github.com/s977043/EvoHatch/tree/f4d2532c304da18f13a4dfb8957bdbd0f3c16e91) と、調査時の main [894c3e3](https://github.com/s977043/EvoHatch/tree/894c3e3ad353a6ad9f2a89d967346ab57ad84d85) を確認した。合成探索の [Explore 処理](https://github.com/s977043/EvoHatch/blob/894c3e3ad353a6ad9f2a89d967346ab57ad84d85/src/evohatch/search.py#L606) は読み取り専用の fixture lookup であり、DAT の SQLite 更新処理を登録・実行する入口は確認できなかった。上流 [README](https://github.com/s977043/EvoHatch/blob/894c3e3ad353a6ad9f2a89d967346ab57ad84d85/README.md#いま動くものまだ動かないもの) でも実ツール操作は未実装とされている。

Python 3.12 で調査時の main を固定し、公開の合成 mission と mock registry を使って `python3.12 -B -m evohatch run --mission examples/mission.search.synthetic.json --registry examples/models.mock.json --out runs` を実行した（`PYTHONPATH=src`）。元の mission は `review_passed`、探索3ステップだった。同じ mission のコピーに `"tools": []` を追加し、別の出力先で実行すると `ERROR: mission: unknown keys: tools`、終了コード2で、出力先も作成されなかった。この対照は試した登録形式が入力検査で拒否されることを確認したもの。

EvoHatch 経由の副作用照合は **NOT_RUN**。再開条件は、公開の合成ツールを1回だけ呼べ、呼び出しと応答を識別できる実行経路が上流の固定版に存在すること。その版で上記4ケースを実行し、ツール応答と独立読取による状態を対応付ける。モデル呼び出し数や fixture の読み取りを副作用実験の実行数に含めない。

### 複数ターンの合成対照

`python3.12 -B experiments/evaluation-coverage/multiturn.py` は、仕様版1の合格観測、版2への更新、更新後に届く観測の3ターンを再生する。仮説は、版1の合格が版2へ持ち越されず、版2の新しい観測が届いたときだけその結果で判定が確定すること。

|第3ターンに届く観測|期待する3ターンの判定|Python 3.12での観測|
|---|---|---|
|版1の合格|pass → inconclusive → inconclusive|一致|
|版2の合格|pass → inconclusive → pass|一致|
|版2の不合格|pass → inconclusive → fail|一致|

終了コード0は、3ケース9判定すべてが事前の期待と一致したことを示す。これは DAT 内の連続入力を使った合成対照で、PlanGate 本体の複数ターン実行、実際の承認操作、実モデルの評価は未実施。

### PlanGate 本体の連続状態を再検証する

```sh
git clone https://github.com/s977043/PlanGate.git ../PlanGate
git -C ../PlanGate checkout --detach 39d28473f5e63e101299669253ee61eb4740f8af
python3.12 -B experiments/evaluation-coverage/plangate_replay.py ../PlanGate
```

固定コミットから公開 fixture と CLI を一時領域に展開する。元の状態、計画変更後、承認証跡の欠落、元の状態に復元した後の4段階で `plangate validate` を実行する。期待は exit 0、1（計画ハッシュ不一致）、1（証跡欠落）、0。全段階が一致すれば検証器は exit 0 を返し、出力には元の入力ハッシュ、各段階の終了コードと診断を含む。終了コードまたは診断が異なれば exit 1、固定版の不一致や起動エラーは exit 2。対話セッションでの複数ターンや実際の承認操作はこの観測の範囲外。

### ケース単位のペア比較と再標本化

`python3.12 -B experiments/evaluation-coverage/paired_repetition.py pairs.json` は
`[{"case":"example","baseline":[false,false,false],"candidate":[true,true,false]}]`
の形式を受け取る。事前に同一ケース・比較条件の対応を確認した入力に限る。各腕の3試行が揃ったケースだけを使い、候補から基準を引いた試行成功率の差を求め、ケース単位の平均を報告する。欠測のあるケースは腕名とともに別に記録する。

完全ペア2件以上では、ケース差を復元抽出して平均を1万回計算する。seed は481、区間は2.5・97.5パーセンタイル。完全ペア0件では平均も区間も null、1件では区間のみ理由付き null。各ケース内の試行は個別に再標本化しない。ケース間の独立性と対象母集団に対する標本の妥当性は実測設計で確認する。少数ケースの区間は計算の対照用で、採否の根拠には使わない。

`python3.12 -B experiments/evaluation-coverage/test_paired_repetition.py` で、差が +1 と -1 の完全ケースおよび欠測ケースから平均0・区間 [-1, 1] が得られること、分母不足と不正入力を確認できる。これは合成計算であり、実モデルの実測は未実施。
