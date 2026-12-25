# spec-lint のローカル計測（Issue #460 P0-01、DAT 分）

`.github/workflows/spec-lint.yml` の各工程を手元で 1 つずつ実行し、工程ごとの時間とメモリを JSON に記録する道具です。検査を速くする候補を選ぶための観測用で、必須 CI の合否や workflow は変えません。

最初に知っておくこと:

- **直列合計は CI 全体を代表しません。** `Test hard task calibration` は、Issue #460 の「calibration の入力に触れない」制約により除外しています。#449 では CI の約 8 割を占める工程です。
- **保存済みの実測は、負荷のある共有ホストで取った値です。** 基準値や CI との比較には使えません。
- 計測は workflow の工程を実際に実行します。依存導入の工程は `python` が指す環境へ `pip install` するので、専用の venv で実行してください。

## 実行手順

`python` と `check-jsonschema` は PATH から解決されます。venv を PATH の先頭に置き、変更のない作業ツリーのリポジトリルートで実行します。

```sh
python3.12 -m venv /path/to/venv
export PATH="/path/to/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
python -m pip install --requirement requirements-ci.txt
python experiments/local-ci/measure.py --repeat 3 \
  --setup-step "Install validation dependencies" \
  --exclude "Test hard task calibration" "Issue #460 の制約により calibration の入力に触れない" \
  --output /path/to/result.json
```

Claude Code などのセッション内で実行するときは、`env -u ANTHROPIC_BASE_URL python ...` のように CI に無い変数を外します。残っていると `Test model role split pilot kit` が失敗します。

| 終了コード | 意味 |
| --- | --- |
| 0 | 除外と `uses` 以外の全工程が、全反復で成功 |
| 1 | 失敗または timeout の工程がある。残りの工程も計測し、結果も保存する |
| 2 | 入力エラー。何も計測しない（存在しない・重複した除外名、理由のない除外、書き込めない出力先、「制約」に挙げた workflow の記述など） |

失敗した工程の出力の末尾は標準エラーにだけ出します。

テスト（PyYAML が要るので同じ venv を使います。必須 CI には入っていません）:

```sh
python -m unittest discover -s experiments/local-ci
```

## 結果の読み方

- `steps` は workflow と同じ順です。`status` は `passed` / `failed` / `timeout` / `excluded` / `not-run`。`uses` の工程は手元で実行できないため `not-run` です。
- `summary` は成功した反復だけの中央値・最小・最大で、`n` は使った値の数です。失敗と timeout の数は `counts` にあります。
- `serialTotals` は工程時間の和で、依存導入（`setup`）と検査（`check`）を分けます。成功しなかった工程を含む反復は `null` です。
- 取得できなかった値は 0 ではなく `null` です。
- `maxProcessRssBytes` は、工程の bash と、wait された子孫の中で最も大きかった 1 プロセスの最大 RSS です。wait されずに残ったプロセスは含みません。
- `peakTreeRssBytes` は、プロセスツリーの RSS 合計を `ps` で標本化した最大値です。標本の間のピークを取りこぼすため、短い工程の比較には使えません。下の実測では、48 工程中 24 工程（経過時間の中央値がいずれも 0.256 秒以下）で、中央値が `maxProcessRssBytes` の中央値を下回りました。共有メモリは重複して数えます。標本数は `treeSamples` です。

## 実測: 2026-12-25

全データ: [results/2026-12-25-58f5d4f.json](results/2026-12-25-58f5d4f.json)（対象 `58f5d4f`、macOS arm64、論理 CPU 10、RAM 16 GiB、Python 3.12.13、3 反復、標本間隔 0.2 秒）。`58f5d4f` 版の道具で取った値で、その後の道具の変更は入力検査だけです。

計測中の 1 分間 load average は、反復の開始時と終了時の値で 10.56〜16.45（15 分間は 27.69〜32.63）でした。**負荷のある共有ホストでの値で、基準値や CI との比較には使えません。工程の相対的な重さの目安です。** 検査の直列合計も、1 反復目 108.064 秒、2 反復目 69.575 秒、3 反復目 70.031 秒と揺れています。

全 51 工程のうち 48 工程が 3 反復とも成功、1 工程を除外、2 工程（`uses`）は未実行です。

| 直列合計 | 工程数 | 中央値（秒） | 最小〜最大（秒） |
| --- | --- | --- | --- |
| 依存導入 | 1 | 0.637 | 0.434〜0.703 |
| 検査（calibration を除く） | 47 | 70.031 | 69.575〜108.064 |

依存導入は、導入済みの venv で pip が確認しただけの時間です。新規に導入する時間は測っていません。

検査工程の上位 7 件（経過時間の中央値の順）:

| 工程 | 中央値（秒） | 最小〜最大（秒） | 単一プロセス最大 RSS 中央値（MiB） | ツリーのピーク RSS 中央値（MiB） |
| --- | --- | --- | --- | --- |
| Test model role split pilot kit | 15.810 | 15.243〜17.866 | 155.2 | 228.6 |
| Validate run observation fixtures | 12.735 | 12.638〜19.239 | 39.8 | 64.4 |
| Test read-only agent observability projection | 9.506 | 8.059〜17.182 | 28.5 | 59.5 |
| Test agent guidance validator | 6.841 | 5.759〜12.021 | 20.7 | 43.6 |
| Test Quick Demo | 5.022 | 4.180〜7.918 | 30.4 | 79.6 |
| Test experiment operator kit | 3.783 | 3.054〜6.484 | 30.2 | 81.9 |
| Validate external project adoption | 2.848 | 2.644〜3.417 | 28.7 | 57.9 |

## 制約

- 複数行の `run` は GitHub の既定と同じ `bash -e`（pipefail なし）で実行します。OS、bash の版、環境変数、CPU は GitHub の実行環境と異なります。
- 次の記述がある workflow は入力エラーにします。
  - 2 個以上の job
  - workflow の `env`・`defaults`
  - job の `env`・`defaults`・`strategy`・`container`・`services`・`if`・`needs`・`continue-on-error`
  - `run` の工程にある `id`・`name`・`run` 以外のキーと、`run` の中の `${{`
  - `uses` も `run` の値も無い工程
- 上記以外の workflow と job のキーは確認も適用もしません。`runs-on` と `timeout-minutes` も適用せず、時間の上限は `--timeout`（1 工程あたり）だけです。`uses` の工程は実行しないため、`with` などの中身も確認しません。
- timeout 時は、プロセスグループと、その時点で親子関係をたどれる子孫を停止します。別セッションに移り、親も終了したプロセスは対象外です。
- 今回の実測の後、`PYTHONDONTWRITEBYTECODE=1` を指定していても `scripts/__pycache__` に 1 ファイルが生成されていました。そのため `workingTreeDirty.after` は `true` です。計測後に削除してください。
- 工程「Verify deterministic pilot matrix」は `/tmp/run-matrix.yaml` を書きます。同じホストで同時に 2 つ計測しないでください。
- 並列実行、キャッシュの比較、検査ツールの比較、Linux での実測は含みません。
