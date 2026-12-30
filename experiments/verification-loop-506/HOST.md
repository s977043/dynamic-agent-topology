# #506 Host と River Review の接続検討（Shadow）

## 実装範囲

host.py は外部接続しない。1プロセス、1試行の事前予約台帳。全群同一上限を別々のTrialに渡す。補助役を含め、呼出ごとに整数のtokens、seconds、cpu_seconds、rss_bytes（保守的な予約和）を切り出す。秒は切り上げ。残量の再配分なし。例外時は試行を中止し、再起動で台帳を再作成して続行しない。プロセス外の上限強制は未実装。

各課題で固定モデル、推論設定、共通指示全文、ツール仕様と順序、fixture版をcontextで照合する。群別処置の差分は別途固定。Hostが実効プロンプト・履歴なし・別作業領域・同一設定を確認する。指紋だけで隠れた指示や実行時の同一性を認定しない。

CLI 0.172.0-alpha.2 の codex app-server generate-json-schema 出力 v2/GetAccountTokenUsageResponse.json を確認。専用スレッドごとに認証済み応答をnative_usageで読取可能。nativeUsageUsdMicros欠測時は推定値で埋めない。単位はmicro-USD。契約枠や追加請求額とは別。recordにはHostが独立確認した追加請求ゼロの証拠が必要。アカウント残高の差分や自己申告は使用不可。実アカウント照会・外部上限強制・試行開始の機能はない。

## RRへの提案（main 3cf4ee0c、未実装）

1. s977043/river-review#3261 のHost監査を再利用。docs/adr/017-qa-evidence-intake.md と docs/development/qa-evidence-contract.md を正本とする。新規ランナー・DAT依存・必須CIを追加しない。#3262の2×2とはデータを分離。
2. Hostが既存JUnit変換と checkQaEvidence / evaluateQaEvidence の結果を読み取り、仮の独立JSON verification-observation.v1 に突合結果のみ保存。run/attempt、対象SHA、操作ID、AC、テスト集合・環境・共通入力のdigestで結合。照合元の真正性はHost責務。生ログ、絶対パス、請求ID、秘密、課題本文は出力禁止。
3. 同一実装の旧新テストで、到達・assertion・検出理由・変異IDの獲得/喪失・正常対照を分離。検出喪失はINVESTIGATE。計測欠測はその指標のみunknown。未到達・timeout・版違い・重複・自己検証・再開前の証跡は比較不能。QA_ARTIFACT_UNRESOLVEDを迂回しない。独立性unknownは維持。
4. 回帰は正常一致、等価変更、変異一括喪失、旧SHA、試行付替え、費用null対0、秘匿文字列、成果物解決不能を固定。観測ON/OFFで既存Beta JSON・終了コード・overallState・承認・副作用が同一であること。差が出れば観測停止。schemas/qa-evidence.schema.json と src/lib/qa-completion.mjs は変更しない。

比較は未開始。実行前に追加消費不可の契約設定・全役合算の停止・試行別確定費用・隔離を別smokeで確認すること。
