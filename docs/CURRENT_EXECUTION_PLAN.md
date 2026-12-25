# 残タスクの実行計画

> **As-of checkpoint: 2026-12-25T04:34Z UTC（GitHub read-only再確認）。** これは実行許可・採用・Run acceptance・Merge承認そのものではありません。main / PR head / 必須CI / 独立レビュー / Human判断を作業ごとに再取得します。古いcheckpointはGit履歴を参照してください。

## 確認済みの到達点

- Repository: [s977043/dynamic-agent-topology](https://github.com/s977043/dynamic-agent-topology)。基準mainは `b41d7078e68100efd685b7f24c49a7faaddd5310`（#473まで統合、spec-lint / CodeQL / Scorecard成功）。Open [Issue](https://github.com/s977043/dynamic-agent-topology/issues) **39**、Open [PR](https://github.com/s977043/dynamic-agent-topology/pulls) **26**（draft 24、Human merge待ちの規則変更PR #437・#448。本計画PRの作成前）。件数はcheckpointであり、本計画PRや他者の更新で変動します。
- 最新releaseは**v0.8.0**（2026-12-08T16:18:07Z公開、#359、release commit `d693b98`）。公開タグを移動しません。[CHANGELOG](../CHANGELOG.md)のUnreleasedに未公開の変更があります。
- EXP-001 [#15](https://github.com/s977043/dynamic-agent-topology/issues/15)はcompleted/closed、Pilot限定 **Keep T0**。[Freeze](../experiments/EXP-001-t0-vs-t1/pilot/FREEZE.md) completed revision3、33 original blobsを保持。過去Runの再実行・再prepare・Frozen変更の許可ではありません。
- 前回のcheckpoint（2026-11-13、#329）以降のmerge済みPRはGit履歴を参照してください。主な内容はv0.8.0公開、合成データの比較（#93・#370ほか）、研究の準備（#342・#351ほか）、初回利用者向けdocsの整備です。#223はclose済みです。
- 研究ノートは未採用候補で、[source台帳](../knowledge/sources.yaml)に採用項目があるのは先頭の4 sourceだけです（ほかは`adopted: []`）。canaryや合成fixtureのPASSは構成の効果証拠ではありません。

## #244 スクリーニング起動前の状態

- [実containerのリハーサル](https://github.com/s977043/dynamic-agent-topology/issues/244#issuecomment-6712281649)（2026-11-07、main `0db01af`、Agent記録）は**本物のCodexを起動していません**。回収時間は1.04GBまでの合成traceで測定し（19.1秒、上限30秒）、不具合候補4件のうち1〜3は#309で修正済み、4（回収の30秒上限がhost側の展開に効かない）は未対応です。
- [Operatorの回答](https://github.com/s977043/dynamic-agent-topology/issues/244#issuecomment-7616633459)（2026-12-11）: D1（#307の規則5件）y、D2（第2版§5.1b）は案Aから**案B**（超過の可能性と処置の判断）へ変更、D3（Codex 0.160.1 Linuxバイナリ）y、D4（gpt-6.1-sol / high）提供を確認。
- [起動前の確認](https://github.com/s977043/dynamic-agent-topology/issues/244#issuecomment-7674473985)（2026-12-13、Agent、model・container起動なし）: 再利用15 Runの`codexExitCode`は0、dry-run完走、npm公開値との照合が一致。
- **未確認**: npmの署名とprovenance、実containerでのkillと回収、本物のCodexのtrace。上記以降、スクリーニングの起動・結果の記録はありません。起動はOperatorが行い、最初のRunでSIMULATEDの項目と実際のtraceの大きさを確かめます。

## 次の実行順序

merge済みの作業は再計上しません。

| 順位 | 対象 | 次の具体的な作業・成果物 | 完了・停止条件 |
|---|---|---|---|
| P0 | #244 | Operatorがスクリーニングを起動し、結果を記録する | Agentは起動・判断を代行しない。停止条件は事前登録と回答済みの案Bに従う。評価予算は選定後の見積もりで再承認 |
| P0 | #437 / #448 | Humanがmerge可否を判断（独立レビュー必須指摘0の記録あり、mainよりBEHIND）。#437は実機のAntigravityでの確認が未実施で、Humanの確認が要る | 更新後のheadでCIを再確認。merge はHuman |
| P1 | #244 host側の展開時間 | 本番の最初のRunでtraceの大きさを確かめる | 上限を入れるかは実測後に判断。それまで[runbook](hard-task/CALIBRATION_RUNBOOK.md)は処理全体の時間を保証しない |
| P1 | #248 / #302 / #287 | Operatorの確認・実測（下表） | model起動はOperator。条件が揃うまで実行しない |
| P1 | #321 / #349 | 記録を使った判定・再測定（下表） | 未計測を計測済みにしない。判定規則の変更と公開を混同しない |
| P2 | その他のopen Issueとdraft PR | 下表の条件に沿ってレビュー・事前登録を進める | 前提未達はUNKNOWN/DEFER。設定を推測でPASSにしない |

## Open Issueの残タスクと再開条件

「記録」はdraft PRの本文・コメントの記述で、未mergeです。内容・CI・レビューは本checkpointでは検証していません。Issue本文の「P0」などはIssue内の優先度です。

| Issue | 現在の証拠 | 残る判断・実行条件 |
|---|---|---|
| #31 公開設定 | security関連6設定の有効を2026-12-25にAPI読み取りで確認（#470の記録） | closeはHuman判断 |
| #88 モデル昇格 | 再現可能なbaseline failureが未取得 | EXP-001全成功を回復効果の母集団にしない |
| #93 compound strategy | 合成比較#413〜#419・#421・#422 merge、draft #420/#424/#425 | 母集団・予算・事前登録。Human同意はEXP-002→EXP-003の順序だけ |
| #159 開発ハーネス | ActionsのPR作成許可は未確認。[allowlist](AGENT_HARNESS.md)観察は2/5（#315・#316） | 管理者確認。規則・Guard変更のmergeはHuman。#313は5本mergeか2026-12-31まで観察し、検査の弱化を理由にしたHumanの差し戻しが1本でもあれば戻す（判定はHuman）。差し戻しの有無は未確認（以後、対象2ファイルを変えるcommitはない） |
| #220 モデル役割分担 | 事前登録とキット（#249、#254ほか）merge。資格情報は案D（Operator承認） | 実効permission・認証・課金境界は未実測。FAIL/NOT_TESTEDが残る間model起動なし |
| #244 難Task T0/T1 | 上記の起動前状態 | Operatorの起動 |
| #248 Subagent folding | 合成oracle #288、比較計画#412 merge。実モデルはNOT_TESTED | 実機read-only確認、事前登録・独立oracle・費用・Operator条件を満たしてから実行 |
| #268 DAT vNext RFC | RFC・P0 Journey・#276/#277対応がmerge済み | 分岐順の変更（breaking）は仮説H-A2の検証後 |
| #287 Human Attention | 計測パケット#290 merge。人間のpaired taskは0件（INCONCLUSIVE） | Operatorの実測 |
| #295 Auctopus | 研究ノート#296/#298、draft #426 | 独立レビュー。実Oracle・T0/T1比較・有料実行は未実施 |
| #302 Mac T0/T1 | 非model確認でNO-GO for live。relayテストは再実行20/20成功（初回の失敗の原因は未特定） | UNKNOWNの解消とOperator判断 |
| #321 rework出どころ | v0.7.0で公開。v1alpha2の記録は2026-12-08開始（#349の記録） | H-srcの判定は未記録。判定までopen |
| #339 さくらAI Verifier | Offline準備#340/#341 merge。G3はNO-GO | 問い合わせの回答は未確認。本人の範囲・予算・期限の承認 |
| #342 Antigravity CLI | Offline準備#344〜#346 merge。G3はNO-GO | OperatorのO項目確認 |
| #347 Adaptive Routing | 合成shadow比較#414〜#416・#418・#419 merge、draft #420。各PRの記録は採用保留など | 事前登録・閾値案などIssueの受入条件（充足は未確認） |
| #349 記録品質 | #350・#352・#358 merge、v0.8.0公開 | 仮説（導入後2週間でunknown 5%未満）の測定結果は未記録 |
| #351 Fabric PoC | PR-A〜D merge、Zenn記事公開 | Issueのcloseと本文更新は未実施 |
| #370 レビュー入力経路 | #383 merge、draft #384 | 人間原本は0件、B3未評価。実モデル起動は未承認 |
| #387 停止報告 | #389 merge | 受入条件の充足確認（未確認） |
| #390 判読負担 | replay接続#393 merge | 受入条件の充足確認（未確認） |
| #391 証跡の照合契約 | #392・#456 merge、draft #455/#464 | ブラウザ再生試験は未確認 |
| #395 仮想評価の選抜 | 参照PRなし | 合成PoC |
| #396 指示3群比較 | draft #397に合成検査・独立QAの記録。実測24件は開始前 | 隔離・外部計測・採点条件を固定してから予備を再実施 |
| #401 Actions例の注意書き | draft #410に検証の記録 | 独立レビュー |
| #407 変異検出のペア集計 | #408・#409 merge、draft #427/#467 | 受入条件の充足確認（未確認） |
| #428 NOCA/Nemotron | 事前登録案#429 merge | 実行はHOLD（安全条件・独立照合が前提） |
| #431 Knowledge Graph | draft #432に48試行と独立採点の記録 | 独立レビューと採否判断（総合保留）。再実行しない |
| #433 Daybreak Blue | 参照PRなし | 事前登録（未実行） |
| #434 DemoLab 3群 | draft #435に事前登録案と予備確認の記録。本試行0/24 | Operatorが環境・予算・採点者などを固定し、改訂を事前登録して新規課題で再予備確認 |
| #436 挙動照合 | draft #442。合成例のみで改善効果は未判定 | 承認参照とhost観測による比較設計 |
| #438 react-tla | draft #439に48試行と独立QA、#441に別の校正の記録 | 独立レビューと採否判断。再実行しない |
| #440 重要度別レビュー | 参照PRなし | 固定条件と人間実測の調整 |
| #444 PBT/形式検証 | draft #450に合成比較と独立QAの記録 | 独立レビューと採否判断（採用保留）。再実行しない |
| #453 Docs MCP×Skills | 参照PRなし | 実行前の凍結と合成ドライラン |
| #454 自己検証×独立QA | draft #455に合成12課題・4群と盲検採点の記録 | 独立レビューと採否判断（採用保留）。再実行しない |
| #457 安全条件の置換 | #458 merge、draft #459に独立QAの記録 | 最新mainでの必須CIとmerge判断。HOLDと承認境界は維持 |
| #460 ローカルCI計測 | DAT分の現行計測の記録（checkpoint後の追記: #472は2026-12-25にmerge） | 他リポジトリの計測、同一入力の比較と負例 |
| #461 OFS参照分離 | draft #465に合成12件・4条件と独立QA・匿名採点の記録 | 独立レビューと採否判断（HOLD）。再実行しない |
| #466 テスト設計×レビュー | draft #467に4群比較、独立QA・独立レビューの記録 | 採否判断（HOLD）。小標本から採用しない。再実行しない |

## 変更ごとの3ループ

1. **検証→レビュー→修正→再レビュー:** 原Issue・一次資料・full diffを照合し、Source claim / DAT Evidence / Judgment、未知、最小変更因子を確認する。
2. **検証→レビュー→修正→再レビュー:** 最新mainへの通常同期、共有台帳の保全、正負検証、33 original blobs、Human-owned境界を確認する。
3. **検証→レビュー→修正→再レビュー:** 最終head・本文・CI・未解決指摘を一致させ、別セッション独立Reviewerが判断する。変更があれば影響を再検証する。

回数自体や作者の自己レビューを独立承認にしません。差分を作成したセッションは自己承認せず、別セッションへ原本・exact head・関連Issue・検証ログを渡します。[Harness](AGENT_HARNESS.md)に従い、通常PRのみ必要CI成功・独立レビュー必須指摘0・Ruleset順守後にmerge。AGENTS/CLAUDE/.claude/.codex/Harness規則等の変更のmerge、Freeze、force push、削除はHuman専権を維持します。Releaseの公開にはバージョンごとにHumanのyが必要で、その承認とHOTL条件のもとで、release PRのmerge・新しいtagの作成・Releaseの公開・公開後の検証はAgentが行えます（[AGENTS.md](../AGENTS.md)、[RELEASE_READINESS](RELEASE_READINESS.md)）。既存tagの移動・削除、Releaseの削除、breaking changeやFeature Freezeに関わる公開はHuman-onlyです。

## 終了・保留

可能な差分・検証・レビュー・通常PR統合を完了し、残る条件は上表のOwnerと再開条件に結び付けます。Issue件数0を目的に未実測研究を完了化せず、効果なし・条件不成立はINCONCLUSIVE/DEFER/REJECTを認めます。モデル利用・追加費用・権限・Human判断をAIが自己生成しません。
