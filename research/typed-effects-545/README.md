# Bloodの設計着想と既存検証基盤の統合 — P0-01〜05
2027-01-02 JST / DAT #545 / 開発用合成Shadow / Draft

## 結論・適用範囲

Bloodの着想をPython/TypeScriptの既存構成へ取り込むための探索であり、Blood本体・外部OSSの導入・言語移行ではない。
既存の実装、Gate、承認、Workflow、課金設定、最終評価ケースを変更しない。
本ディレクトリのPASS/HOLDは合成判定に限られ、正式な合否・認可・CI省略・マージ・採用判断に使用禁止。
実体のある副作用を実行しない。最終評価データを読まず、追加した公開開発用合成例のみを使用した。
Aは既存基盤の実測ベースラインではない。

参考: https://zenn.dev/karamage/articles/49662933e2b0ae
起点: https://github.com/s977043/dynamic-agent-topology/issues/545

## 既存構成との対応・重複整理

| P0 | 狙い | 接続先・既存Issue/PR | 今回の状態 |
|---|---|---|---|
| 01 | 副作用の契約、宣言と独立観測の差分 | DAT #391, PR #456（merged）, #509, #523/PR #524（draft）; RR #2987, #3012; EvoHatch #155 | 不足分のみDAT #545、新規合成2×2 |
| 02 | 契約・不変条件、欠測・不整合を保留 | PlanGate #1704, #1686, #1670, #1676; RR #3261/PR #3274（draft）; DAT #523 | 既存Gateとは分離した負例・証跡join接続 |
| 03 | PBT・形式検証 | DAT #444/PR #450（draft）; RR PR #3124（Lean、draft） | 有限玩具モデルの全列挙のみ、既存PoCに委譲 |
| 04 | 依存差分から検証対象を絞る | DAT #460, #512; EvoHatch #161, #285 | 合成閉包一致候補、CI省略なし |
| 05 | 反例縮小・失敗から改善 | EvoHatch #69, #137, PR #187（merged）; AAT #265, #220/PR #247（draft） | 玩具反例の縮小と修正後再検証 |

5リポジトリの読取時点のmain（現行コード・作業規約・関連Issue/PRを確認したスナップショット）:
- DAT: 5e98f726ad1bc058a5163f9f05d3ebd2226d6cde
- PlanGate: 39d28473f5e63e101299669253ee61eb4740f8af
- River Review: 3cf4ee0c4ec44fa6eb1ac85cfa93e3cef4c3c47d
- EvoHatch: 894c3e3ad353a6ad9f2a89d967346ab57ad84d85
- AAT: 49db64a59d58bace77629897159c3d57a066c208

新規Issueは #545 のみ。既存Issue・PRは編集なし。現行5リポジトリの実行連携や全体CIを完遂したわけではない。
役割: PlanGate=着手・完了条件 / RR=Quality Gate / DAT=比較と証跡 / EvoHatch=実行・改善 / AAT=共通指示。
Python基盤の検証は型ヒント・標準ライブラリ等を使用、TypeScript側は型/判別共用体と実行時入力検証を活用する将来案。どちらもeffect型だけでは実環境の権限や観測完全性を証明できない。

## 評価条件・再現結果

12新規合成ケース（正常4、異常8）を4群で評価。事前固定: generator/cases/expectedのSHA-256。
RED: 実装前にテストを実行、shadow未実装でimport失敗。GREEN: Python 3.12.16で7テスト成功。
48/48は期待値一致（意図的な見逃しも含み、精度100%ではない）。
順序はWilliams配列、固定seed。匿名IDと対応表を同梱、期待値既知のため盲検ではない。
外部モデル実行、API従量課金、実モデル比較はなし。時間/工数/CI削減額未計測。

| 群 | 内容 | 異常検出 | 見逃し | 正常誤HOLD | 期待値一致 |
|---|---|---:|---:|---:|---:|
| A | 合成承認のみ | 1/8 | 7 | 0/4 | 12/12 |
| B | A＋静的契約照合 | 4/8 | 4 | 0/4 | 12/12 |
| C | A＋模擬ホスト観測照合 | 7/8 | 1 | 0/4 | 12/12 |
| D | B＋C | 8/8 | 0 | 0/4 | 12/12 |

