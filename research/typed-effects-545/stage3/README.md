# DAT #545 / #546 Stage 3 — 署名主体・承認結合・再送/時刻・依存完全性

2027-01-02 JST。**研究用Shadowのみ。実行・CI省略・正式な認可/合否は付与しない。** Stage 1/2の24ファイルを無変更で保全し、新規公開合成ケースだけを使う。最終評価ケース、既存規約/承認境界、スキーマ、Workflow、本番鍵、実DBは未変更・未接触。実モデル試行なし。

## 仮説と評価条件

Stage 2の残存反例を、外部供給の信頼鍵・承認原本と実行証跡のdigest・親の信頼時刻・永続台帳・独立抽出/traceによって検出できるか。正例のHOLD、異常のCONSISTENT/CANDIDATE、理由不一致、権限昇格、旧結果の変化で反証する。
実装着手前に cases.json/test_stage3.mjs のSHA-256を固定、RED（fixtures.mjs未実装のimport失敗）→GREEN。新規40件は合成の決定論的判定（鍵はメモリ内の毎回新規Ed25519 ephemeral生成）。鍵や署名をresult・repoに保存しない。40件は実モデル試行数に算入不可。

| 評価 | 件数/結果 |
|---|---|
| 署名/鍵/承認/再送/時刻 | 28件：CONSISTENT 4、HOLD 24 |
| 依存台帳/独立抽出/trace | 12件：CANDIDATE 2、HOLD 10 |
| 固定40件 | 40/40 verdictと理由一致、mayExecute/maySkip=false |
| Stage 1/2回帰 | 48/48・30/30、既存7+2 unittest成功、全結果cmp一致 |
| Stage 3 | Node tests 2/2（40件＋2検証者同時再送）、freeze 2/2 |
| 追加QA/Bridge | qa_probes: 16項目結果（競合を含む）、Bridge 3対照、結果再生成一致 |

## P0-1 署名主体・鍵管理

Node標準CryptoのEd25519で実署名/検証を使用（外部依存追加なし、言語移行ではない）。合成のapproval/host/clock/source/inventory/trace/qa/anchorの8役割を外部pin keyringで分離。実公開鍵型・正規PEM・DER fingerprintを照合、複数role同一鍵・未知鍵・失効/有効期限・役割不一致はHOLD。署名domain/key ID/role/payloadを結合する。検証時と発行・観測時の鍵有効期間を検査。同一ローカルプロセスのephemeral鍵なので、現実の主体の本人性/SSO/鍵保管/失効配布/時刻取得を証明しない。秘密鍵発行・保管の本番変更は禁止。

## P0-2 承認と実行証跡の結合

run/attempt/revision/policyDigest、contract digest、approval envelope digest、nonce・receipt ID・イベントを結合。明示completed以外、欠測、変更、期限切れ、境界外論理resourceはHOLD。無効果正例を受理。実関数の合成出力をBridgeで束縛（後述）。実際のホストが作った真正な本番receiptは未取得。暗号署名の主体と実行の真実性は別。

## P0-3 再送・信頼時刻

署名付きclock tokenをcontext/contract/nonceと結合し、外部供給のtrustedNowとの差2秒以内・未来時刻なし・承認/鍵期限・receipt完了時刻を検証。trustedNowをホスト時計として実証したものではなく、fixtureの時刻。
SQLiteのBEGIN IMMEDIATE、run+attempt、nonce・receipt ID一意性、高水位時刻。新規接続での再送、同時競合（1受理/1 HOLD）、時刻巻き戻しを検出。トリガー拒否、書込み後postcondition、欠落DB HOLD。DBは完全に一時領域。

追加の auditAnchored は、別のanchor roleが署名した ledgerId/sequence/stateDigest と外部から供給された最新sequenceを同じSQLiteトランザクション内で照合し、local DBファイルを旧版へ戻しても最新pinが残る場合にHOLD。anchor欠落/旧checkpoint（現DBが先行）もHOLD。一方、DBと外部の信頼済みstateが同時に旧版になると受理できる。外部サービスの真正な単調性、権限・改変防止、checkpointの安全な公開/クラッシュ回復/可用性は未検証。audit（非anchor経路）とauditAnchoredを区別。自動採用や実行は一切しない。

