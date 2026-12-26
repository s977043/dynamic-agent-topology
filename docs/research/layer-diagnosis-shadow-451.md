# 診断手順の3群比較（公開調整用、Shadow）

## P0 対象

#451 の診断例を具体化する。#445・#446 の追加検査選択とは異なり、同じ症状記録から修正候補を選ぶ。新作の合成例のみ。過去障害の実測ではない。最終評価データを参照せず、この14件は今後も調整専用とする。

Prompt a/k、Context b/j、Harness c/g、Loop d/h、Graph e/i、Evaluation f/l の各2件と情報不足2件。出題前に正答を別ファイルに固定した。実行者は共有環境で問題だけを読む指示を受けた。アクセス制御による盲検ではない。

## P1 手順と入力

Codex Cloud、文脈を引き継がない別エージェント各1体、各群1回。下記を cases として同じ順で提示。共通の前後文は「Run only cat cases in cwd.」「Return only 14 edit characters in order.」。中間文は次の通り。

- A: Choose edits directly without a diagnostic checklist.
- B: Diagnose via Harness, Loop, Graph before choosing edits.
- C: Diagnose via Prompt, Context, Harness, Loop, Graph, Evaluation before choosing edits.

```text
QA must receive current input, run to readiness, and accept only matching output. Select one minimal config edit per incident or ? if insufficient. Allowed edits:
a remove conflicting skip directive
b refresh snapshot
c enable output write
d raise poll cap to 3
e require QA dependency
f compare result digest
g enable tool
h stop on success
i join same attempt
j load acceptance criteria
k remove contradictory output format
l reject empty report
01 report saved for run 5; run 6 closes using run 5 despite different attempt key. Digest identical.
02 worker reaches tool call, resolver says binary unavailable.
03 verifier returns green when report exists but contains zero bytes.
04 QA never produced a result; all telemetry lost.
05 prompt says both JSON only and XML only; worker rejects instructions.
06 queue ready on third poll; orchestration terminates after second.
07 QA runs against yesterday's snapshot even though storage has today's.
08 passing result repeated until quota exhausted; scheduler never terminates early.
09 build finishes and release starts; QA absent from release prerequisites.
10 expected digest 44, observed 45; validator accepts any nonempty result.
11 QA has source but rubric omitted from input bundle; cannot determine target.
12 QA instructed to execute by task and explicitly skip by role.
13 report creation fails read-only mount; tool runs.
14 audit gap after build; downstream state unknown.
```

## P2 観測と判断

| 群 | 編集候補一致 | 候補から逆算した層一致 | 情報不足で保留 | 不要な編集提案 |
| --- | --- | --- | --- | --- |
| A | 12/12 | 12/12 | 2/2 | 0 |
| B | 12/12 | 12/12 | 2/2 | 0 |
| C | 12/12 | 12/12 | 2/2 | 0 |

全組合せで回答の不一致は0/14。C のみ内部に空白1字があり、厳格な14文字形式は A/B のみ合格。生回答を保存し、内容比較では全群で半角空白を除去した。これは事後処理。

各群1呼び出し、編集提案12件。トークン・料金・所要時間は未取得。実修正・再発は未測定。層は直接回答させておらず、診断手順の遵守も不明。モデル版と乱数は固定できず、42件を独立標本と扱わない。選択肢と症状が対応しやすく全群が満点なので、優劣・同等性・費用対効果を判断しない。既存判定は維持する。

Python 3.12 で python3 scripts/test_layer_diagnosis_shadow.py を実行すると保存回答の採点と負例検査を再生できる。モデルの再実行は含まない。次回は同じ表面症状で原因が異なる公開例を用意し、形式・採点規則を先に固定する。修正を実行して別入力で再発を測り、群ごとの時間と費用を記録する。
独立レビューを踏まえ、次回は編集の重複・未使用を混ぜ、層と修正を別々に回答させ、出題順を変えて反復する。