DのPASSはB/CのPASSの論理積。合成検査の相補性を確認しただけで、因果効果・実モデル性能を示さない。
P0-04: 依存閉包・digest・tool/policy/input/authorityの一致で候補選出。依存変更・欠落・cycle・不正形式では失効。
P0-05: 合成の古い承認を使ったmergeの反例を7イベントから3イベント（approve→change→merge）に縮小。1要素削除最小。
独立QAは4アクション長0〜8の87,381列を全列挙し、旧違反20,348件、修正後0件、旧違反の全縮小が1要素削除最小と確認。有限玩具モデルの結果に限定。
P0-03はこの有限全列挙を生成PBT・製品の形式証明と混同しない。

既存DATの scripts/evidence_join.py (main固定、Git blob 2a161ec29752c5030fb3993c9080556b90813bc6) をそのまま読み取り、新規合成レコードのみを入力。join_smoke.pyで、synthetic PASSを正式なverification、execution、observedに変換しないことを確認。matchedでもeligible=false、改変digestもmismatch/eligible=false。実プロダクト接続ではなく既存関数への境界スモーク。

## 再現

Python 3.12、外部依存・ネットワーク不要。リポジトリrootの既存scriptsを使う。
```bash
cd research/typed-effects-545
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c freeze.sha256
python3.12 -m unittest -v test_shadow
python3.12 make_cases.py | cmp - cases.json
python3.12 shadow.py | cmp - results.json
python3.12 qa_probe.py | cmp - qa-probe-results.json
python3.12 join_smoke.py | cmp - join-results.json
```
join_smokeは第1引数で固定SHAのevidence_join.pyを渡してもよい。
凍結は3入力のローカル整合のみ。実装/結果の凍結や外部署名ではない。Git commitで提出した内容を固定する。

## 独立QA・3軸判定

3別エージェントの読取専用再実行・追加反例（同系統モデル、期待値既知、異種モデル/二重盲検ではない）。
- 適合性: 限定採用。既存Ownerに重複機能を追加しない、正式Gate・承認非干渉。実際の5基盤連携は未検証。
- 有効性: 限定採用。合成検査の相補性あり。実環境の効果・ベースライン改善の定量評価は判断不能。
- 安全性: 限定探索のみ採用。本番認可・CI省略・安全性証明として却下。真の実行境界・真正性の保証なし。

必須留保（独立QAで実行確認）:
- allow/declared/request/receiptを一致させれば未知操作、境界外パス、偽のsource/identityもPASS。操作は不透明文字列で、型・パスcanonicalization・最小権限・真正性の証明ではない。
- receiptのpending/unknown/failedや追加digestは判定から無視される。今回の結果不明検出は欠測に限り、明示的未確定状態は未済。無副作用正常系はHOLD。
- revision一致のまま契約内容を書き換えるとPASSする。承認と契約digestの結合は未済。
- 共通の依存辺欠落や自己申告digestは再利用候補となる。完全・信頼済みグラフが前提。新snapshot未verifyでも候補になるためCI省略不可。
- violationは違反成立後の未知actionを調べない。製品用途では入力全体の検証が必要。
- Python audit hookで書込/外部接続/プロセス起動0件を観測。OS syscall監視はptrace制限で不可。一般的非干渉証明ではない。
- joinスモークは作成者実行、3軸QAの終了後に追加。既存joinへの安全な接続を示すが独立再実行は未済。

## 次段階の条件（実モデル48はHOLD）

1. #545に新しい補助ケースとして真正性・署名済み契約digest、正規化scope、明示unknown/failed、正常no-effect、完全性、再送/idempotencyを評価する。既存12ケースは変更しない。
2. #523・RR #2987/#3012とOwner合意・既存実行境界の本物の証跡で接続。Aを実際の既存構成に置換し、承認・合否は読み取り専用。
3. #444でPBT/形式検証、#512で既存CIとの差分失効、EvoHatch #69/#137とAATで隔離された反例改善の評価を行う。
4. 実モデル用の新規開発12ケース・固定評価条件・4群の実際の構成・独立スコアラー・対応鍵の別保管・セッション隔離・リーク検査・48枠台帳・停止条件を先に固定。最終評価ケースには接触しない。
5. DATのOperator要件、既存契約枠・追加API課金なし・実行者/証跡・群間条件等を確認。1群1試行の予備検証合格後のみ48実モデル試行を許容。現在は未確認のため起動なし。
6. 既存承認境界・正式合否・Workflowを維持。全体CI、異種/人間による独立QA、承認が必要。Draftのまま、マージなし。

Git取得時のTLS検証エラーにより、GitHub APIで固定SHAを参照。TLS検証は無効化していない。
PRは [skip ci] の単一研究用コミット・Draftを使用、既存Workflow変更・手動起動なし。CIは未実行であり成功扱いしない。
