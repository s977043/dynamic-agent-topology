# Claude Code で初めての構成選択

[English](#english) · [README](../../README.md) · [Claude Code plugin docs](https://code.claude.com/docs/en/plugins/install)

まずは架空のタスクで、作業に必要な構成とその理由を確認します。構成選択に Python は不要です。AI の利用には契約に応じて料金がかかります。

## ターミナルで導入する

Claude Code と Git が使える環境で、配布元の [DAT](https://github.com/s977043/dynamic-agent-topology) を確認し、以下をシェルで実行します。初めて登録する場合の手順です。

```sh
claude plugin marketplace add s977043/dynamic-agent-topology
claude plugin install dat@dat-marketplace
```

## 選択を試す

Claude Code で新しいセッションを開き、次の文を送ります。

> dat-select で構成だけ選んでください。公開 README の誤字を1か所直す低リスクの作業です。複雑さも曖昧さも低く、差分は目視で確認できます。修正はまだ行わないでください。

[dat-select](../../skills/dat-select/SKILL.md) が構成、該当した分岐、不明な入力を示せば確認完了です。選択保留なら不足情報を補います。構成は自動適用されません。引き継ぎ用にリポジトリ外（例 `~/.dat/pending/`）に一時記録を作ることがあります。

認識されなければ `claude plugin --help` で対応コマンドを確認し、導入と同じユーザーで新しいセッションを開いてください。[サポート](../../SUPPORT.md)

次は自分のタスクに置き換えます。実際に作業を終えたら、必要に応じて [dat-observe](../../skills/dat-observe/SKILL.md) で記録します。

## 利用をやめる

次の2行目は、この配布元を使わなくなった場合だけ実行します。作業記録の扱いは別途確認してください。

```sh
claude plugin uninstall dat@dat-marketplace
claude plugin marketplace remove dat-marketplace
```

## English

[English README](../../README_en.md)

Try selecting a team for a fictional task. Selection requires no Python. Your usual AI usage charges may apply.

### Install in a terminal

You need Claude Code and Git. Review the [DAT source](https://github.com/s977043/dynamic-agent-topology) before adding the marketplace for the first time. Run these commands in your shell.

```sh
claude plugin marketplace add s977043/dynamic-agent-topology
claude plugin install dat@dat-marketplace
```

### Try selection

Start a new Claude Code session and send this request.

> Use dat-select to choose a team for a low-risk task with low complexity and low ambiguity. I need to fix one typo in a public README and can check the diff visually. Do not make the edit yet.

Look for the structure, matching rule and missing inputs in the [dat-select](../../skills/dat-select/SKILL.md) response. If selection is deferred, supply the missing information. The skill leaves runtime configuration unchanged. It may write a temporary handoff outside the repository, for example in `~/.dat/pending/`.

If the skill is missing, check `claude plugin --help` for supported commands and start a fresh session as the same user who installed it. [Get help](../../SUPPORT.md).

Next, substitute your own task. Once you finish real work, you can use [dat-observe](../../skills/dat-observe/SKILL.md) to record it.

### Uninstall

Run the second line only if you no longer use this marketplace. Review saved records separately.

```sh
claude plugin uninstall dat@dat-marketplace
claude plugin marketplace remove dat-marketplace
```
