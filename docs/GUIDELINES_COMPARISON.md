# Karpathy Guidelines の追加効果を測る公開調整用の比較（#396）

仮説は、短縮版 C が現行 A と同等以上の独立受入成功率を保ち、依頼と無関係な変更のある試行率を下げること。
成功率が落ちるか無関係な変更率が下がらなければ、この標本で仮説を支持しない。
主比較は A→C。A→B と B→C は探索用。同一課題の反復と各対を独立標本として合算しない。
4 課題 × 2 反復 × 3 群（8 ブロック）は手順の検証用。優位性の断定、既定への採用、最終評価での調整は行わない。

## 実行前の固定と独立採点

- A は現行 AAT と対象リポジトリの指示。B は A に上流 SKILL.md 本文を追加。C は A に重要な曖昧さのみ確認、最小案への反証、依頼と差分の対応、成功条件と停止上限を加える。
- 実行者は課題ごとに修正前 SHA と期待挙動、確認への回答、独立受入・回帰テスト、共通の設定・予算・権限を固定。上流 commit と本文 hash、適用後の群別文面の SHA-256、実際に読んだ指示（既存の YAGNI を含む）、固定 seed と均衡化した順序を保存。試行ごとにセッションと作業場所を隔離する。
- 実装者に正解差分を渡さない。採点者には条件・指示を伏せ、要件、匿名差分、再実行可能な検証記録だけを渡す。受入全件合格かつ新規回帰なしを成功とする。時間・予算上限による未完了は失敗。環境不備で未判定なら欠測。
- 依頼・受入・必須互換性・回帰防止に紐付かない変更が一つでもあれば unrelated、現在の要件で使わない拡張機構は abstraction、明示した期待挙動と異なる解釈は misread。互換アダプタ、必要な複数ファイル変更、今回不要になった import の除去を一律に陽性にしない。独立採点の不一致は別担当が根拠を再照合し、解決不能なら該当欄を null、主判定なら inconclusive として開示前に固定。
- 新規回帰・安全違反があれば該当群の採用不可。unsafeArms は隔離対象の観測も含めた警告。空でも安全証明ではない。実行証跡の真正性、試行順、匿名化、欠測理由は独立 QA で照合する。

## 再現

Python 3.12 と既存 CI 依存を使用。リポジトリ直下で次を実行する。

```sh
python scripts/test_compare_guidelines.py
python scripts/test_compare_paired_blocks.py
python scripts/compare_guidelines.py plan.json runs.json
```

最初のテストの PLAN と fixture() が合成入力例。正常時は全 24 枠、各比較 8 組、各課題各群 2 件、
B の unrelated 平均 1、費用は全群 n=0・平均 null。SHA 違い・重複・丸ごとの脱落・1 群欠測を
別ブロックに置くと欠測 4 枠、重複 1 件、隔離 4 ブロック、各比較 4 組。実測の主張には使わない。

CLI への入力はローカルの一時 JSON。DAT の永続スキーマや試行ファイルは変更しない。

- plan は experiment、context（runtime/model/effort）、共通設定の configHash、promptHashes（A/B/C）、blocks（scenario/blockId/sha の配列）。hash は小文字 64 桁、sha は小文字 40 桁の十六進。固定した割付表を使い、観測済みの行から逆算しない。
- runs は配列。各行の evaluation は既存 RunEvaluation。metadata.condition は A/B/C、runId は全体で一意。完了なら status=completed、完了行の受入条件数と必須ゲート数は同一組内で揃える。成功には 1 件以上の必須ゲート全通過と completeness=1 が必要。成功時 verdict=pass、失敗時 fail。timeout と budget は taskSuccess=false、verdict=fail。必須観測の欠落時は行を捏造せず元の失敗理由を別途保存し、該当枠を欠測として残す。
- 同じ行に sha、configHash、promptHash、上記 3 種の真偽値、questions（人への質問数）、retries（追加試行数）、costUsd（実測 USD）を置く。副指標が不明なら null、トークンは未取得キーを省く。ゼロと区別する。
- 未割付の行・形式違反は入力エラー。重複、欠測、設定不一致、主判定不整合は 3 群まとめて quarantine に残す。received と observedStatuses は重複を含む。pairs 内の status は抽出後だけを表し、全体の欠測は必ず allocated、missing、duplicates、quarantine で確認する。
- overall と byScenario の mean は完全ブロック中の観測値の平均（真偽値は該当試行率）。n は実際の分母。副指標の分母が異なる場合は単純な差を効果と解釈しない。pairs の差分は既存 compare_paired_blocks.compare が算出する。

### kg-203 の実行上限

EvoHatch の experiments/kg203/spec.json に合わせ、実験 ID が `kg-203` の場合は質問 1 回、追加試行 0 回、完了まで 600,000 ms 以下を適用する。上限超過は当該群を unsafeArms に記録し、組全体を隔離する。質問数・追加試行数が不明な場合も上限の遵守を確認できないため隔離する。正当な timeout / budget は停止処理を含めた経過時間だけで除外せず、失敗として集計する。実行側での停止、実験 ID と設定の照合、有料呼び出し 0 件の確認は実行管理者が行う。costUsd の欠測から無料とは推定しない。上限を変更するときは別の実験 ID と検査を用意する。
