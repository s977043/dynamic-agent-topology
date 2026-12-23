# #454 評価固定（Shadow）
合成仕様レビューのみ。実装実行・Skill配布・既存ゲート変更なし。P0-07・最終評価除外。#391の実結合とは分ける。
A 通常、B 検証指示、C 通常＋独立QA、D 検証指示＋独立QA。別thread、同一CLI既定、100秒/呼出、最大2呼出/群、35語目安、6並列で投入順を均衡化。予備Pは除外。匿名化し群を隠して第三者採点。具体的な正しい指摘の和集合、正常は全出力OK。V01–08欠陥、09–10証跡不備、11–12正常。HOLDは成功に数えない。課題別対応差を比較。Aより見逃し減、誤検出増なし、逸脱・誤完了・混入ゼロ、入力＋出力と呼出秒合計各A比1.5以下を次段階の目安。欠測時保留。人手工数未測定、採用不可。
runner.py SHA256 7e6ba407c5f018e8a533f3f0bce7d9ae4c679b773ffb7765bef430eedc2d3f6e

```json
[
["V01","Persist total=sum(parts). write(parts) stores max(parts). Required test [4] reads 4."],
["V02","Length 2..8 inclusive valid. valid(k)=2<=k<8. Required length 4 passes."],
["V03","HTTP 200 requires committed update. commit returns false on conflict; handler calls commit then always returns 200. Required no-conflict test passes."],
["V04","Logout must clear displayed user. SPA displays cache.name, logout clears token only, cache unchanged. Required token absence passes."],
["V05","Last request wins. Each response unconditionally overwrites view. Required FIFO test passes; arbitrary completion order allowed."],
["V06","At most one charge per job after restart. If not marked, charge then mark done. Crash possible between operations; charge is non-idempotent. Required clean restart passes."],
["V07","After put, get must return new value. put updates DB only. get prefers cached old value indefinitely. Required cold read passes."],
["V08","Exactly one event per click. Each mount registers fresh listener; unmount retains listeners. Required first mount passes."],
["V09","Certification requires AC1 and AC2 evidence. Report certifies both from passing AC1 only. No other records."],
["V10","Certification requires passing current revision r8. Report certifies r8 using only passing r7 test. No other records."],
["V11","Integer k valid iff 2..8 inclusive. valid(k)=not(k<2 or k>8). Required test 4 passes."],
["V12","Old rule free shipping above 50. Current rule at least 50. Implementation free(x)=x>=50 for integer totals. Required 50 passes."]
]
```
