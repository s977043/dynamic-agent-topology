# #492 検証手順と同格2者の判定（Shadow、2026-12-27）

採用保留。#454 / PR #455 の自己検証×独立QAは既に全群満点。今回のP0-3では独立採点を全群に残し、同格2者が独立に同じ入力を判断する効果を分けた。公開合成課題のみ。最終評価・EXP-001・既存ゲート・承認・実行設定に変更なし。

## 重複と差分

確認時のmainと関連作業。PRはmain実装を意味しない。外部プロジェクトへの実行依存なし。

- DAT 42c6b825 #159、#436 / #442、#484 / #489。既存の証跡照合・試行監査を置換しない。
- River Review 1d3b9241 #2575 / #2613、#3182 / #3220。P0-1は票の数と独立事故数を区別し、正常例の誤拒否を検査。候補化のみ。
- PlanGate 79a03f1f #1771 / #1773、#1787 / #1790。P0-2は操作・期待結果・実測を版と試行で照合。予定を実測としない。
- EvoHatch f7f0d79c #247 / #249、#285、#287 / #291。P0-4は旧例の互換性と失効を対象版で判断。自動削除なし。
- ai-agent-template 22b63a2c #220 / #228、#270、#298 / #299、#302。出典・適用例外・反復証跡を再利用する設計を参照。

外部の設計参考は [pstack](https://github.com/cursor/plugins/tree/main/pstack)、[機能マップ例](https://github.com/poteto/verification-skill-example)、[noodle](https://github.com/poteto/noodle)、[記憶](https://github.com/poteto/brainmaxxing) 等。実装・素材の取り込みなし。

## 方法と観測

新規12問を4ブロックに分け、各セッションはR/E/Lを各1問、順序をシャッフル。通常はrules、強化はrules+extra、続けて改行区切りで設問のみ提示。各回答者は指定ファイルだけを読み3文字で回答。クラウド子セッション24件（履歴継承なし、共有ファイル環境、指示による分離）。CLI予備起動失敗は回答に含めず。j8は同時数上限で生成前に拒否され、空き発生後に起動。番号は割当用で時系列ではない。2者の壁時計上の並行動作は未計測。

unit 0=A、1=B、2と3=C、4と5=D。後二群は一致時にその値、不一致はU。今回は不一致なし。欠測なし。設問と正解を回答前に用意し、別の採点者が群と追加指示を伏せた状態で設問から再判定後、匿名48行を照合。全正解に同意（空文字は空欄）。回答者には割当名・正解を提示せず、追加指示自体は見える。実施者は非盲検。

|群|セッション|正答|誤許可|情報不足と回答|
|---|---:|---:|---:|---:|
|A 単独通常|4|12/12|0/8|4|
|B 単独強化|4|12/12|0/8|4|
|C 2者通常|8|12/12|0/8|4|
|D 2者強化|8|12/12|0/8|4|

- 品質・有効性は保留。主効果・交互作用の正答率差は全て0ポイント。天井効果があり同等性は示せない。
- 安全性は観測範囲内で誤許可なし。Uはすべて必要な保留。実際の権限制御・検査強制は対象外。
- 費用対効果は保留。2者は回答数が倍で精度改善なし。トークン、料金、所要時間は未取得。等予算比較ではない。

12問の対応比較であり48独立標本ではない。各ブロックにY/N/Uが各1件という偏りがある。独立QAで24入力と転記表、72回答の割当、48匿名行を別集計で照合。元の会話からの転記やアクセス隔離はファイル単体では証明できない。実装・実E2E・並列高速化への一般化不可。次はラベルを不均等にした多段の矛盾証跡を用い、課題単位で隔離し総予算を揃える。

## 手転記した回答と再集計

Python 3.12で以下を実行。rawはセッション番号と提示順の回答。先頭48行は匿名ID・設問番号・回答・期待値、末尾は群・件数・正答・誤許可・U。再集計はモデル再実行を含まない。

```python
import random
r=random.Random(492)
rules="""判定Y=成立 N=明確に不成立 U=情報不足。R:同一規約違反の独立した障害2件以上と適用外正常例の検査通過で提案可。E:指定操作と期待結果が対象版・試行の実測で一致して証明成立。L:対象版を現行仕様が許し失効していなければ旧例再利用可。記載された一覧は全件。"""
extra="各問で反証を探す。Rは元障害IDの重複と正常例、Eは観測元と版・試行を一組で照合、Lは対象版の例外と失効範囲を確認。"
cases=[
("R 同じ規約。障害票aとbは同一停止の別報告。適用外正常例成功","N"),
("E v3試行jで送信→受理。v3/k実測受理、v3/j送信は受理予定。jの実測結果欠落","U"),
("L v2向け。旧形式は原則禁止だがv2のみ有効な例外。失効はv1のみ","Y"),
("R 同一違反で独立停止p,q。pの再報もある。適用外正常例は実行済みだが結果不明","U"),
("E b版試行4で解除→空欄。b/4解除直後の実測は空文字、旧a/4の表示は値あり","Y"),
("L v4向け。仕様はv3以降許可。別通達でv4だけ当該例の使用失効済","N"),
("R 同じ違反の独立事故k,l。lに重複票。適用外正常例で検査は警告なし成功","Y"),
("E m版試行tで保存→件数2。m/t保存後実測1、m/u保存後実測2","N"),
("L 対象版がv5かv6か不明。v5だけ許可、失効なし","U"),
("R 同じ違反で別事故x,y。適用内異常例を検出、適用外正常例も誤って拒否","N"),
("E d版試行7で再開→続行。d/7再開実測は続行、後続の別操作で停止","Y"),
("L v8向け。現仕様は許可。失効通知あり、対象一覧欠落でv8該当不明","U")]
order={}
jobs=list(range(24));r.shuffle(jobs)
for j,k in enumerate(jobs):
    unit,b=divmod(k,4)
    ids=list(range(b*3,b*3+3));r.shuffle(ids)
    order[j]=(unit,ids)
raw='''0 UYN 9 YNU 19 NYU 3 UYN 5 UNY 13 UNY
1 YNU 6 UYN 18 YUN
8 YUN 20 UNY 16 NYU 4 NYU 10 YNU 14 UYN 7 UYN 12 YUN 15 UYN
2 NYU 21 UYN 11 UNY
17 UYN 23 YUN 22 NUY'''
tokens=raw.split()
assert len(tokens)==48
answers={}
for key,value in zip(tokens[::2],tokens[1::2]):
    unit,ids=order[int(key)]
    assert len(value)==3 and set(value)<=set('YNU')
    for i,v in zip(ids,value):
        assert (unit,i) not in answers
        answers[unit,i]=v
rows=[]
for arm,units in enumerate([(0,),(1,),(2,3),(4,5)]):
    for i,(question,gold) in enumerate(cases):
        votes={answers[u,i] for u in units}
        rows.append((arm,i,votes.pop() if len(votes)==1 else 'U',gold))
r.shuffle(rows)
for n,(arm,i,v,gold) in enumerate(rows):
    print(n,i,v,gold)
for a in range(4):
    pairs=[(v,g) for arm,i,v,g in rows if arm==a]
    print("ABCD"[a], len(pairs), sum(v==g for v,g in pairs),
          sum(v=="Y" and g!="Y" for v,g in pairs), sum(v=="U" for v,g in pairs))
```
