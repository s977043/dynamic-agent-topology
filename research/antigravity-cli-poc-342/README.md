# Antigravity CLI 外部ハーネス連携：Offline候補PoC（#342）

**PROPOSED / OFFLINE ONLY / live NO-GO（G3未通過）**。正本は [#342](https://github.com/s977043/dynamic-agent-topology/issues/342)。正式Experiment・Runtime Adapter・DAT既定契約ではない。EXP-001・schema・必須CI・権限・`adapters/` の既存Manual Adapterを変更しない。実モデル起動は0件。

- 計画・G0/G1確認・公式仕様との照合・レビュー記録：[PLAN.md](PLAN.md)
- T0 Runtime比較（G4候補）の事前登録案：[protocol.json](protocol.json)
- G3 readiness（UNKNOWN解消チェックリスト、preflight計画、予算制御、Operator承認記録の形式）：[G3_READINESS.md](G3_READINESS.md)、`scripts/g3_readiness.py`、`approval.template.json`

## 構成

| パス | 役割 |
| --- | --- |
| `scripts/runner.py` | 1 task = 1 invocation の最小runner。固定argv（追加引数なし）・`shell=False`・使い捨てtmp workspace・env allowlist・timeout/cancel・process group停止・公式形式のNDJSON解析・terminal status判定・別processの独立oracle・台帳（起動前計上、cap、token cap、retry 0、in-flight検出、STOP永続化）・lock・秘密scan・許可外変更/保護入力/外部canaryの検出 |
| `tests/fake_agy.py` | 公式docsの `stream-json` 例（`{"event":…, <kind>:{…}}`）に合わせた **偽CLI**。実CLIの挙動の証拠ではない |
| `tests/test_offline.py` | Mockによる正常系・異常系94件（公式docsのサンプル行の解析を含む） |
| `tasks/t*/` | 公開合成fixture（初期コード・可視テスト・prompt） |
| `oracles/` | 採点用の隠しoracle。workspaceにコピーしない |

## 実行（Python 3.12・標準ライブラリのみ）

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/antigravity-cli-poc-342/tests/test_offline.py
PYTHONDONTWRITEBYTECODE=1 python3.12 research/antigravity-cli-poc-342/tests/test_g3_readiness.py
```

台帳は1行目のheaderで実験ID・cap・token capを固定する（CLIは `--experiment-id` 必須）。

CIへは配線しない（`spec-lint.yml` の変更は規則変更PRになるため）。このバージョンはlive起動を持たない。`execute()` は `runtimeKind=mock` と呼出側が列挙したfakeだけを受け付け、CLI入口は `tests/fake_agy_success.py`（runnerと同じinterpreterで起動）と同梱task/oracle以外を `STOP` で拒否する。異常が1つでもあれば成果物コードを採点しない（oracle=`not_run`）。live対応は G3 承認後に別PRで、承認・実行構成・実験単位の台帳を束ねて追加する。

終了コード：0=PASS、1=FAIL、4=INCONCLUSIVE、3=STOP（以降の起動を台帳が拒否）、2=入力エラー。

**脅威モデル**：この PoC は、runner を動かす OS ユーザー自身による改ざん（台帳・保存先・fixture・oracle・runner 本体の書換え、同じ process 内からの内部 API 呼出し）への耐性を持たない。検出するのは、起動した CLI（モデル）による不正な操作と、記録・入力の偶発的な不整合である。同じユーザーの改ざんへの耐性は現行の G3 チェックリスト（R14〜R16 は認証情報・採点環境・実効設定の分離）では担保しない。live の条件にする場合は、CLI と台帳・入力・採点基盤の書込み権限の分離を G3 の要件として別途追加する。

**STOP と入力固定の範囲**：STOP は `--run-root` ごとの台帳にだけ効く（別の run-root では新しい台帳になる。live では承認記録の `ledger.path` に固定する）。予約前に拒否した入力（形式違反、同梱外の task・binary、凍結hashの不一致）は台帳に記録されない。CLI が固定するのは同梱の task・fixture・oracle の組と、内容hashで固定した同梱 fake（`TRUSTED_CLI_FAKES`）だけで、`promptFile`・`allowedChanges`・`protected` は spec で変えられ、`expectedHashes` は省略できる。固定 argv は入力の固定とは別である。採点基盤の異常（oracle の timeout・異常終了・子プロセスの残存）は STOP として記録する。

## Mockで言えること・言えないこと

Mock PASSは「runnerが既知の異常を成功と区別して記録・停止する」ことだけを示す。実CLIの出力形式・権限拒否の出方・sandboxの実効範囲・usageの正確さ・追加課金が起きないことは**未検証**（G3のlive preflightで確認する）。

既知の限界：`setsid` 等でprocess groupを抜けた子は検出できない。秘密scanは既知パターンのみ。canaryはworkspace隣の1ディレクトリだけで、任意パスへの書込みや読取りは検出しない。oracleは成果物を別processで実行し、nonce付き結果行を要求するが、同一ユーザー権限で動くため、悪意あるコードがnonceを盗む・ファイルやネットワークに触れることは防げない。liveでは認証情報を持たない使い捨て環境で採点する。
