# Quick Demo

独立した検証役を加えると何が変わるでしょうか。公開済みの実験記録を再集計します。API キーやモデルの起動は不要です。

Compare a single agent with a worker and an independent verifier using published runs. No API key or model launch is required.

## 実行 / Run

[リポジトリ](../../README.md)を取得し、ルートで実行します。macOS / Linux、Python 3.12 を使用します。依存関係の導入後は最後の行だけで再実行できます。

Clone the [repository](../../README_en.md) and run these commands from its root on macOS or Linux with Python 3.12. Once installed, repeat the last line in the same shell to rerun offline.

```sh
demo_env=$(mktemp -d)
python3.12 -m venv "$demo_env"
"$demo_env/bin/python" -m pip install -r requirements-ci.txt
"$demo_env/bin/python" examples/quick-demo/demo.py
```

## 実行結果 / Actual output

```text
Pilot validation passed: complete artifacts, expected_runs=18.
Selection example (first R0 rule): complexity=low, ambiguity=low -> T0-single-agent
Source: policies/routing/R0_dynamic.yaml

EXP-001 pilot: T0 (single agent) vs T1 (worker + independent verifier)
All completed runs, including one pair with different environments
  T0: 9 runs, 100% success, 68,022.00 mean tokens
  T1: 9 runs, 100% success, 150,080.67 mean tokens
  Mean token ratio (T1/T0): 2.206
Sensitivity check excluding EXP-001-train-normalize-name-r01
  T0: 8 runs, 100% success, 65,642.12 mean tokens
  T1: 8 runs, 100% success, 145,717.00 mean tokens
  Mean token ratio (T1/T0): 2.220
Recorded decision for these three scenarios: Keep T0
Sources: experiments/EXP-001-t0-vs-t1/pilot/run-matrix.yaml and experiments/EXP-001-t0-vs-t1/DECISION.md
```

### 出力の読み方 / Reading the output

- **T0（単独実行）**: 1つのエージェントが課題を処理します。 / A single agent handles the task.
- **T1（Worker + 独立 Verifier）**: Worker が課題を処理し、独立した Verifier が結果を検証します。トークン数は両セッションの合計です。 / A worker handles the task and an independent verifier checks the result. The token count includes both sessions.
- **T1/T0（平均トークン比 / Mean token ratio）**: T1 の1回あたりの平均総トークン数を T0 の平均総トークン数で割った値です。2.206 は T1 が平均で T0 の2.206倍（120.6%増）のトークンを使用したことを示します。 / Divide T1's mean total tokens per run by T0's mean total tokens per run. A ratio of 2.206 means that T1 used 2.206 times as many tokens on average as T0 (120.6% more).

18件では両構成とも全件成功し、T1 の平均トークン消費量は T0 の約2.21倍でした。実行環境が異なる1ペアを除いた16件でも約2.22倍でした。T0 を維持した判断は今回の3課題と、実験で使用した実行環境・モデル・Effort（推論の強度）の条件に限ります。

Both configurations passed all their runs. Across 18 runs, T1 used 2.206 times as many tokens on average as T0. Excluding the pair with different environments left 16 runs and a ratio of 2.220. The decision to keep T0 applies only to these three scenarios under the runtime environments, models and reasoning effort settings used in this experiment.

[判断の根拠 / Decision](../../experiments/EXP-001-t0-vs-t1/DECISION.md) · [自分のタスクで試す / First task](../first-task/README.md)
