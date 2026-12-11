# PR-C Fabric 実行の記録（2026-12-11）

W06 は Owner の承認（2026-12-11）で開始した。送ったのは、承認済み許可リスト `0.2.0` を通した snapshot 5 ファイルと `scripts/aea_analyze.py`、[fabric/v08_run.py](../fabric/v08_run.py) だけ。

## 送信前検査（ローカル、Python 3.12.13）

[実測] `tests/test_fabric_upload.py` は exit 0、`8/8 checks passed`。`fabric/prepare_upload.py` は基準 commit から抽出し直した内容とバイト単位で一致する 5 ファイルだけを受け付ける。次はどれも exit 2・出力なしで拒否した: 許可リスト外の合成ファイル、表の欠落、値の改変、フィールドの追加、`ingested_at` への文字列の混入、合成の `run_kind`、別の snapshot ID。この負例は Fabric に送っていない。

## V08（Fabric Notebook、PySpark）

環境: 試用容量、Spark 4.1.1.5.5.20261008.1、Python 3.13.11。合成データとは別の Lakehouse を使った。

| 確認したこと | 結果 |
| --- | --- |
| 取り込んだファイル | 6 ファイルとも、送信前に計算した SHA-256 と一致 |
| Delta への保存と読み戻し | 5 表の全行が一致（snapshot 1 / run 18 / attempt 3 / pair 18 / decision 9） |
| Delta の行だけから計算した集計 | 18 件版 9 ペア、16 件版 8 ペア。平均 token 比 2.206354806778199 / 2.2198702433841073 |
| ローカルとの一致 | 集計 JSON 全体の SHA-256 がローカルの `aea_analyze.py` の結果と同じ（`68e827d33075af29b073ef1ff9ca83b1e2721c4234a4ad8e711dec584790ed74`） |
| SQL での照合 | T0・T1 の件数、token 平均、時間平均が Python の集計と一致（相対 1e-9） |

ローカルの `aea_analyze.py` の結果は、正本 2 本の全キーと一致している（V02、[記録](pr-b-local.md)。この日に再実行して `122/122`）。SHA-256 が同じなので、Fabric の集計も V02 の一致表を満たす。

Fabric 側の値は Notebook の画面から読み取った。

![Fabric Notebook の出力](v08-output.png)

## 実行の経過

| 回 | 結果 |
| --- | --- |
| 1 | 失敗（`JSONDecodeError`）。セルへの貼り付けで、コード 2 か所の `\` が `¥` に化けたため。集計より前の段（ファイルの照合、5 表の Delta 往復）は通っていた |
| 2 | 2 文字を直して成功 |
| 3 | 同じ snapshot を取り込み直して成功。件数と集計の SHA-256 は 2 回目と同じ（V06 の Fabric 分） |

## この記録で言えないこと

- V04 の Fabric 分（合成 fixture 7 ケース）と、V09 の Fabric 分（エクスポートした Notebook・データからの再現）は未実施。
- 別 snapshot を並べたときの Fabric 上の挙動。表は上書き保存で、1 つの snapshot だけを保持する。
- Fabric でなければできない分析があること。ここで示したのは、既存の集計が Fabric 上でも同じ値になること。
- EXP-001 の結論を超える新しい発見。
