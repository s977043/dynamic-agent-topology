# よくある質問とトラブルシューティング

[English](#english) · [README](../README.md)

## どこから試せますか？

- **結果を見たい** — [Quick Demo](../README.md#demo) は公開記録を再集計します。README の例は macOS / Linux と Python 3.12 を使います。セットアップ後はオフラインで実行でき、API キーもモデル起動も不要です。
- **構成を選びたい** — [最初のタスク](../examples/first-task/README.md) で `dat-select` を試せます。選択に Python は不要です。AI 利用には契約に応じて料金がかかります。構成の適用やエージェントの起動は利用者が判断します。
- **結果を残したい** — 作業後に [dat-observe](../skills/dat-observe/SKILL.md) を使います。保存には Python 3、PyYAML、jsonschema、DAT の CLI、コマンド実行と書き込みの許可が必要です。

### T0 をいつも選べばよいですか？

今回の3課題では単独（T0）と独立検証役を加えた構成（T1）がともに全件成功し、T1 の平均トークン消費は T0 の約2.21倍でした。[この判断](../experiments/EXP-001-t0-vs-t1/DECISION.md) は今回の実行条件に限ります。別のタスクでは検証役が追加で防げる失敗とコストを比較してください。

### 何が保存されますか？

[dat-select](../skills/dat-select/SKILL.md) はリポジトリ外に引き継ぎ用の一時ファイルを作ることがあります。作業記録は別に管理し、既定の保存先は `~/.dat/observations` です。保存前に、利用者が全項目を確認し、秘密値・非公開コード・会話本文・個人環境のパスを除いてください。AI に渡す内容は利用環境のデータ取扱条件も確認してください。

## 困ったときは

### デモが動かない

1. **Python が見つからない** — `python3.12 --version` が 3.12 系を示すか確認します。見つからない場合は Python 3.12 を用意し、ターミナルを開き直します。
2. **依存の導入失敗・No module named yaml** — クローンした DAT のルートで、同じシェルから README の `demo_env=` の行以降を順に実行します。pip が失敗したら接続と仮想環境の作成結果を確認し、導入成功後にデモへ進みます。
3. **Quick Demo failed** — `incomplete token counts` は集計に必要な値の欠測です。値を補わず、新しいディレクトリにクローンした未変更の一式で再確認します。成功時は [出力例](../examples/quick-demo/README.md) の18件と16件の集計が表示されます。

### Skill が見つからない・選択保留になる

導入したユーザーで新しいセッションを開き、[Claude Code](guides/claude-code.md) または [Codex](guides/codex.md) の例を試します。「選択保留」が返った場合は Skill が応答しています。不足している入力を確認し、分かる範囲で補ってください。

### 記録が見つからない

表示だけで終わっていないか、保存時の検証結果と権限を確認します。保存と集計で `--store` や `DAT_OBSERVATION_STORE` が同じ場所を指すかも確認します。

解決しない場合は [サポート](../SUPPORT.md) へ。公開するのは環境の種類、バージョン、失敗した工程と匿名化した症状に絞り、脆弱性は [非公開で報告](../SECURITY.md) してください。

## English

[English README](../README_en.md)

### Where should I start?

- **See the results.** [Quick Demo](../README_en.md#demo) recomputes published records. The example uses Python 3.12 on macOS or Linux. After setup it runs offline without an API key or a model call.
- **Choose a team.** Try `dat-select` with [First Task](../examples/first-task/README.md#english). Selection requires no Python. Your AI provider may charge for usage. You decide whether to apply the recommendation and launch agents.
- **Record actual work.** Use [dat-observe](../skills/dat-observe/SKILL.md) after the task. Saving requires Python 3, PyYAML, jsonschema, the DAT CLI and permission to run commands and write files.

### Should I always choose T0?

The single agent (T0) and the team with an independent verifier (T1) both passed every run across three scenarios. T1 used about 2.21 times as many tokens on average. [The decision](../experiments/EXP-001-t0-vs-t1/DECISION.md) applies only to those conditions. For another task, weigh the failures a verifier could prevent against the extra cost.

### What gets saved?

[dat-select](../skills/dat-select/SKILL.md) may create a temporary handoff file outside your repository. Work records are separate and default to `~/.dat/observations`. Before saving, check every field for secrets, private code, conversation text and personal paths and remove them. Check your AI provider's data policy before sharing inputs.

### Troubleshooting

1. **Python missing.** Run `python3.12 --version`. If unavailable, install Python 3.12 and reopen the terminal.
2. **Dependency installation failed or No module named yaml.** From the cloned DAT root, repeat the README steps starting at `demo_env=` in one shell. If pip fails, check connectivity and virtual environment creation. Continue once installation succeeds.
3. **Quick Demo failed.** For `incomplete token counts`, leave missing values untouched and retry with a fresh clone in a new directory. Compare the two summaries (18 and 16 runs) with the [sample output](../examples/quick-demo/README.md).
4. **Skill missing or selection deferred.** Open a new session as the user who installed the plugin. Try the [Claude Code](guides/claude-code.md#english) or [Codex](guides/codex.md#english) example. A deferred selection means the skill responded. Supply any missing inputs you can verify.
5. **Record missing.** Check whether the skill only displayed the record. Check validation and permissions, then compare the store used for saving and summarizing, including `--store` and `DAT_OBSERVATION_STORE`.

Still stuck? See [Support](../SUPPORT.md). Share only environment type, versions, the failing step and a sanitized description. [Report vulnerabilities privately](../SECURITY.md).
