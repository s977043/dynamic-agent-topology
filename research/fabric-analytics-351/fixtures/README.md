# synthetic fixture（実測と分離）

**これは測定値ではない。** 実測の集計・snapshot・テーブルに混ぜない。

- すべての run に `SYN-` 接頭辞の `runId` / `experiment`（`SYN-AEA-t0-vs-t1`）と、`notes` の `SYNTHETIC FIXTURE` 表記を付ける。テストが全件を検査する。
- `fixtures/` は許可リストのどの source にも該当しない（`DENY_UNCLASSIFIED`）。実データの取り込み経路から読まれない。
- 環境ラベルは `syn-runtime` / `syn-model` で、実在の Runtime・Model と取り違えない。
- 取り込み時は `run_kind = synthetic`、`snapshot_id` は `snap-syn-` 始まりで、別テーブルまたは別 Workspace に置く。

| ケース | 目的 |
| --- | --- |
| `ok-pair` | 正常系（すべて拒否する実装を弾く） |
| `missing-one-side` | 片側欠測 |
| `duplicate-condition` | 同一 block に同 condition が 2 件 |
| `control-mismatch` | Runtime / Model / Effort 不一致、Effort 欠落 |
| `unknown-environment` | 未登録の環境（正本は通し、分析側が拒否） |
| `na-null-missing-zero` | 欠落・null・N/A・観測された 0 の区別 |
| `zero-denominator` | 観測された 0 が分母になる比 |

`allowlist-violations.json` は送信禁止側の負例（path 19 件・record 17 件）。実在の秘密や session ID は使わず、規則を発火させる形だけの値を使う。各ケースの `expect.json` が期待値（正本の出力の断言と、分析側の判断）。
