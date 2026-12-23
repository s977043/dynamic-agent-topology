# 公開修正の時系列再生（P0-8〜10、観測専用）

DAT #445 の補足実験。ランタイム、承認、既存QA、CI、最終評価には接続しない。#445 の合成4比較と本実験の正常系5検査は異なる。既存の検査を置換しない。

## 出典と仮説

[more-itertools](https://github.com/more-itertools/more-itertools) の公開修正を目的抽出。2026-10-01 00:00 UTC より前にマージされた [#1153](https://github.com/more-itertools/more-itertools/pull/1153)（Issue #1152、空範囲）、[#1270](https://github.com/more-itertools/more-itertools/pull/1270)（非正の上限）、[#1279](https://github.com/more-itertools/more-itertools/pull/1279)（偽と評価される例外）を過去履歴とした。PR作成・マージ日は timeline.json。分割後の5件はすべて10月以降の起票。別APIで同種の誤りが生じた例で、同一バグの再導入とは限らない。

全10枠で5つの正常系検査を維持。Aは追加なし。Bは直近の誤りと同じ分類に2検査、Cは古い2分類に各1検査。Dは履歴外の大きな整数も含む全5検査。BがCより多く検出するかを調査した。#445の循環置換を今回は古い履歴での同数選択に変更。正解に当たるPR番号は集計だけで使用する。

|修正PR|関連Issue|対象|検出群|
|---|---|---|---|
|[#1309](https://github.com/more-itertools/more-itertools/pull/1309)|[#1308](https://github.com/more-itertools/more-itertools/issues/1308)|bucket の validator|B,D|
|[#1311](https://github.com/more-itertools/more-itertools/pull/1311)|PR本文で#1309参照|all_unique の key|B,D|
|[#1342](https://github.com/more-itertools/more-itertools/pull/1342)|PRのみ|chunked_even のゼロ指定|C,D|
|[#1338](https://github.com/more-itertools/more-itertools/pull/1338)|[#1336](https://github.com/more-itertools/more-itertools/issues/1336)|replace の空入力|C,D|
|[#1345](https://github.com/more-itertools/more-itertools/pull/1345)|[#1344](https://github.com/more-itertools/more-itertools/issues/1344)|numeric_range の巨大長比較|D|

## 実測

各PRのbaseで対象検査が失敗しheadで成功した場合に検出。各群の必須50比較は全て成功。対象外の検査は同じペア内で変化なし。初回はマージ結果を使い #1338 で4項目が変化したため除外し、全件をbaseとPR headの比較に統一。#1338 と #1342 のbaseは共通で10枠9版。未実行は成功に含めない。対象外の未修正異常は measured.json に残す。

|群|検出/全5件|対象検査実施数|対象の修正後失敗|追加比較|1枠の中央値 μs|
|---|---|---|---|---|---|
|A|0/5|0|該当なし|0|7.05|
|B|2/5|2|0/2|20|8.41|
|C|2/5|2|0/2|20|9.57|
|D|5/5|5|0/5|50|13.83|

Python 3.12.16。各版で順序を固定シードで入れ替え100回×31ブロック、1回あたりの経過時間の中央値を取り、10枠の中央値を記載。判定一致確認を含む。取得、起動、読み込みを除く。モデル・有料API呼出しなし。CPU料金は単価未取得。カウントは論理比較数で反復を含めない。

**採用保留。** 時系列で分類履歴を分離したが、評価PRを見て課題と検査を設計した事後分析。各対象専用の検査があり、群ごとの対象数に結果が依存する。予測精度、一般の誤報率、実運用費削減を推定できない。次は検査群と分類器を事前固定し、未観測期間の全変更（正常例を含む）で評価する。

## 再現

このディレクトリで python3.12 -m unittest を実行すると保存済み結果を検証できる。実測には次の手順で信頼済みの上流ソースだけを別環境に用意する。上流のコードを実行するため、隔離した環境で実行する。pins.json は同一性の検査用。上流コードは同梱しない。

```sh
set -eu
work=$(mktemp -d)
git clone --no-checkout https://github.com/more-itertools/more-itertools.git "$work/upstream"
python3.12 - "$work" <<'PY'
import json, pathlib, subprocess, sys
root = pathlib.Path(sys.argv[1])
for key, pin in json.loads(pathlib.Path("pins.json").read_text()).items():
    repo = ["git", "-C", str(root / "upstream")]
    ref = pin["ref"]
    if subprocess.run(repo + ["cat-file", "-e", ref]).returncode:
        subprocess.run(repo + ["fetch", "origin", "refs/pull/" + key.rstrip("preost") + "/head"], check=True)
    target = root / key / "more_itertools"
    target.mkdir(parents=True)
    (target / "__init__.py").touch()
    for name in ("more.py", "recipes.py"):
        (target / name).write_bytes(subprocess.check_output(repo + ["show", ref + ":more_itertools/" + name]))
PY
python3.12 replay.py "$work" > "$work/result.json"
```

独立QAで全290判定の再実行一致を確認。時間は環境で変わる。
