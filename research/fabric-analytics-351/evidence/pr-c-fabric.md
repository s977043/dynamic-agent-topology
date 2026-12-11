# PR-C Fabric 実行の記録（2026-12-11）

W06 は Owner の承認（2026-12-11）で開始した。送ったのは、承認済み許可リスト `0.2.0` を通した snapshot 5 ファイルと `scripts/aea_analyze.py`、[fabric/v08_run.py](../fabric/v08_run.py)（V06 用の合成データ 2 行を含む）だけ。

独立レビュー（Codex）の第1回は必須 3 件・推奨 2 件（changes requested）。以下は、その指摘を直したコード（`d99b25a`）で実行し直した結果。

## 送信前検査（ローカル、Python 3.12.13）

[実測] `tests/test_fabric_upload.py` は exit 0、`23/23 checks passed`。`fabric/prepare_upload.py` は各ファイルを 1 回だけ読み、基準 commit から抽出し直した内容とバイト単位で一致する 5 ファイルだけを受け付ける。次の 12 件はどれも exit 2・出力なしで拒否した。この負例は Fabric に送っていない。

- ファイル: 許可リスト外の合成ファイル、表の欠落、フォルダの symlink、表の symlink、別の snapshot ID
- 内容: 値の改変、フィールドの追加、合成の `run_kind`
- `ingested_at`: 文字列の混入、タイムゾーンなし、別のタイムゾーン、存在しない日付

例外は `ingested_at` の値だけ。抽出器が書く UTC の形式なら、どの時刻でも通る。

## Fabric での実行（Notebook、PySpark）

環境: 試用容量、Spark 4.1.1.5.5.20261008.1、Python 3.13.11。合成データとは別の Lakehouse を使った。

[実測] 次は実行ログに値または判定が出ている。

| ID | 確認したこと | 結果 |
| --- | --- | --- |
| V08 | 取り込んだ 6 ファイルの SHA-256 | 送信前に計算した値と一致 |
| V08 | 5 表の列名・型・null の可否 | 宣言した定義と一致（snapshot 13 列 / run 37 / attempt 10 / pair 28 / decision 11） |
| V08 | Delta から読み戻した全行 | 送ったファイルと一致（1 / 18 / 3 / 18 / 9 行）。`1`・`1.0`・`true`・null・キーなしを区別して比べた |
| V02 | Delta の行だけから計算した集計 | JSON 全体の SHA-256 がローカルの `aea_analyze.py` の結果と同じ（`68e827d33075af29b073ef1ff9ca83b1e2721c4234a4ad8e711dec584790ed74`）。18 件版 9 ペア・平均 token 比 2.206354806778199、16 件版 8 ペア・2.2198702433841073 |
| V08 | SQL の集計 | T0 は 9 件・平均 68022.0 token・44540.1 ms、T1 は 9 件・150080.7 token・55777.8 ms で、Python の集計と一致（相対 1e-9） |
| V06 | 同じ snapshot の再投入 | 置き換えずに終了。5 表とも版は 1 のままで、件数・digest・出典・集計が不変 |
| V06 | 値を 1 つ変えた同じ ID の snapshot | 拒否（`existing rows differ; not replaced`） |
| V06 | 合成データの表を並べる | 実測の 5 表と集計は不変 |
| V07 | run・pair・attempt・decision の出典 84 件 | すべて snapshot の出典一覧 40 件にある。出典一覧と git の blob の照合はローカルで行った（[記録](pr-b-local.md)） |

ローカルの `aea_analyze.py` の結果は、正本 2 本の全キーと一致している（V02、[記録](pr-b-local.md)。この日に再実行して `122/122`）。SHA-256 が同じなので、Fabric の集計も V02 の一致表を満たす。

Delta の表では、`snapshot` の構造化列（`sources`・`experiment_spec`・`curated_seed`）を JSON 文字列で、`ingested_at` を timestamp で持つ。

値は Notebook の画面から読み取った。実行ログ:

![Fabric Notebook の実行ログ](v08-log.png)

18 件版の図（`*` は T0 と T1 で環境が異なるペア）。16 件版の図は作っていない:

![T1 / T0 の token 比](v08-chart.png)

## 実行の経過

| 回 | コード | 結果 |
| --- | --- | --- |
| 1 | `2d2c34c` | 失敗（画面の表示は `JSONDecodeError`）。実施者の調べでは、クリップボードへのコピーでコード 2 か所の `\` が `¥` に化けていた |
| 2・3 | 同上（2 文字を直した） | 成功し、集計の SHA-256 は上と同じ。ただし行の照合が `1` と `1.0` を区別せず、再投入は上書き保存だった（レビューの指摘）。このときの表（`aea_` で始まる）は Lakehouse に残っている |
| 4 | `d99b25a` | 成功。本書の結果。表は `pilot_` で始まる |

## この記録で言えないこと

- V04 の Fabric 分（合成 fixture 7 ケース）と、V09 の Fabric 分（エクスポートした Notebook・データからの再現）は未実施。
- 実測の snapshot を 2 つ、同じ表に並べたときの Fabric 上の挙動。確かめたのは、合成データを別の表に置いた場合だけ。
- Fabric でなければできない分析があること。ここで示したのは、既存の集計が Fabric 上でも同じ値になること。
- EXP-001 の結論を超える新しい発見。
