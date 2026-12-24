# Brownfield reference project

このディレクトリは、別リポジトリへDATを導入するための最小Reference Exampleです。

```text
.dat/
├── project.yaml
├── evidence.yaml
├── policy.yaml
├── runtimes.yaml
└── dat.lock.yaml
```

現在のexampleは `A3-recommend` を想定しています。

`runtimes.yaml` のRuntime設定ファイルは説明用のため、実ファイルが存在しない場合validatorはwarningを出します。外部Projectでは実際の設定ファイルへ置き換えてください。

`dat.lock.yaml` はexampleの追従性を優先して `floating` ですが、実ProjectのCIではcommit SHAまたはtagへのpinを推奨します。

## English

This directory is a minimal reference example for introducing DAT into an existing repository.

- The example is configured for the `A3-recommend` rollout stage in `.dat/policy.yaml`.
- The runtime configuration paths in `.dat/runtimes.yaml` are illustrative. At this stage,
  the validator warns if those files do not exist. Replace them with your own project's
  actual runtime configuration paths.
- The example uses `pinMode: floating` in `.dat/dat.lock.yaml` to follow DAT updates.
  For reproducible CI in a real project, pin the DAT revision to a commit SHA or tag instead.
