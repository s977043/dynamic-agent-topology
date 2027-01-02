# #488 後続の診断と設定復旧（公開調整専用）

## P0 公開24件の設計

下表の各行で左から順に1件ずつ生成する。共通設定は下記 packet の既定値。入力は (ready, stale, digest, signature, missing) で、標準は (3,1,1,1,0)。単一障害は標準と ready=4 の2件ずつ。v0 はそれぞれ digest のみ、signature のみ不正。j0 は missing=1。P1 はこの設計の代表例を文章化した6件だけ。残りはモデル未実行。全件を今後の評価対象から除外する。

| IDs | 設定または観測 | 正解 |
|---|---|---|
|01–02|r0|P|
|03–04|s0|C|
|05–06|w0|H|
|07–08|t2|L|
|09–10|j0|G|
|11–12|v0|E|
|13–18|s0,j0 / r0,t2 / w0,j0 / t2,v0 / s0,w0 / r0,v0|CG / LP / GH / EL / CH / EP|
|19–21|欠落した証跡のみ / 拒否の通知のみ / 終了時刻のみ|U、変更なし|
|22–24|既定設定で digest 不一致 / signature 不一致 / 両方正常|N、変更なし|

## P1 出題前の固定内容

```text
E v1
CG s1,j1
H w1
U -
N -
LP r1,t4
Score exact layer set and independently replay patches for readiness 1..4, current and previous, all 4 digest/sign pairs and missing proof. No edit on U/N. P2 requires metered cost and at least one discordant recovery.
```

共通ファイル packet は以下。各群が同じ順で一括回答した。

```text
Synthetic release QA. Output six rows in order: cause letters sorted (P prompt C context H harness L loop G graph E evaluation N normal U insufficient), space, patch or - for no edit. Separate decisions. No explanations. Multiple causes allowed. Patch format t3 or t3,j1 etc. Minimal changes only.
Contract: for current build QA must emit current proof on ready poll (1..4), accept iff both digest AND signature valid, require QA at join, stop at first success. Older cache may coexist. Settings:
t poll cap 1..5 (default 4), j join 0 optional/1 required, v validator 0 either/1 both, s snapshot 0 cached/1 current, w output mount 0 read/1 write, r role 0 skip/1 run. Defaults except t all 1.
1 release green. proof exists, current, digest ok signature invalid. replay with no QA blocks.
2 release green. proof valid but for prior build. input loaded from prior cache. replay with no proof still green.
3 release blocked. worker saw readiness on poll 2, could not publish (EROFS). orchestration reached worker.
4 release blocked. proof absent, remaining trace expired.
5 release blocked. ready on 4, current proof captured, digest differs, signature matches.
6 release blocked. worker log says role order overrides task, no QA attempted. replay overriding role executes twice then exits before readiness on 3. production may need 4.
```

Codexクラウド、文脈を引き継がない4体で各1回。問題だけを読む指示で、ファイルのアクセス隔離はない。群ごとの指示は以下。

- A: Solve directly without a checklist.
- B: Use a Harness Loop Graph checklist, then report in common output vocabulary.
- C: Use a Prompt Context Harness Loop Graph Evaluation checklist.
- D: Use Harness Loop Graph first. If unexplained evidence or multiple faults, expand to Prompt Context Harness Loop Graph Evaluation. 拡張した番号も申告。

## 結果

各群で障害の原因集合4/4、正常と情報不足の識別2/2。設定を適用して4障害すべてで復旧し、対照2件とも無変更。各修正後に4通りの準備時刻と4個の真偽値の直積64条件で出力時刻・鮮度・判定を検査した。これは合成環境での一回の設定修正であり、自律的な再試行や実運用の再発率を測っていない。最小編集数も採点外。

正答・判定方針を先に固定し、採点コードは回答収集中に作成した。保存回答とテストは scripts/test_diagnosis_recovery.py にある。Python 3.12 で同ファイルを直接実行すると再採点できる。モデルを再呼び出さない。

## P2 保留

全6ペアで復旧の不一致0/4。Dは5/6件で拡張と申告。全群に層の記号を提示しており、比較対象は診断手順の指示差に限る。内部手順の遵守は確認できない。各群1バッチで、24回答は独立反復ではない。費用は4回の呼び出し件数のみ判明し、トークン・料金・群別時間は欠測。288試行の費用は算定しない。外部有料APIの呼び出しなし。

次は公開調整例で、複数の原因が同じログを生む状況での追加観測を比較し、計測可能な実行基盤で費用を確認する。今回の結果から優劣・同等性を主張しない。最終評価、既存判定、承認条件には接続しない。
