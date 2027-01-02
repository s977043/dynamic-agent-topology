# 最初のタスク / First task

[Quick Demo](../quick-demo/README.md) の最初の選択例を、自分の開発で使う依頼に置き換えてみましょう。

## 日本語

[Claude Code の導入手順](../../docs/guides/claude-code.md) または [Codex の導入手順](../../docs/guides/codex.md) に従って DAT を入れ、次の依頼を送ります。これは構成選択の練習です。Skill は記録用の一時ファイルをリポジトリ外に作ることがあります。

> dat-select で構成だけを選んでください。README の見出し1か所の「Instalation」を「Installation」に直し、差分がその1語だけか確認するタスクです。複雑さも曖昧さも低いです。編集はまだ行わないでください。

期待する判断の例（実行ログではありません）

```text
構成: T0-single-agent
該当した分岐: complexity=low, ambiguity=low
```

[R0](../../policies/routing/R0_dynamic.yaml) の最初の条件に一致します。構成は自動適用されません。次は依頼を実際のタスクに替え、複雑さや曖昧さも見直してください。選択保留なら不足情報を補います。実際に作業した後で「dat-observe で記録して」と依頼できます。

## English

Install DAT using the [Claude Code setup guide](../../docs/guides/claude-code.md#english) or the [Codex setup guide](../../docs/guides/codex.md#english). Try this prompt to practice choosing a team. The skill may write a temporary handoff file outside the repository.

> Use dat-select to choose a configuration only. The task is to correct “Instalation” to “Installation” in one README heading and check that only that word changed. Complexity and ambiguity are both low. Do not edit anything yet.

Illustrative decision excerpt, not a recorded run:

```text
Topology: T0-single-agent
Matching rule: complexity=low, ambiguity=low
```

This matches the first [R0 rule](../../policies/routing/R0_dynamic.yaml). DAT does not apply the configuration automatically. Replace the example with a real task and reassess its complexity and ambiguity. If selection is deferred, supply the missing information. After doing the work, ask “Use dat-observe to record this task.”

[選択手順 / Selection](../../skills/dat-select/SKILL.md) · [記録手順 / Observation](../../skills/dat-observe/SKILL.md)
