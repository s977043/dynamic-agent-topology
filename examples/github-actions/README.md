# DAT の検証ワークフロー / DAT validation workflow

[dat-validate.yml](dat-validate.yml) は設定例です。`REPLACE_WITH_PINNED_DAT_REF` のままでは実行できません。

1. プロジェクトの `.dat/dat.lock.yaml` で DAT のコミット SHA またはタグを `spec.dat.revision` に指定し、リビジョンを固定します。
2. ワークフローの `Checkout DAT` で `ref` のプレースホルダーを同じ値に置き換えます。これで、ロックファイルに記録した版の DAT を使って検証できます。

`--require-pinned` を付けると、`pinMode: floating` は警告ではなくエラーになります。

## English

Before using [dat-validate.yml](dat-validate.yml), pin DAT to a commit SHA or tag in your project’s `.dat/dat.lock.yaml`. Replace `REPLACE_WITH_PINNED_DAT_REF` in the `Checkout DAT` step with that same `spec.dat.revision` value. The placeholder cannot be used as a revision.

Matching the two values ensures CI checks out the version your project records. With `--require-pinned`, validation fails if the lock uses `pinMode: floating`.
