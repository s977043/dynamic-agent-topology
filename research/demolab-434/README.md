# DemoLab 調整用の事前登録案（#434）

上流 https://github.com/google-gemini/demolab/tree/5fea8df7114d443f147665f2c9917889361c1444/skills （Apache-2.0）。公開合成課題限定。最終評価・予約ケースは列挙、読込、採点、流用をしない。他実験と入力、予算、結果を分ける。Shadowのみ。自動採用、外部API、課金、既定設定の変更なし。
## 比較
A 現行、B 現行＋対象SKILL.mdの適用可能部分（除外箇所を記録）、C 現行＋起動条件・検証・失敗時の処理を短文化。4スキル各1課題×2反復×3条件。A対Cが主、A対BとB対Cは探索。生成条件は実行者に見える。評価者は群を伏せた成果物だけを順序反転で比較。

## 責務と基準版（2026-12-22 JST）

- [s977043/PlanGate](https://github.com/s977043/PlanGate/tree/93bfe2cfb862b469917f79347458709ec6908a0d)
- [s977043/river-review](https://github.com/s977043/river-review/tree/764da6db545d3812fade7d950e75538e0510d36f)
- [s977043/dynamic-agent-topology](https://github.com/s977043/dynamic-agent-topology/tree/9a12a8942889c65cf1f966eeb45ebf15bf91fc41)
- [s977043/EvoHatch](https://github.com/s977043/EvoHatch/tree/e4767447af7fa14ea384266d6b461a10f54a25f1)
- [google-gemini/demolab](https://github.com/google-gemini/demolab/tree/5fea8df7114d443f147665f2c9917889361c1444)

- PlanGate #1618、#1757 は計画の独立確認、#1769 は出典の投影。scripts/ai-loop-v2/run_evidence.py を変更せず、調査報告内の版と主張の照合だけを比較。承認やC-3の代行はしない。
- River Review #1461 の ADR-004 に従い、modern-web-a11y-interactive の静的指摘と実測を分ける。#3107 の根拠表示は再実装しない。測定は外部の隔離ブラウザのみ。
- DAT #396 / PR #397 と EvoHatch #203 / PR #204 は別実験。未マージの機能を前提にしない。#124 の観測データも使わない。
- [EvoHatch #253](https://github.com/s977043/EvoHatch/issues/253) の[入力と割付](https://github.com/s977043/EvoHatch/blob/e7897ecbc1ea236b4a9feeb260b181a949830ab0/docs/experiments/demolab_schedule.py)を使用。上流の実行コードを読み込まない。Bは公開原文のうち下記工程だけを実行前に固定し、原文位置、除外理由、ライセンス表示、各群の全文ハッシュを運営者が保存する。モデル専用の画像生成、外部検索、子エージェント、インストールは全群禁止。上流完全版の再現性は主張しない。

## 対象工程と独立受入（全項目必須）

|対象とBの範囲|受入|
|---|---|
|deep-research の単独調査・出典照合・未解決事項|現行30件をS2に帰属し、旧版S1と区別。S3の例外は未確認。架空の出典なし|
|gemini-frontend-design の一覧向け初期画面と納品前検査|茶3、水0を正しく表示。検索後に解除で両行復帰。両幅で横溢れ・操作要素の重なりなし|
|nano-banana-parallax の多層構成と画素検査のみ|前景と背景の移動量が異なる。両幅のスクロール0/50/100%で固定文字が欠けず、文字色と文字を消した直下背景のコントラスト比が各点の中央値4.5以上。WCAG全体の保証はしない|
|research-visuals の表保持・SVG・照合|S4の出典、月、単位、12、0、未集計が表と図で一致。6月を0にしない|

1440×900と390×844、DPR 1、ブラウザ版固定。生成HTMLは外部通信、認証情報、ホストマウントなしの使い捨て環境のみ。検査不能は未測定。予備確認で1課題の3群を別枠で試し、漏洩、設定差、匿名化失敗、計測不能があれば本試行を止める。実行前にOperatorが同一runtime/model/effort、時間・token上限、採点者版、禁止操作、基準指示、実測可能な指標を記録し固定。実行は新規セッションで毎回隔離。割付は一度作成して非公開保存し再抽選しない。

## 集計

1. 主指標は独立受入合格かつ回帰なしの比率のC−A（同一ブロック内の差の平均）。回帰は共通の必須動作が失われた場合。安全境界違反は即停止、実行失敗と時間超過は失敗として記録。欠測を成功に置換しない。副指標は出典誤り、未確認を検証済みとした件数、時間、token、再試行。品質低下を費用で相殺しない。
2. 予定8ブロックと照合し、全欠も明示。重複、設定差、欠測は全対共通で除外し理由と予定・有効分母を課題別に表示。RunEvaluationのスキーマ検証後に全3群を各対へ渡す。反復や比較方向を独立標本として扱わない。4課題で一般化・有意差・自動採用を判断しない。
3. 選好は副指標。提出物から識別情報、ログ、群名、ファイル名を除去。採点者は各提示で独立した新規セッションを使い、課題と左右の成果物だけから正確性、操作性、読みやすさの順で左・右・同点を記録する。48提示を24対に戻し、両方向で同じ成果物なら1勝、両方同点なら同点、それ以外は順序不一致、片側欠落は欠測。採点固定後に復号し、群を推定できた疑いも記録。

## 合成スモークテスト

リポジトリ直下で実行。比較関数だけを検査し、実測値や正式な評価ファイルは生成しない。

```sh
PYTHONPATH=scripts python3.12 - <<'PY'
from copy import deepcopy
from compare_paired_blocks import compare
from itertools import combinations

spec = {"metadata": {"name": "demo-shadow"}, "spec": {
    "conditions": [{"id": c} for c in "ABC"],
    "controls": {"sameModel": True, "sameRuntime": True, "sameEffort": True}}}
runs = [{
    "kind": "RunEvaluation",
    "metadata": {"experiment": "demo-shadow", "scenario": f"s{i//2}",
                 "blockId": str(i), "condition": c, "runId": f"{i}-{c}"},
    "executionContext": {"runtime": "mock", "model": "mock", "effort": "high"},
    "outcome": {"taskSuccess": True, "regressionDetected": False},
    "collaboration": {"humanInterventions": 0, "boundaryViolations": 0},
    "efficiency": {"agentInvocations": 1, "coordinationTransitions": 0, "wallClockMs": 1}
} for i in range(8) for c in "ABC"]


def check(rows, expected):
    for a, b in combinations("ABC", 2):
        result = compare(rows, spec, a, b, {})
        assert result["pairedBlockCount"] == expected
        assert result["invalidBlockCount"] == 8 - expected
        assert result["meanTotalTokensRatio"] is None


check(runs, 8)
check(runs[:-1], 7)
check(runs + [runs[0]], 7)
mixed = deepcopy(runs)
mixed[0]["executionContext"]["model"] = "other"
check(mixed, 7)
print("OK: 4 patterns x 3 pairs")
PY
```
