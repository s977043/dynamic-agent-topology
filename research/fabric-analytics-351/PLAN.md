# #351 計画・契約・検証設計（PR-A）

**PROPOSED / G2 通過 / G1 承認 / G3 GO（W04・V08 合格）。** 実測データを Fabric に送ったのは W06（PR-C）以降で、許可リストを通した snapshot だけ（§5）。 正本は [#351](https://github.com/s977043/dynamic-agent-topology/issues/351) と実行計画 v1.0（2026-12-05 コメント）。本書は W01 の残りと W03 のローカル成果物、W02・W04 の結果の記録。

区分: **[実測]** 実行して得た出力、**[設計]** 本 PR で決めた案、**[未確認]** 確認していないこと。

## 1. 境界（変更しないもの）

- EXP-001 の凍結データ（`experiments/EXP-001-t0-vs-t1/**`）、`scripts/`、`schemas/`、`docs/`、`.github/`、AGENTS.md / CLAUDE.md / `.claude` / `.codex`。差分 0 は `tests/test_plan_contracts.py` の E8 が `git diff` / `git status` で検査する（`experiments/` は基準 commit、それ以外は `origin/main` との merge-base が比較先）。
- 実 API、秘密情報の読み取り、新規依存、新規有料モデル実行は行っていない。W04 の時点で Fabric に作ったのは Workspace・Lakehouse・Notebook と合成データ 8 行のテーブルだけだった。W06 以降に送ったものは §5 と各 PR の記録に書く。
- 検証スクリプトは Python 3.12 + `requirements-ci.txt`（PyYAML・jsonschema）のみ。CI（`spec-lint.yml`）へは配線しない（変更すると規則変更 PR になる）。

## 2. W01 実測ログ（基準 commit での読み取り専用監査）

基準: `origin/main` = `d7586e399583fa822c7ba061731bc7715f0ef4b7`、作業ツリーは開始時にクリーン。Python 3.12.13、`requirements-ci.txt` の固定版（check-jsonschema 0.39.0 / jsonschema 4.26.0 / PyYAML 6.0.4）を使い捨て venv に導入。すべて `python -B` で実行（`__pycache__` を作らない）。

| コマンド | exit | 出力（要点） |
| --- | --- | --- |
| `scripts/validate_experiment_freeze.py` | 0 | `Freeze completed: revision=3` |
| `scripts/audit_exp001_completed_snapshot.py` | 0 | `EXP-001 reviewed original snapshot: 33 blobs intact` |
| `scripts/validate_pilot.py --pilot .../pilot.yaml --matrix .../run-matrix.yaml --require-complete` | 0 | `Pilot validation passed: complete artifacts, expected_runs=18.` |
| `scripts/validate_experiments.py` | 0 | `Experiment semantic validation passed: 1 experiments, 4 topologies, 1 baselines, 3 scenarios, 2 traces, 2 evaluations.` |
| `scripts/summarize_experiment.py` 18 件 | 0 | T0 9 / T1 9。meanTotalTokens 68022.0 / 150080.666…、meanWallClockMs 44540.111… / 55777.777…（DECISION.md の表示値と一致） |
| 同 16 件（`train-normalize-name-r01-*` を除く） | 0 | 8 / 8。65642.125 / 145717.0、40625.0 / 56375.0 |
| `scripts/compare_paired_blocks.py` 18 件 | 0 | `PAIRED`、9 ペア、invalid 0、meanTotalTokensRatio 2.2063548…、meanWallClockMsRatio 1.2523044… |
| 同 `--exclude EXP-001-train-normalize-name-r01=...` | 0 | `PAIRED`、8 ペア、excluded 1、2.2198702…、1.3876923… |

- 取り込み可能なファイル（許可リスト基準）は 192 ファイル中 37。内訳と分類は [contracts/source-inventory.tsv](contracts/source-inventory.tsv)。
- 実データの evaluation.yaml 18 件は許可リストの型・範囲・パターンをすべて満たし、`notes` だけが拒否される（`tests/` C）。
- 観測: 全 18 Run が成功 true・回帰 false・介入 0・適合 1.0 の天井値。品質指標だけでは T0/T1 を判断できない、という Issue の問題設定がデータ上でも確認できる。これは既存 DECISION の再確認で、新規発見ではない。

**再確認（2026-12-09）**: `origin/main` は `f17a9e0642ee215e152047098c5a62fbaff17778`（#358）に進んだ。基準 commit との差分は 11 ファイル（`git diff --stat d7586e3 f17a9e0`）だが、`experiments/`・`schemas/`・`docs/METRICS.md`・正本 4 スクリプト（summarize / compare / validate_pilot / audit）の差分は 0。基準 commit は変更しない。この状態で上表の監査 4 本と `tests/test_plan_contracts.py`（444/444）を Python 3.12 で再実行し、すべて exit 0。

**正式な実行方法の確認結果**: 上の 4 本が「正式な Pilot validation / snapshot audit」。Issue 本文の V01 が求める `validate_pilot` と snapshot audit は exit 0 を確認した。ただし CI 全体（`spec-lint.yml` の全ステップ）はローカルで再実行していない（[未確認]。本 PR は CI の対象外ファイルのみを追加するため影響しない想定だが、PR の CI 結果で確認する）。

## 3. W03 成果物と Issue 要件の対応

| 要件（実行計画 v1.0 §3〜§5） | 成果物 |
| --- | --- |
| snapshot / run / attempt / pair / decision のデータ辞書 | [contracts/data-dictionary.md](contracts/data-dictionary.md) |
| 公開フィールド許可リスト（fail-closed）、送信禁止 | [contracts/public-field-allowlist.json](contracts/public-field-allowlist.json)、辞書 §6 |
| 18 件 evaluation.yaml のフィールド別 公開可/不可 | [contracts/evaluation-field-inventory.md](contracts/evaluation-field-inventory.md) |
| 比較スコープ・除外理由・attempt・既存判断の人手確認済み転記 | [contracts/curated-seed.json](contracts/curated-seed.json) |
| 固定 commit のデータ一覧・出典・分類（W01） | [contracts/source-inventory.tsv](contracts/source-inventory.tsv) |
| V01〜V11 検証設計 | [verification/V01-V11.md](verification/V01-V11.md) |
| float 許容誤差と正本一致テスト設計 | [verification/canonical-match-test-design.md](verification/canonical-match-test-design.md) |
| 異常系 synthetic fixture（実測と分離） | [fixtures/](fixtures/README.md) |
| ローカル検証 | `tests/test_plan_contracts.py`、`scripts/aea_contract.py` |

## 4. 設計判断と理由

| 判断 | 選んだ案 | 理由・退けた案 |
| --- | --- | --- |
| 許可の単位 | ファイル種別 + フィールドの二段、既定は拒否 | 「禁止リスト」は新しい種別を素通しする。未知フィールドは落とさずエラーにして、スキーマ追加に気づく |
| `notes` | 送信しない。除外理由は人手確認済みの理由コードで付ける | 自由文は内容を保証できない（UUID が検出されなくても送ってよいとはしない） |
| `DECISION.md` | 本文は送らず、path と blob SHA の参照 + 人手転記の 9 行 | 本文の再解析は判断記録の意味を変えるリスクがある。転記は出典アンカー付きでレビューできる |
| attempt の識別子 | 明示的な `ATT-<runId>-<連番>`。退避ディレクトリ名は使わない | `infrastructure-failures/<runId>/<session ID>/` の**ディレクトリ名が session ID**。path を出典に使うと session ID が送信される |
| `trace.yaml` | v1 は丸ごと送信禁止 | raw trace・session ID を含む。fork_turns 等の層別は DECISION が n の小ささで見送っており、v1 の必須ではない（必要なら curated 化を別途レビュー） |
| 物理テーブル | 5 つ（view で experiments・evidence・snapshot_source を代替） | 計画 §4 の「最小化」。Issue 候補の 6 テーブルのうち 2 つを view にした |
| 環境の正当性 | 人手登録のレジストリ。外は `UNKNOWN_ENVIRONMENT` で比較不可 | 正本は「両側が同じ」しか見ないため、未登録の環境でも `PAIRED` にする（fixture `unknown-environment` で実証）。正本にない判断を分析側が足す |
| 正本のメッセージの扱い | 理由コードに対応づけ、未対応は `UNMAPPED_PROBLEM` で拒否 | 正本の文言が変わったときに黙って通さない |
| 配置 | `research/fabric-analytics-351/`（既存 `research/antigravity-cli-poc-342/` の型） | DAT 本体と隔離。CI 非配線、PROPOSED 表記 |

## 5. Gate の状態

| Gate | 状態 | 備考 |
| --- | --- | --- |
| G0 scope | 通過済み | Issue 登録済み |
| G1 data | **許可リストを承認（Owner 判断、2026-12-11）** | 対象は `d5c93ec` の許可リスト。承認時に版を `0.2.0` に確定し、項目・型・拒否規則は変えていない。実測データは W06 で、この許可リストを通した snapshot だけを送った |
| G2 plan | **通過（Owner 判断、2026-12-11）** | 独立レビュー（Codex 第8回）は必須指摘なし・approve。推奨 2 件は `4dbd2fa` で反映。以後の変更（本節の G3 再開）はこのレビューの対象外 |
| G3 Fabric | **GO（合成データ、続いて W06 の開始を承認。Owner 判断、2026-12-11）** | 別テナントで試用容量を確保し、W04 に合格（下記）。W06 で V08 に合格（[記録](evidence/pr-c-fabric.md)） |
| G4 / G5 | 未着手 | |

### W02 の結果（2026-12-11）

1 つ目のテナント（不成立）:

- [実測] Account manager から「Fabric と Power BI」の試用を開始したが、有効になったのは Power BI 個人試用版だけで、Fabric 試用版は「お使いのアカウントでは Fabric 試用版を利用できません」。マイ ワークスペースで Lakehouse を作る経路も「現在、試用版を開始できません」で失敗（アイテム作成なし）。支払情報の要求なし、追加支出 0 円。
- [実測] テナント設定「ユーザーは Microsoft Fabric の有料機能を試すことができます」「ユーザーは Fabric アイテムを作成できます」は有効。
- [未確認] 原因。Microsoft Learn「Fabric trial」FAQ に記載された条件（新規作成された Entra テナントは対象外の場合がある、など）は候補の一つにすぎない。
- [実測] 外部公開・外部送信につながるテナント設定 7 項目を無効化した（Web に公開、公開 Fabric アプリ、クエリ テキストの格納、Application Insights への送信、Azure OpenAI の Copilot、ゲストのアクセスと招待）。

2 つ目のテナント（Owner 本人の別テナント、成立）:

- [実測] 「Fabric と Power BI 試用版」が有効になり、残り 59 日と表示された（応募締切 2027-01-11 より後）。支払情報の要求なし、有料 capacity は作っていない。
- [実測] 試用容量を割り当てた Workspace と Lakehouse・Notebook を作成できた。
- [実測] 1 つ目のテナントで無効にした 7 項目は、このテナントではすべて有効だった。Owner の承認を得て 7 項目とも無効にし、管理ポータルを再読み込みして「組織全体で無効」と表示されることを確認した（2026-12-11）。連動して「スタンドアロンのクロスアイテム Power BI Copilot エクスペリエンス」も無効の表示に変わった。

### W04 の結果（2026-12-11、合成データのみ）

[実測] [fabric/w04_smoke.py](fabric/w04_smoke.py) を Fabric Notebook（PySpark、Spark 4.1.1）で実行し合格。出力は `W04 PASS 8 rows [('SYN-na-b1', None), ('SYN-na-b2', 2.0), ('SYN-ok-b1', 2.0), ('SYN-ok-b2', 2.0)]`。

- 確認したこと: 合成 fixture 2 ケース（`ok-pair`、`na-null-missing-zero`）の 8 行を Delta テーブルに保存して読み戻し、全行が一致した。null は null、観測された 0 は 0 のまま残った。token 比は手計算の期待値と一致し、片側欠測の比は null になった。
- 確認していないこと: ファイルからの取り込み、fixture の残り 5 ケース、「項目の欠落」と「null」の区別（この表では両方 null になる）、正本スクリプトとの照合。いずれも PR-B・PR-C で扱う。

### 計画変更（Owner 判断、2026-12-11）

同日に 2 回変更した。1 回目: 1 つ目のテナントで Fabric を使えず、ローカル検証中心にして Fabric 依存の段を保留した。2 回目: 2 つ目のテナントで試用容量を確保できたため、保留を解いた。W04 は合成データだけを使うので、G1 の承認より先に実施した。実測データを送る段（W06、V08、PR-C）の条件は変えていない。

進める順序。各段は前段の合格が前提で、満たさなければその段で止める。

1. G2 の通過（済み）。
2. G1: 公開フィールド許可リストの承認（済み）。
3. PR-B: 承認済み許可リストによるローカル抽出と、V01・V02・V04・V06・V07 のローカル検証、V09 のローカル分（下記）。Fabric・クラウドには送らない（合格、[記録](evidence/pr-b-local.md)。第5回独立レビュー（対象 `7a60869`）は必須指摘なし）。
4. W06・PR-C: 下の開始条件を満たした後、承認済み許可リストを通した snapshot を取り込み、V08 を実測する（V08 と V06 の Fabric 分は合格、[記録](evidence/pr-c-fabric.md)。V04・V09 の Fabric 分は PR-D で合格、[記録](evidence/pr-d-fabric.md)）。
5. 記事（W08）: V08 を実測するまでは **Draft** にとどめ、Fabric について書けるのは W04（合成データの保存・読み出し）までとする。G4・G5 とコンテスト応募の可否は、この Draft とは別に判定する。

**V09 の分割**: PR-B で確認するのは「ローカル生成物（承認済み許可リストで抽出した公開データとローカルのコード）から、クリーンな環境で主要集計を再現できる」ことまで。Fabric からエクスポートした Notebook・データでの再現（Fabric 分）は PR-D で確認した（[記録](evidence/pr-d-fabric.md)）。ローカル分の合格だけで V09 全体を達成済みとは扱わない。

実測データを Fabric に送るまでの条件。

1. W02: 試用を含めて追加支出 0 円・有料 capacity への移行なし（支払情報の入力なし）、利用期限、Workspace 等の作成権限（済み）。
2. G2 の通過（済み）と G1 の承認（済み）。
3. W04: 専用 Workspace で synthetic データだけを使った smoke test に合格（済み）。
4. **W06 の開始条件**（**Owner が開始を承認、2026-12-11**）。次をすべて満たし、1 つでも欠ければ W06 の前で止める。
   - W04 の合格。
   - 承認済み許可リストによる PR-B の抽出と V01・V02・V04・V06・V07 のローカル検証が合格し、PR-B の独立レビューに未解消の必須指摘がないこと。レビュー前のローカル合格は開始の根拠にしない。
   - 利用する（2 つ目の）テナントで、外部公開・外部送信に関わる 7 項目（上の W02 の結果に列挙）が無効であることを画面で確認し、結果を記録していること（済み）。

   W06 では承認済み許可リストを通した snapshot だけを取り込み、原本・拒否フィールドは送らない。

## 6. 独立レビューに渡す論点

1. **許可リストの網羅性**: `trace.yaml` を丸ごと拒否、`workspaceId` / `promptSha256` を拒否としたことは妥当か。許可した 29 − 1 フィールドのうち、公開しても問題のあるものはないか。型・範囲・パターンは十分に厳しいか。
2. **fail-closed の抜け**: 未分類・未知フィールド・不正パスの扱いに抜けがないか（`tests/` D で足りるか、大文字小文字の差など未試験の経路）。
3. **attempt の設計**: `attempt_id` を session ID と切り離す方針、`mention_only`（`safe-divide-r03-T0` の selftest STOP）を attempt に数えるか（`counts_as_attempt: UNDECIDED`）。
4. **UNKNOWN_ENVIRONMENT の位置づけ**: 正本が通すものを分析側が拒否することの是非。レジストリ登録の根拠（ラベル一致と実行環境の同一は別、`train-normalize-name-r01` の環境差はスコープで扱う）。
5. **許容誤差 1e-9 の妥当性**: 整数を float として比較しない規則と、Fabric 側（Spark）の型割り当て案。
6. **scope と decision の結び付き**: 16 件の図に 18 件版の判断を併記する規則（`decision_scope_match`）で誤読を防げるか。
7. **fixture の十分性**: 7 ケースが H2（片側欠測・重複・control 不一致・未知の環境・N/A）と V04（分母 0 を含む）を覆うか。足りない異常（例: run 行の重複 snapshot、スキーマ違反の YAML）があるか。
8. **V 番号の対応**: 実行計画 v1.0 §5 の V01〜V03 の記述と Issue 本文の V01〜V03 の定義が一致しない（後述）。どちらを正とするか。
9. 本 PR が「規則変更 PR」に当たらないことの確認（`.github/`・AGENTS.md・scripts・schemas を変更していない）。

## 7. 未決事項・既知の限界

- **V 番号**: 実行計画 v1.0 §5 は「V01–V03: 18/18 Run、9/9 ペア、16 件/8 ペア」と読めるが、Issue 本文は V01 = validate_pilot / snapshot audit + 取り込み、V02 = canonical 照合、V03 = 18/16 分離。本書は Issue 本文に従った。計画コメントの言い換えを訂正するかは Coordinator の判断。
- **`mention_only` attempt**: `safe-divide-r03-T0` の selftest STOP は DECISION.md の言及だけで退避ファイルがない。attempt に数えるかはレビューで決める。それまで V05 の母数は「記録済み 3 件（うち artifact あり 2 件）」と書く。
- **16 件の取り込み経路**: `summarize_experiment.py` は 16 ファイル入力、`compare_paired_blocks.py` は 18 ファイル + `--exclude`。入力が異なる（設計書 §4）。
- **wallClockMs の精度**: run-kit-g の Run は秒精度の近似（DECISION.md 開示事項 6）。比較は可能だが精度の注記が必要。
- **V06 の範囲**: 変換コードを変えたときは `TRANSFORM_VERSION` を手で上げる。上げ忘れても、既存の snapshot と行が違えば書き込みを拒否する。
- **PR-C**: 実測データの Delta 化・Fabric 実行（V08）は実施済み（[記録](evidence/pr-c-fabric.md)）。Fabric からのエクスポート（V09）と fixture 7 ケース（V04）の Fabric 分は PR-D で実施済み（[記録](evidence/pr-d-fabric.md)）。
- **CI 未配線**: 本テストを CI に載せるのは `spec-lint.yml` の変更（規則変更 PR）。載せるかは別判断。
- 基準 commit が shallow clone に存在しない環境では、`tests/` は失敗する（E は省略しない）。
- curated seed から落とした自由文の理由は分析テーブルに出ない。表示用の理由文が必要なら、列挙した理由コードとして追加する（レビューで決める）。

## 8. 実行方法

```bash
python -m pip install -r requirements-ci.txt   # Python 3.12
PYTHONDONTWRITEBYTECODE=1 python research/fabric-analytics-351/tests/test_plan_contracts.py
```

`--regen-inventory` で `contracts/source-inventory.tsv` を基準 commit から再生成する（許可リストを変えたときだけ）。
