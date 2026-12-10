# PR-B ローカル検証の記録（2026-12-11）

[実測] Python 3.12.13、`requirements-ci.txt` の固定版。Fabric・クラウドへの送信はしていない。

| コマンド | exit | 出力 |
| --- | --- | --- |
| `tests/test_local_pipeline.py` | 0 | `118/118 checks passed` |
| `scripts/aea_extract.py --out <リポジトリ外>` | 0 | `state: written`、snapshot 1 / run 18 / attempt 3 / pair 18（9 ブロック × 2 スコープ）/ decision 9 |

- 取り込み元: `d7586e399583fa822c7ba061731bc7715f0ef4b7`。許可リスト `0.2.0`、変換 `1.0.0`
- `snapshot_id`: `snap-bc59d2418df9c95b`
- `stable_input_digest`: `bc59d2418df9c95b63c7959624497d742af583dc0deedbf97b22260010ebc84b`

| ID | 確認したこと | 検出できた異常 |
| --- | --- | --- |
| V01 | 正本の監査 4 本が exit 0。run 18 件が重複なく元データと対応し、比較できるペアは 18 件版で 9、16 件版で 8 | run の欠落、別 run の複製、symlink、未知のフィールド（重複キー・merge キー〔`<<` と `!!merge` タグ〕で隠れたものを含む）、許可外の値、別 commit |
| V02 | `summarize_experiment.py` と `compare_paired_blocks.py` の全キーが、18 件版・16 件版とも一致 | 整数の変更、型の変更、1e-8 のずれ、キーの追加、null の 0 化、シナリオをまたいで曖昧な除外 ID |
| V04 | 合成 fixture 7 ケースで、分析側の出力が `compare_paired_blocks.py` の全キー（null の理由・集計対象を含む）と一致し、比較可否と理由コードが `expect.json` と一致 | 各ケースの異常 |
| V06 | 再投入で全ファイルがバイト単位で不変。合成 snapshot を並べても実測側は不変。書き込み途中の失敗では何も残らず、次の実行で書ける | 同じ ID で行が違うものは置換せず拒否。原本・seed 投影・許可リスト版の変更は別 snapshot |
| V07 | run・pair・attempt・decision の全行・全列が、抽出コードを使わずに組み立てた期待値と一致（run は元の blob、pair は正本の比較結果、decision は `DECISION.md`、attempt は人手で読んだ原記録）。各行の `snapshot_id` から snapshot 行、基準 commit、取り込み元一覧の path・blob まで辿れる。snapshot 行も全列を照合し、`sources` の全 40 件（path・blob・分類）と `stable_input_digest` の全桁はデータ辞書の定義から組み立て直した。`ingested_at` は書き出し時刻なので対象外 | 5 表の任意の 1 列、digest の 17 桁目以降、取り込み元の分類・blob の改変と 1 件の欠落 |
| V09（ローカル分） | 書き出した表と `aea_analyze.py` だけをリポジトリ外に置き、環境変数なし・外部パッケージなしで V02 と同じ結果を再現 | 別 snapshot・合成の run 行の混在、行の欠落・重複 |

独立レビュー（Codex）の PR-B 第1回（必須 5 件・推奨 2 件）、第2回（必須 2 件）、第3回（必須 1 件）を反映した後の結果。**再レビューで必須指摘がなくなるまで、W06 の開始根拠にしない**（[PLAN.md §5](../PLAN.md)）。

## この記録で言えないこと

- Fabric 上で同じ結果になること（V08、V09 の Fabric 分は未実施）。
- EXP-001 の結論を超える新しい発見。ここで示したのは既存の集計の再現。
- 許可リストの外にあるデータの安全性。出力には UUID と絶対パスの検査をかけたが、検査で見つかる形だけが対象。
