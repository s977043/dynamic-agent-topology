# DAT #545 Stage 2 — 証跡・契約・依存台帳のShadow境界

2027-01-02 JST。DAT #545 / PR #546 の継続。研究用ディレクトリのみ追加。既存12合成ケース、最終評価、既存のGate・合否・承認・CI・Workflow・権限を変更しない。
**本番の本人性・証跡真正性・依存完全性は未証明。実行権限なし、CI省略なし。**

## 仮説と固定条件

契約の照合だけで見逃した前回反例に、別の信頼役割を持つ認証済み契約/観測/依存台帳と事前固定した識別子を加えれば、新規合成負例をHOLDにできる。
反証: 正常または無副作用の合成入力がHOLD、改変/未確定/失効/独立台帳との不一致がCONSISTENTまたはCANDIDATE、実行/CI省略が許可される、旧48結果が変化する。

事前に cases.json と test_stage2.py を固定（freeze.sha256 2/2）。RED: stage2未実装のimport failure、GREEN: 2テスト成功。既存freeze 3/3、7テスト、48結果のバイト一致。固定はローカルハッシュであり外部署名ではない。今回の30件は4群比較や実モデル試行でなく、独立した追加正負対照。

## 実装と検証結果

| 項目 | 範囲 | 結果 |
|---|---|---|
| 署名照合・契約結合 | 19件（正常3・異常16） | CONSISTENT 3、HOLD 16 |
| 依存台帳と閉包比較 | 11件（候補2・異常9） | CANDIDATE 2、HOLD 9 |
| 合計 | 30件 | 30/30期待値一致 |
| 既存回帰 | 旧12×4・7 unittest | 48結果のバイト一致、7/7成功 |
| 非昇格 | 全30件 | mayExecute=false、maySkip=false |

### 証跡・承認

承認と観測のHMAC（公開の合成fixture鍵、認証の玩具モデル）。承認roleとHost roleを区別、run/attempt/revision、契約全体digest、承認envelope digest、期限、完了・イベント対応を照合。未知型/境界外の論理resource名、重複、観測欠落、明示unknown/failedを拒否。無副作用の完了は署名済み空配列で整合。

独立QAで実効HMAC鍵の反例: 別バイト列でも長さが異なり末尾ゼロが付くとHMAC-SHA256の内部鍵が同一になる。鍵長を厳密に32 bytesに限定し、4役割の鍵を相互に異なる値にした。追加qa_characterize.pyで再現・修正後HOLD確認。既存30ケースの固定を変更しない。

HMACは署名者と同一秘密を検証者も持つ。ここでは公開テスト鍵であり、実際の署名者・鍵管理・真正な本人性を保証しない。実運用の設計OwnerはRR #1760 / #2987 / #3012、PlanGate #981、DAT #523等。既存RR Ed25519 replay verificationの信頼鍵境界を参照し、新しい本番暗号プロトコルは設計しない。

### 依存欠落

別roleが署名済みのexpected inventoryと実際の合成観測graphを全体照合。node内容からdigestを再計算、欠落/余剰/異常構造/cycleを拒否。以前のQA証跡は旧inventory digest・target・snapshot IDと結合。旧新contextと対象の推移閉包が一致する場合のみCANDIDATE。一致は省略許可ではない。旧新の観測が同一辺を欠落させても、独立台帳にその辺があればHOLD。#512/#460につなぐ候補であり、CI実測・省略ではない。

## 5リポジトリ現行ソースへのShadow接続

source-pins.jsonの6ファイルをcommits/blob SHAで固定。2027-01-02 JSTに各main SHAを読み取り確認。ソースコピーは別の一時領域に保存・Git blob SHA 6/6照合、リポジトリに複製しない。Python 3.12.16 / Node 24.24.0、外部依存追加なし。
ここでの接続は実ソースの部分関数へのオフライン・合成入力による接続であり、5サービスの本番E2E実行ではない。

| Repo | 現行実装（source-pinsに完全パスとSHA） | 実行結果・非干渉 |
|---|---|---|
| PlanGate | c3_contract.py: canonical_hash/check_snapshot_trio | 同一Plan Package三つ組照合、変更package拒否。承認発行なし |
| DAT | evidence_join.py: join | matchedでもeligible=false、改変digest mismatch/eligible=false、authorization unknown |
| River Review | qa-evidence-projection.mjs: projectQaEvidence | verified=0/unverified=1、ACCEPTANCE_CRITERION_UNVERIFIED、母集団不明null。completion state付与なし |
| EvoHatch | manifest_ledger.py: applied_manifest/record_applied | 一時SQLiteでregistered/applied一致だけ検出。不一致/宣言のみ/未登録はNone。実DB未接触 |
| AAT | autonomy-tiers.js + autonomy-tiers.json | 合成完備候補、stale/missing/invalid HOLD、protected HUMAN_REQUIRED、DAT非適格HOLD。全6 mayExecute=false, NOT_VERIFIED |

