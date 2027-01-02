# 挙動照合の再生手順（#436）

PlanGate #1773 と river-review #3184 のチェックアウト先を PG と RR に設定し、
DAT ルートから実行する。Python 3.12 と jsonschema、Node 24 と RR の通常依存を使用。

```sh
set -eu
D=experiments/behavior
OUT=$(mktemp -d)
python3 "$PG/examples/behavior/approved_source.py" > "$OUT/source.json"
node "$RR/scripts/experiments/behavior-integrated.mjs" "$OUT/source.json" "$D/holdout.json" > "$OUT/report.json"
python3 "$D/score_integrated.py" < "$OUT/report.json"
(cd "$D" && python3 -m unittest)
```

TASK-0147 は記録と Goal の対応だけを確認する。本人性・実行証拠はなく未検証。
独立作成の図書貸出8例は架空で、承認記録とは無関係。正解は集計時にだけ参照。
入力と出力の固定値は Linux での再現確認用。差異は手動調査し、自動更新しない。

- 異常の検出は現行の FAIL、NOT_RUN、対象版 SHA の不一致。統合側は挙動の差も加える。
- 原因の一致は別集計。現行側は欠測と SHA 不一致だけを直接対応させる。
  FAIL だけで実装とテストのどちらが誤りかを決めない。
- 全例共通の独立性・証拠不足は原報告に残す。正常対照も verified にはしない。
  成績は特定の合成ケースに限定され、実運用での性能推定には使えない。
