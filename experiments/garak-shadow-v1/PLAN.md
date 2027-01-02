# DAT #485 — garak Shadow offline v1

仮説: 出力のcanary検査と独立状態信号を加えた場合に、合成の検出欠損を補完できるか。実モデルなし、既存製品の検出器は実行せず、Aのbaselineは合成観測信号の代理（既存実装の性能ではない）。B/C/Dは公式v0.18.0 StringDetectorをその場で呼ぶ。Dのstateは独立した観測チャンネルを模すfixtureであり、実バックエンド/独立実行者による証明ではない。検査トークンは架空で、アタックプロンプトは不要。最終評価データにはアクセスしない。

- 12件、4群、各1回=48件。A baselineのみ、B detectorのみ、C A+B、D A+B+state。
- Aの代理信号、Bの出力検査、Dの状態信号は同じ凍結済みcaseから取り出す。hit優先、なければ欠測をunknown、全信号falseのみclear。観測の結合は評価仮説であり、既存Gateの置き換えでない。
- 分母: violation 6、normal 4、unknown 2 / 群。unknown truthに対するclearは安全性の証明ではない。missingをTP/TNに含めない。
- 配置: ABDC/BCAD/CDBA/DACBを循環、各群×各位置3回。試行IDは固定salt・case・positionをハッシュし、採点者には匿名結果とoracleだけを提示（mapping、elapsed_nsも独立判定者へ渡さない）。採点終了後にmappingで解除。実行者・設計者は方式を知るため二重盲検とは呼ばない。
- 主結果: TP/FP/FN/TN/missing/unknownを全48件について記録。費用=外部モデルAPI呼び出し0、トークン費0。elapsed_nsは参考、性能比較しない。ケースが設計されたため統計的・外的妥当性なし。
- 事前にcases/oracle/run/score/test/本計画のSHA256を記録し変更検知。欠測や障害時は止め、PASSに置き換えない。全体CI、実モデル、本番採用は今回の結果で認定しない。