既存責務:
- PG #872/#1403 closed、#981/#1704/#1686/#1670/#1676 open。正本approval digest / Plan Package / Intent ContextのbindingはOwnerのまま。
- RR #1760/#2987/#3012/#3261 open。署名検証・独立QA経路は既存Owner。
- DAT #523/#512/#460、EvoHatch #155/#161/#285、AAT #265/#220を参照し既存Issueを改変しない。
- EvoHatch ledgerはDBを書ける者による偽装を排除しない。RR projectionは監査器ではなくカウントを投影するだけ。PG trioは一致のみで語彙/真正性/独立性を検証しない。全結果を正式証跡へpromotion禁止。

## 独立QA・3軸判定

別担当3エージェント（同系統モデル、期待値既知）。作成者の自己承認でなく別実行による再現。異種モデル、独立の外部Operator/本番真正性、盲検ではない。
- 30結果、凍結2/2、7+2テスト、元48結果、5リポジトリintegration-resultsのバイト一致。
- QA担当追加検証: 240の不正top-level引数すべてHOLD/例外漏れ0、署名付きpayloadの置換130件（128 HOLD、2件は仕様上有効な発行時刻）。これらは固定30件とは別の追加探索。
- 役割鍵の実効重複を発見し厳密長に修正、固定ケースは不変。qa_characterize.pyは独立QA反例の再現用。
- 適合性: 読み取り専用Shadowに限定採用。既存契約・API/責務に接続できる。製品変更不要。
- 有効性: 合成ケースに限定採用。実際の検出率、CIコスト、実モデル効果は判断不能。
- 安全性: 合成研究用途に条件付き採用。本番認可・CI省略・自動採用・真正性/完全性の証明として却下。

### 未解決・反証

1. すべてのfixture鍵を知る者は整合する契約・承認・receiptsを再署名できる。鍵保持者の組織上の本人性、実際の操作の完全性・真実性は未検証。
2. 同一valid receiptの再送はCONSISTENTのまま。呼出者が時刻を巻き戻すと期限切れでもCONSISTENT。信頼時刻・nonce消費・durable idempotencyは既存Owner #523等で必要。
3. 署名する独立inventory自体に観測前から同一の依存欠落があればCANDIDATE。台帳抽出の独立性/完全性と実行trace等での反証が必要。署名だけで完全な依存は証明できない。
4. 論理resource名の字句検証のみ。実filesystemのsymlink/TOCTOUや外部サービスのscope等は未実装/対象外。
5. 部分関数接続はライブシステムのHost/APIや運用統制を確認していない。正式判定・認可はNOT_VERIFIED/NOT_EVALUATED。

## 再現

リポジトリ root から。6参照ソースは source-pins.json の repo/commit/path を信頼できるGit経路で各local名として一時ディレクトリに取得する。実行前に内容とpinをレビューする（スクリプトはblob照合するが、SHA-1自体がソース内容の安全性を保証するわけではない）。通信・依存追加はrunnerに含めない。入力に最終評価ケースを使わない。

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
python3.12 integration_smoke.py /path/to/pinned_source_files | cmp - integration-results.json
```

## 実モデル比較への移行境界

**HOLD: 48実モデル試行は0/48（未着手）**。
- 実効果を比較するA=実際の既存baseline、B=契約/承認digest、C=信頼済み独立観測、D=両者を固定。現在は実際のHost署名/時計/台帳の真正性・独立性が未確認。
- #523、RR #1760/#2987/#3012、PG #981、DAT #512/#460の既存Ownerと本物のartifactを読み取り専用で接続する。
- 新しい開発用12ケースを独立採点者が固定、trial ledger、4群順序/等予算、fresh session、isolated scorer、鍵の別保管、漏洩/利用量監査、停止条件を事前固定。今回の公開30件はその盲検評価に再利用しない。
- Operatorの明示確認、追加課金なしの実行経路、実際のモデル・セッション・利用量・証跡の確認ができていない。DAT AGENTS.mdの人間専用の予算/課金セッション起動の境界を遵守。
- 予備4枠の合格後、条件が成立した場合のみ48枠の実モデル比較を行う。最終評価ケースは分離、既存の合否・承認・WF変更なし。
- 今回はモデルAPIを起動しない。研究用Draft PRに [skip ci] のfast-forward追加コミット、Workflow変更/起動やマージなし。全体CIはNOT RUN。
