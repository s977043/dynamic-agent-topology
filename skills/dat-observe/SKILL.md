---
name: dat-observe
description: 1 回の作業単位（ウェーブ）の完了時に、実際の構成と結果を DAT の RunObservation として 1 件記録する。保存済み記録の集計（sum）もする。「ウェーブを記録して」「DAT の記録」「dat-observe」「記録を集計して」で使う。
---

# dat-observe

ウェーブ完了時（完了・中断・失敗のいずれでも）、会話や作業台帳が消える前に 1 件記録する。集計を頼まれたら「集計」だけを行う。

## 正本

項目・型・判定規則・秘匿規則はここに写さない。次を読む（パスはこの SKILL.md からの相対パス）。

- 設計: [docs/RUN_OBSERVATION_DESIGN.md](../../docs/RUN_OBSERVATION_DESIGN.md)（§5 項目と `topologyEquivalent` の判定、§6 秘匿）
- schema: [schemas/run-observation.schema.json](../../schemas/run-observation.schema.json)
- 値の取り方: [adapters/claude-code/RUN_OBSERVATION.md](../../adapters/claude-code/RUN_OBSERVATION.md)、[adapters/codex/RUN_OBSERVATION.md](../../adapters/codex/RUN_OBSERVATION.md)
- 記録例: [adapters/claude-code/examples/run-observation.yaml](../../adapters/claude-code/examples/run-observation.yaml)

## 記録

1. **値を集める**: このセッションで実際に行った委託・レビュー・手戻り・人の確認、PR の状態など、確認できる情報源だけを使う。
2. **YAML を書く**: 記録例の形で、作業中のリポジトリの外（一時ディレクトリ）に書く。
   - 記録例は `apiVersion: dat/v1alpha2`。同じ store を読むすべての読取側（`sum` を実行する環境など）を新版に上げるまでは、`apiVersion: dat/v1alpha1` で書き、`rework.sources` を入れない（旧版は `dat/v1alpha2` の記録を拒否する）。条件と手順は設計 [§5.5.9](../../docs/RUN_OBSERVATION_DESIGN.md#559-互換性移行公開) の移行手順に従う
   - 分からない値、レビューや手戻りがなかったときの書き方は設計 [§5.3](../../docs/RUN_OBSERVATION_DESIGN.md#53-unknown-と-0-の区別) で確かめてから書く
   - `metadata.project` は作業中のリポジトリのディレクトリ名（worktree なら親リポジトリ名。導入先に `.dat/project.yaml` があればその `metadata.name`）。private なら仮名（例: `project-a`）
   - `metadata.datVersion` は記録時に参照した DAT 仕様（リポジトリ）の版で、プラグインのルートにある `CITATION.cff` の `version`（導入先に `.dat/dat.lock.yaml` があればその版）。plugin manifest の `version`（プラグインの版）とは別の契約なので使わない
   - `topologyEquivalent` と `topologyBasis`（`independentReview` を含む）は設計 [§5.2](../../docs/RUN_OBSERVATION_DESIGN.md#52-topologyequivalent-の判定基準) に従って決める
   - `verification` が `yes` 以外のときの `verifierKind` の扱いは設計 §5.4 を読む（検証なしの形は [adapters/codex/examples/run-observation.yaml](../../adapters/codex/examples/run-observation.yaml)）
   - `taskDifficulty` は構成を選ぶ前に控えておく。`dat-select` の出力の `引き継ぎ:` に書かれたパスのファイルがあれば、その `startedAt` と `taskDifficulty` をそのまま使い、結果を見て書き換えない。今回のウェーブのものと特定できないファイル（別のウェーブや並行セッションのもの）は使わない。引き継ぎファイルも、構成を選ぶ前に控えた値もなければ、`taskDifficulty` は後から付けずに省く。任意項目の扱いは [docs/OBSERVATION_MEASUREMENT.md §7](../../docs/OBSERVATION_MEASUREMENT.md#7-任意項目)、値は schema に従う
   - 中断したウェーブ（`outcome: interrupted`）では、同 §7 に沿って `interruptionKind` を書く
   - 手戻りの出どころ別の回数（`rework.sources`）と `apiVersion`・`rework.triggers` との関係は設計 [§5.5](../../docs/RUN_OBSERVATION_DESIGN.md#55-reworksources出どころ別の回数321) を読む
   - `model[].effort` と `usage`（`totalTokens`・`costUsd`）は確認できた値だけ書き、分からなければ `unknown`
   - `reviews[]` の項目は設計 [§5.1](../../docs/RUN_OBSERVATION_DESIGN.md#51-項目)、`decision` の値は [docs/OBSERVATION_MEASUREMENT.md §6](../../docs/OBSERVATION_MEASUREMENT.md#6-集計時の正規化) の正規値に従う
   - `startedAt` / `endedAt` はウェーブの開始・終了時に控えておく。期間の集計は `endedAt` で行う（[docs/OBSERVATION_MEASUREMENT.md](../../docs/OBSERVATION_MEASUREMENT.md)）。`save` は `endedAt: unknown` を既定で拒否する
3. **秘匿を確かめる**（保存前の必須条件。全文字列値が対象）: エージェント自身が全文字列値を読み、次を含まないことを確かめる。CLI の `OK` はこの確認の代わりにならない（validator が見るのは長さ・絶対パス・既知のトークン形式だけ）。秘密情報・トークン、private source、プロンプトや会話の本文、レビュー本文、個人環境の絶対パスを含めない。private な PR・ブランチ・リポジトリ名・個人名は仮名にする。`outcomeReason` は改行なしの 1 行。
4. **保存先**: リポジトリの外の 1 か所。`--store` か環境変数 `DAT_OBSERVATION_STORE` で指定し、指定がなければ `~/.dat/observations` を案内する。
5. **検証して保存する**: 保存には Python 3・`jsonschema`・`pyyaml` と DAT の CLI が必須で、ファイル書き込みとコマンド実行の許可が要る。手順 3 の確認を終えてから実行する。validator を通った記録だけを保存する。`NG` なら直して再実行し、`OK` と一緒に出る `unknown` の項目に取れる値が残っていないか見直す。

   ```bash
   python <DAT のパス>/scripts/run_observation.py save <記録.yaml> --store ~/.dat/observations
   ```

   `<DAT のパス>` はこの SKILL.md の 2 階層上（プラグインのルート）。Python や依存が使えないときは保存しない。記録 YAML を表示し、「未保存（validator 未実行）」と報告する。
6. **報告**: 保存先のパス（または未保存）、`topologyEquivalent`、`unknown` の項目を短く示す。

## 集計（sum）

```bash
python <DAT のパス>/scripts/run_observation.py sum --store ~/.dat/observations
```

出力の表をそのまま示す。`warning: not counted` や `skipped invalid` の行があれば、件数に入っていないファイルとして一緒に示す。終了コードも確認し、exit 1 の表の扱いは設計 [§5.5.9 の移行手順](../../docs/RUN_OBSERVATION_DESIGN.md#559-互換性移行公開) に従う。期間・除外の規則は [docs/OBSERVATION_MEASUREMENT.md](../../docs/OBSERVATION_MEASUREMENT.md)、出どころ別の表の読み方は設計 [§5.5.8](../../docs/RUN_OBSERVATION_DESIGN.md#558-記録の扱い集計の分母) に従う。Python が使えないときは集計できないと報告する。

## しないこと

- 記録や集計から構成の優劣を結論づけない。観察件数であり、比較実験ではないと添える
- 実際に行っていない作業の記録を作らない
- DAT リポジトリや導入先の追跡対象ファイルに記録を置かない
