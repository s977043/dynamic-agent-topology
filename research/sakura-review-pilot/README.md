# さくらのAI Engine レビュー比較：Offline候補PoC

**PROPOSED / SYNTHETIC OFFLINE ONLY / live NO-GO**。正本は [#339](https://github.com/s977043/dynamic-agent-topology/issues/339)。正式Experiment、Runtime adapterではない。実接続/Gateの候補実装を追加したが、本作業では実行しない。EXP-001・DAT既定契約・schema・必須CI・権限を変更しない。

## 比較するもの

同じモデル、元入力、共有一次回答、出力形式で、追加推論（A→B）とVerifier役の指示（B→C）の差を観測する準備。Aは一次レビュー、Bは自己再点検、CはVerifier。B/Cのuser messageと設定は同一で、system内の一文だけ変える。各case×repeatでAを共有し、B/Cの順を全blockで交替し、Testは反復ごとにcase順を1つ回転して各case内の先行側も交替する（3反復の2:1はcase間で均衡）。独立モデルや純粋なTopology効果は証明しない。仮説・未確定の採否基準は `protocol.yaml`。

## ケースと由来

`rr-inventory.json` はRR固定版17行を内容ハッシュで照合した棚卸し。出典・MIT・重複1組（10/12行）と除外理由を記録した。RRのdiff本文は再配布せず、`mustInclude` / `expectNoFindings` は正解へ流用しない。#340の文書を変更せず参照する。RR候補は動作仕様・完全な実行環境・再現oracleが不足するため今回すべて除外。これはRRに欠陥があるとの判断ではない。

`case-manifest.json` の15件は今回作成した公開可能な合成Pythonコード（repository MIT）。元コードはoracleの `corrected`、新コード・unified diff・仕様は `cases/`。外部の非公開コードや実キーは使わない。`sourceHash` は元コードのUTF-8、`inputHash` / `oracleHash` は対応JSONファイルのバイト列のSHA-256。

- 暫定Train Q13–Q15：文字列順序、中央値（複数欠陥）、文字列結合（clean）。各2反復。
- 暫定Test Q01–Q12：8欠陥あり（うち1件は複数欠陥）、4対象欠陥なし。各3反復。
- TrainとTestで同一/近似diffや同じ実装を共有しない。Test内には認可・例外・asyncなどの対照領域があるため独立性を過大評価しない。
- 欠陥ごとに意味、位置、重要度、再現checkを保持。修正版は全checkに合格、新コードは対応checkで失敗することを検査。cleanは列挙した仕様の検証であり未知欠陥不存在の保証ではない。
- 難易度は作成者の暫定判断。短く明示的な人工コードであり、実案件への代表性・難易度の妥当性は未確立。**件数と動作確認はケースセットの独立採択を意味しない。G1は限定的feasibility/役割指示pilot用に限り別セッションで確認済み。**

## 再現（Python 3.12・標準ライブラリだけ）

リポジトリrootから実行。トークンを設定しない。`pilot.py` のOffline入口はfake以外のtransportを拒否する。別moduleの実接続候補は [EXECUTION_READINESS.md](EXECUTION_READINESS.md) を参照し、準備作業では呼ばない。公式仕様の取得は文書のGETのみで、モデルAPIへ接続しない。

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/pilot.py validate
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/tests/test_offline.py
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/pilot.py matrix --split test --seed 339
# 保存先はGitの外。以降の値はすべて合成結果である。
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/pilot.py run-offline --split train --seed 339 --cap 126 --ledger /tmp/dat-sakura-demo.sqlite
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/pilot.py run-offline --split test --seed 339 --cap 126 --ledger /tmp/dat-sakura-demo.sqlite
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/evaluate.py summarize --split test --ledger /tmp/dat-sakura-demo.sqlite
```

同じ台帳でTrain/Test合計126送信を表現する。capは作成時に固定、再開で増減できない。これはAPI予算の承認ではない。新しい `live.py` はpreflightを同一累積台帳へ統合するが、旧Offline台帳の移行・fake/live混在は拒否する。台帳を別名にすれば別の合成実行となるため、将来liveではOperatorが承認ID・保存先を単一に固定しなければならない。

## 台帳と失敗

SQLite `synchronous=FULL` のcommitでin-flightを保存してからfake送信する。ファイルロックで同時起動を拒否、全予定callを開始時に確保、完了済み/失敗済みは再送しない。Train/Test共通cap、固定seed/matrix/freezeを照合する。cap到達後の未送信はplannedのまま残す。SQLite破損・結果不正は保持して拒否する。ローカルファイル改竄への暗号学的耐性は提供しない。

401/403・redirect・予期しないHTTP・model変更・秘密パターンは永続STOP。429/5xxは失敗として保持し自動再試行0回。timeoutはunknown、クラッシュのin-flightも再開時unknownとし、自動再発行しない。Aが失敗すればB/Cはupstream-failure。これは、実通信に対する安全性の実証ではない。別moduleに固定HTTPS URL・redirect禁止・timeout・承認Gateを追加した。自動retryは0回。追加済みの接続/Gate準備は別セッションの独立レビューとCIを経てmerge済み。実測preflightは未実施で別途必要。今後の差分は新たに独立レビューが要る。

保存は形式検証済みfindings、usageの数値3項目、時間、状態、UTC開始/終了、request hash、HTTP status、許容値だけのfinish reason、内部で生成したfailure reasonのみ。不正JSON・打切り・model不一致でも観測した数値usageを保持する。raw応答・ヘッダー・エラー本文・内部reasoning・環境変数は保存しない。既知の秘密形式は拒否するが、任意の秘密を完全に検知する保証はない。**公開は別の人手確認を要する。** `.gitignore` は補助であり、無害化やGit外保存の代わりではない。

## 条件を伏せた採点

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/evaluate.py blind --split test --ledger /tmp/dat-sakura-demo.sqlite --out /tmp/dat-sakura-blind.json --key /tmp/dat-sakura-key.json
# 判定者はblind資料とoracleだけを読み、対応key・台帳・条件名・実行順を見ない。keyはsnapshot hashと対応mappingを含み、異なる出力/台帳への適用を拒否する。
# judgmentsは {"E0001":[{"findingIndex":0,"label":"tp","defectId":"Q01-D1","reason":"再現根拠…"}]}。
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/evaluate.py summarize --split test --ledger /tmp/dat-sakura-demo.sqlite --key /tmp/dat-sakura-key.json --judgments /tmp/dat-sakura-judgments.json
```

意味照合は自動キーワード採点しない。仕様違反・成立条件・位置・根拠・影響を確認して `tp` / `fp` / `additional` / `pending` を選ぶ。未知の妥当指摘は再現と独立裁定後だけ `additional`、未裁定はpending。既知欠陥に最大1TP、重複はFPとして別計上。モデルが重要度を自己申告しても重大recallにはoracleの重要度を使う。判定者・根拠・版・時間の記録とoracle訂正履歴はG7で保存する。判定なしのfake出力を品質Evidenceにはしない。

集計は正常応答のみ、全予定（欠測の期待欠陥は未検出）、3条件成立paired、case内反復を集約したpaired差を分ける。recall/precisionの分母0はnull。clean無応答は合格にしない。未裁定数・precision反転可能性・成功/失敗/未送信を表示する。Aの論理経路はA、BはA+B、CはA+Cでtoken/時間を算出し、共有Aの実消費と区別。usage欠測は推測しない。部分欠測時のknownLogicalTokens/Secondsは取得済み経路分の小計、missingLogicalUsage/Secondsは経路全体を確定できない件数。失敗Aの観測済み費用もB/Cの取得済み小計へ残す。physicalKnownTokensは共有Aを二重加算しない。時間はfake送信から検証完了までで、モデルLatencyではない。自動verdictは常にINCONCLUSIVE。負担の許容条件を含む最終採否は凍結前に確定する必要がある。

## Freezeと状態

`freeze.json` はこの候補の入力・oracle・prompt・protocol・実装・テストをSHA-256で固定するローカル整合性表。開始/再開時に現在の全ファイル集合と照合する。盲検資料生成と集計でも台帳のfreeze/matrixに照合し、変更版oracleでの暗黙の再採点を拒否する。EXP-001のfreezeとは独立し、G5の承認を代替しない。変更時は差分・理由・再検証を残して再生成、既存台帳は再開不能になる。freeze自体の信頼はレビュー済みGit headを根拠とする。

G0で確認したmainは `ed4b1082a290005c7c0b010ddb709def77521e64`。#340 head `81735c3e32c62d4fa6313ae407a0bc69e56df456` は棚卸しのみ。#332/#334/#336は別研究、#337は依存更新で今回の変更と競合するパスなし。関連研究#248/#302/#82は上書きしない。公式仕様確認日は2026-12-01 JST（`protocol.yaml` の2 URL）。max_tokensは推論分を含み、API seedは使わない。実際のJSON・usage・モデル応答は未検証。

無償プラン・モデル利用可能・RAG 0件・料金0円表示は依頼時点の観測。トークン保存は本人申告で技術検証していない。残量表示「-」と表示不一致の注意により最新残量・費用は未確定。

**残Gate:** G1の限定的feasibility/役割指示pilotとしてのケース採択は別セッションで確認済み（実務代表性/難易度/効果は未実証、本人のcaseAcceptanceRefは必要）、G2（接続/Gate準備の独立レビュー・CIは完了。今後の差分は再度必要）、G3の最新プラン/残量/費用/Operator/対象head/範囲/期限の明示承認、G4実測preflight/Train、G5の設定・oracle・採否/負担基準の凍結とTest承認。G3でTestを許可しない。表示制約で残量・費用を判断できなければNO-GO。本タスク中の実APIは常に禁止。今後追加するAPI接続/Gateの差分は新たにレビューし、実動作はG3以降にのみ確認する。

将来の承認案は、reviewedHead/CI・Operator/環境・公開合成入力だけの送信範囲・allowedStages・上限・予想費用・停止条件・単一のGit外台帳・validUntilを埋めて提示する。候補はpreflight≤6、Train18、Test108、通常≤132、hard cap200（未承認）。空欄や期限切れの承認では実行しない。

接続/Gateの追加Offline QA: `PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/tests/test_live_offline.py`。架空承認と差し替えたHTTPのみ、実ネットワーク・実tokenなし。承認templateは未確認値をnull/falseにする。