## P0-4 依存台帳の完全性

外部source manifestに列挙された全ノードと内容SHA、手作業で別に用意したinventory/traceの署名、旧QAのsource/inventory/trace digest/targetを結合。tiny synthetic DSLの明示dep行から別処理で全graphを導出し、inventory同士・traceとの一致、dependency delta・cycle・source欠落・context差を検査。両独立台帳が同じ辺を欠落させても、sourceの明示depに存在する限りHOLD。実言語の動的import/生成コード/環境/推移依存を完全に抽出したものではない。bodyに隠れた意味依存は双方の抽出・traceが見逃す実証反例あり。署名者全体の共通欠落/偽造がある場合は保証しない。CANDIDATEはCI省略不可。

## 5リポジトリの現行部分関数を使ったShadow連携

Python 3.12.16、Node 24.24.0。RR指定Node22が未搭載のため正式runtime互換性は未検証。外部依存追加なし。18の実ソースblobを参照pinで照合（PG/RR 14、DAT/Evo/AAT 4）。参照ソースは別一時ディレクトリのみでrepoに複製しない。対象main:
- DAT 0b838684461adc7e70cfc6fff9fb9f99cfa81fd8でevidence_join.pyを固定。提出作業中の最新main 666308cbf0e52fd60c4995f5d92e78657d47686bでもjoin blob、AGENTS/AGENT_HARNESS、Workflow7本が同一。
- PlanGate 39d28473f5e63e101299669253ee61eb4740f8af
- River Review 3cf4ee0c4ec44fa6eb1ac85cfa93e3cef4c3c47d
- EvoHatch 894c3e3ad353a6ad9f2a89d967346ab57ad84d85
- AAT 49db64a59d58bace77629897159c3d57a066c208

| 基盤 | 実関数の検証 | 留保 |
|---|---|---|
| PlanGate | plan_contract.build_record/validate_record（新規TASK-9901、承認原本byte digest、Plan Package・record digest）、原本/Plan変更拒否 | legacy C3合成データ、正式承認発行なし |
| RR | buildPairedReplay/buildReplayVerification、実Ed25519、誤鍵・誤署名・manifest/replay改変拒否 | 同一receipt・未来issuedAtが署名検証単体で通る。readOnly、decision=null、requiresHumanApproval=true、autoPromotion/autoCanary=false |
| DAT | 既存 evidence_join matched/stale/mismatch | matchedでもeligible=false、authorization unknown |
| EvoHatch | DurableLedger/SyntheticHost、同一event再送ALREADY_PROCESSED、1 spend/1 adoption、失効HOLD、旧generation STALE_WORKER | 2DBを同時巻戻しするとCOMPLETED再現、外部anchor必要。実hostは未接触 |
| AAT | observeShadow 4対照 | SHADOW_CANDIDATE/HOLD/HUMAN_REQUIRED/HOLD、全mayExecute=false/NOT_VERIFIED |

Bridgeは実関数の新規合成結果ファイル2本の生bytes SHAと承認原本/plan package digestを、別の合成contract/approval/receiptに結合。modified approval / modified DAT evidenceはHOLD(contract-context)、一致のみCONSISTENT。結果ファイルを同じ実行で再生成・照合してからBridgeを実行する。raw bytes結合の検証で、真正な本番署名・5サービスのライブE2Eではない。署名前の全結果を取り換え、鍵保持者が再署名する脅威には未対応。責務: RR #1760/#2987/#3012, PG #981, DAT #523/#512/#460, EvoHatch #155/#161、AAT #265/#220を参照。既存Issue再起票・他リポジトリ変更なし。

## 独立QA、修正、3軸

