# ペアの絶対評価と共通未検出（#370）

独立した期待項目と必須証跡で両腕を先に採点する。既存 compare_paired_blocks.py の JSON 出力を保存してから、次を実行する。

```sh
python scripts/oracle_pairs.py < paired.json
python scripts/test_oracle_pairs.py
```

両者正解、回帰、改善、両者不正解の順に (1,1)、(1,0)、(0,1)、(0,0)。bothWrongRate の分母は成立ペアのみ。成立0件は null。reported は入力に現れたブロック数で、両腕とも存在しない予定分は元の台帳と別途照合する。invalid と excluded は理由ごと保持する。費用・失敗attemptは元の記録で追跡する。

両者不正解から同一欠陥の見逃しは推定できない。レビューでは scripts/oracle_pairs.py の review_misses に、独立oracle ID集合、重大ID部分集合、比較前後の検出ID集合を渡す。shared は両者未検出、sharedCritical はその重大部分、lostCritical は前者だけが検出した重大ID。空のoracleはcleanで率はnull。欠測した腕には None を渡し、完了時の検出0件は空集合を使う。

#383 との併用時は A3 の先頭とA3全体、A3全体とB3全体を別々に扱う。実行の由来・予算・snapshot・oracle版を照合した同一ケースの完了済みパスだけを和集合にする。途中の欠測を無視しない。#383 のモジュールがあると追加テストで missed_critical が sharedCritical と lostCritical の互いに素な和に一致することを検査する。既定CLIと判定基準は変更しない。
