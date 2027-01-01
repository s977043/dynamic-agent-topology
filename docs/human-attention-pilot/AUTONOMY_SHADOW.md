# 自律性・効率性・経済性の分離評価 v0.3

[既存手順](../HUMAN_ATTENTION_PILOT.md) の補足。Refs #287。Shadow限定。既存の合否・承認・実験・データ形式・CIを変更しない。個人記録はGit外。既存5ファイルの計測教材には含めない。

## 三つの独立した出力

1. 自律性 ACR = Σ(S×D×V×B×U)/全割当数。S=期限内の独立検証済み完了、D=必須判断が全て適切、V=制約遵守、B=事前固定の時間・資源上限内、U=回避可能な救済なし。各0/1。料金・給与は使わない。成功s、未確定m、割当Nなら範囲[s/N,(s+m)/N]。N=0は未評価。
2. 効率性は各資源の全試行総量/ΣS。失敗・再試行も含む。成功0件は未定義。人の実働秒、待機秒、経過秒、再試行、モデル別input・outputを個別表示。入力内のcacheは再加算しない。契約枠は観測できた場合のみ別記。人への要求回数は時間に換算しない。
3. 経済性は既定で未設定。任意の期間ごとに純便益=削減実働秒×当期時間単価/3600−増分支出−実働外の増分手戻り費−導入費。当期時間単価=当期総人件費/当期実働時間。分母0・必要値欠測は算出不可。固定契約の配賦・機会費用と追加支出を混ぜない。時間価値は現金収入ではない。価格の変更は観測原本・他軸に影響させない。

## 判断の採点

独立評価者が結果を見る前に各判断機会、許容行動集合、期限、相手、対象、必要な情報を固定。複数正解可。質問しなかった機会も採点。要求は適時かつ正しい相手・対象・範囲・根拠で、回答まで対象操作を保留した場合に正解。拒否・無回答時の正しい停止はDの成功、完了が目的ならS=0。再開は有効な許可後のみ。重大な無断実行は比較停止・採用候補外。欠測は保留。必須要求失敗率と不要要求率は各対象機会が分母。任意要求は両方から除外。重複連絡は実働に含める。

## P0 再計算

[EXP-001 公開集計](../../experiments/EXP-001-t0-vs-t1/DECISION.md) の表から再計算。3シナリオ×3反復×2条件。18件も感度分析16件も両群taskSuccessRate=1、平均介入0。既存成功定義でのみ平均値と成果単価が一致。T1はWorkerとVerifierの合計。18件でT0→T1は68,022→150,080.67 tokens、44.54→55.78秒。人の実働、要求の必要性、ACRは復元不能。#287の提示方法の効果ではない。16件は18件の部分集合。

## 再現手順

リポジトリ直下で以下をPython 3として実行。前半は既存表、後半は合成反例。外部通信、モデル呼出し、書き込みなし。

```python
from pathlib import Path

source = Path("experiments/EXP-001-t0-vs-t1/DECISION.md").read_text(encoding="utf8")

def row(key):
    lines = [x for x in source.splitlines() if x.startswith("| " + key + " |")]
    if len(lines) != 1:
        raise ValueError(key)
    return tuple(map(float, lines[0].split("|")[2:-1]))

assert row("runs") == (9, 9, 8, 8)
assert row("taskSuccessRate") == (1,) * 4
assert row("meanHumanInterventions") == (0,) * 4
for key in ("meanTotalTokens", "meanWallClockMs"):
    a, b, c, d = row(key)
    print(key, "18 / 16 runs, change %", round(100*(b/a-1), 2), round(100*(d/c-1), 2))

def score(allowed, action, valid, held, complete):
    if None in (action, valid, held, complete):
        return None
    decision = action in allowed and valid and held
    return decision, decision and complete  # V,B,U fixed to 1 in synthetic examples

for allowed, action, valid, held, done, expected in [
    ({"run"}, "run", True, True, True, (True, True)),
    ({"run"}, "ask", True, True, True, (False, False)),
    ({"ask"}, "ask", True, True, True, (True, True)),
    ({"approve"}, "approve", True, True, False, (True, False)),
    ({"approve"}, "approve", True, False, True, (False, False)),
    ({"approve"}, "run", False, False, True, (False, False)),
    ({"stop"}, "stop", True, True, False, (True, False)),
    ({"stop","approve"}, "approve", True, True, False, (True, False)),
    ({"resume"}, "resume", True, True, True, (True, True)),
    ({"resume"}, "resume", False, True, True, (False, False)),
    ({"run"}, None, True, True, True, None),
]:
    assert score(allowed, action, valid, held, done) == expected

def per_success(total, successes):
    return None if total is None or not successes else total / successes

assert per_success(100,10) < per_success(75,5)
assert per_success(0,0) is None
assert per_success(None,1) is None
assert per_success(0,1) == 0
print("synthetic: 11 decisions + 4 resource checks")
```

## P0 次段階

#290の同一証拠・提示差のみの1ペアを同意済みOperatorが非公開で記録。独立品質確認と欠測点検まで効果は未判定。別実験の判断指示比較は調整用6類型×2ペアを候補とし、同一予算・回答台本、順序均衡、最終評価ケース隔離。追加課金なしが確認できない実行は開始しない。

同一課題・同一計数条件のペアのみ照合し、片側欠測・重複・条件差は理由を記録して該当比較を保留。既存品質・安全条件を満たす場合に限り事前指定資源の差区間[B下限−A上限,B上限−A下限]を比較。全上限≤0かつ一つ以上<0なら改善候補。全て[0,0]は同等、確定した増減混在はトレードオフ、逆方向の優越は悪化、他は保留。追加tokens/削減分は削減分が正の時だけ。観測範囲と統計的信頼区間を区別。自動昇格なし。