別エージェント3担当（同系統モデル・期待値既知、異種モデル/盲検ではない）。初回必須指摘:
1. 現在有効だが発行時点未有効の鍵で通る → keyAt発行時刻検査、approval/host/clock全HOLD。
2. sparse Array＋非index属性で同一canonical、非列挙属性等署名対象外 → strict own enumerable data properties/indices、隠し属性/accessor/sparseすべてHOLD。
3. SQLite triggerが消費行を消す → trigger拒否・insert/clock postcondition、HOLD。missing DBを作らない。
修正後も40件の凍結・理由・結果不変。独立QAでさらに別receipt/nonce再送・追加4回競合・時刻境界8対照、5基盤結果、bridgeを再実行。未解決の必須指摘なし（限定合成Scope）。
- 適合性: 限定採用。既存Owner/既存合否・認可を変更せず、実装利用。
- 有効性: 合成の限定採用。実基盤の検出率、コスト、実モデル性能は判断不能。
- 安全性: 条件付き限定採用。production認可・CI省略・自律採用・実運用安全証明は却下。
- 任意実行JavaScript Proxy、raw JSON重複キーの厳格パースは境界外。graph署名には発行時刻欄なし（評価時の鍵状態検証のみ）。DB schema/所有権/外部anchorの実運用信頼と完全な依存グラフは未保証。

## 再現

新規公開合成ケースだけ利用。6 Stage2 pinは旧版の再現用。Stage3実sourceの18ファイルは pins JSONのrepo/ref/path/localまたはrelative通り一時領域へ、pin/内容を確認して取得（通信や依存追加はコマンドに含まない）。

```bash
cd research/typed-effects-545
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c freeze.sha256
python3.12 -m unittest -v test_shadow
python3.12 shadow.py | cmp - results.json
cd stage2
sha256sum -c freeze.sha256
python3.12 -m unittest -v test_stage2
python3.12 stage2.py | cmp - results.json
python3.12 qa_characterize.py | cmp - qa-results.json
python3.12 integration_smoke.py /path/to/stage2-pinned-refs | cmp - integration-results.json
cd ../stage3
sha256sum -c freeze.sha256
node --test test_stage3.mjs
node run.mjs | cmp - results.json
node qa_probes.mjs | cmp - qa-results.json
python3.12 integration/pg_rr/pg_rr_smoke.py /path/to/pg-rr-pinned-root | cmp - integration/pg_rr/pg-rr-results.json
python3.12 integration/evdat/evdat_smoke.py /path/to/evdat-pinned-refs | cmp - integration/evdat/integration-results.json
node bridge.mjs | cmp - bridge-results.json
```

## 実モデル48への移行判定（HOLD）

実モデル48は0/48。Operatorの明示確認と追加課金なしの実行経路が未確認。真の外部信頼鍵・署名者本人性・独立観測・anchorのmonotonicity/clock/台帳抽出の完全性も未確認。DAT AGENTS/HOTLのHuman専権を維持。次の実機条件は、既存契約の利用範囲・Operatorを確認した上で、秘密を持ち出さずに公開鍵fingerprint/鍵失効状態、PG承認原本SHA、host真正なreceiptのSHA/issuer/run/attempt、信頼時刻、外部checkpointの鮮度と再送反例、実依存抽出の独立差分を取得すること。所有者・真正性を確認できない出力はUNKNOWN。
新規合成開発12ケース（今回公開40や旧12とは別）・実baseline A、B=承認結合、C=独立観測/再送、D=両者を凍結。均等モデル/努力/予算、4群順序、fresh session、独立scorer・対応表別保管、trial ledger・利用量・停止条件・真正な生出力保存を固定。予備4枠合格後だけ48枠。最終評価素材は分離・未接触。
Git直取得はTLSエラーで無効化せず。GitHub API固定SHAのfast-forwardでDraft PRのみを更新、mainの既存treeに旧24研究blobと新Stage3だけを追加し、main自体には書き込まない。 [skip ci] を付けてActions起動なしを確認、CI未実行・マージなし・正式採用なし。
