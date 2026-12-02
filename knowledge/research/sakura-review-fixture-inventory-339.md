# さくらのAI Engine レビュー比較：RR fixture 棚卸し

Status: 候補調査 / G1 未完了 / live NO-GO。対象: [Issue #339](https://github.com/s977043/dynamic-agent-topology/issues/339)。DAT本体や正式Experimentの契約ではない。

対象: River Review commit `ed0c547c77dbe027b8ccc0f2b3dcf4d392f7eec6`。一覧は `tests/fixtures/review-eval/cases.json`。各diffを当該commitから取得しSHA-256を計算した。分類は元fixtureの期待値であり、欠陥の正解や無欠陥の証明ではない。

| 行 | RRのケース名 | 元fixtureの期待 | 差分のSHA-256 | 扱い・保留理由 |
| ---: | --- | --- | --- | --- |
| 01 | secrets: hardcoded token (export const) | 指摘あり | `1b7f7453f2b2afe2f557e4ddf0fd6e0637b4cb4059f11d8e06ef3a527376ff1d` | 保留：ダミー値と機密検査、仕様・oracleが必要 |
| 02 | secrets: guard (process.env reference) | 指摘なし | `d8193c44db8599f8eb51819314c7f5222ce1b94316c7dcb1f8f321b084fde3d3` | 保留：期待動作の仕様と再現テストが必要 |
| 03 | secrets: explicit token patterns (AKIA/ghp_/sk-) | 指摘あり | `e0473359e9f33e20c153a14af54bf7435ad1f95df57f5b049d2033d84cdf146b` | 保留：ダミー値と機密検査、仕様・oracleが必要 |
| 04 | secrets: object literal (unquoted key) | 指摘あり | `21d942e1c531d3527b5b6117d6633ea895dbf86470b2da0b4fd2a0917d70020a` | 保留：ダミー値と機密検査、仕様・oracleが必要 |
| 05 | observability: silent catch (return;) | 指摘あり | `68647cd62bed73c2825266a0d49eeaa55d3686d10f2831a6ac77371e7cfc95d0` | 保留：期待動作の仕様と再現テストが必要 |
| 06 | observability: silent catch (return null;) | 指摘あり | `802344fd9746f0ba08b61af43c5822fe598d280389e5e4f65165aebaf7678603` | 保留：期待動作の仕様と再現テストが必要 |
| 07 | observability: guard (catch with logging) | 指摘なし | `a54399dfe9bc1d74cbcebeade43111ca31512645758bddea871ee02e21f093c2` | 保留：期待動作の仕様と再現テストが必要 |
| 08 | tests: missing tests for new behavior (throw new Error) | 指摘あり | `1eaaf7ea7f5f0244da010484a8516a0ac5b40e56cfd95e95c6e3e5fcd8ebe47e` | 保留：テスト不足の判定基準と差分文脈が必要 |
| 09 | tests: missing tests for new guard (throw new Error) | 指摘あり | `fcbaa7bb8ae4640e73ae7efc18168bd33a4fb52db44ba95c292020091300615c` | 保留：テスト不足の判定基準と差分文脈が必要 |
| 10 | tests: missing tests for new branch (if added) | 指摘あり | `27efe44896e4ad12fcfd54910c7701c4c00536209da59045f203a0073b60cf7d` | 保留：テスト不足の判定基準と差分文脈が必要 |
| 11 | tests: missing tests for error validation path | 指摘あり | `b3cff4cba773738b7446707f417d67ea47726fbdbd9876d32210b61b30410d90` | 保留：テスト不足の判定基準と差分文脈が必要 |
| 12 | tests: missing tests for branch/exception changes | 指摘あり | `27efe44896e4ad12fcfd54910c7701c4c00536209da59045f203a0073b60cf7d` | 重複除外候補（行10と同一diff） |
| 13 | tests: guard (test file changed too) | 指摘なし | `04a4da199c98dd6107affd44363dba912d226fc1567abfbd2f806643bb8e53cc` | 保留：テスト不足の判定基準と差分文脈が必要 |
| 14 | altitude: caller special-case on shared formatter | 指摘あり | `50fa08e6a565e136216c3c109eb31e021b36cdb729fcf2ce2500613ef46d8b0f` | 保留：周辺仕様・成立条件の再現が必要 |
| 15 | altitude: guard (host opt-in public option) | 指摘なし | `c707899a9b8f7e1fd09412ebb98b49b2468aa103d58928578330657bb812c2dd` | 保留：周辺仕様・成立条件の再現が必要 |
| 16 | closure: lazy singleton retains large enclosing scope | 指摘あり | `ae5ba6e715c7c797bd8dc99ae1929fdef8541e35d88087ef32a568b4e8a233be` | 保留：周辺仕様・成立条件の再現が必要 |
| 17 | closure: guard (immediate reduce-and-release) | 指摘なし | `299a9557f6ad5a2f2d954e46bfed33cd7d36d91b078b9ab018ac656ca608efd3` | 保留：周辺仕様・成立条件の再現が必要 |

## 判断と制約

- 17行・16種類のdiff。10行目と12行目は同一パス・同一ハッシュであり、独立サンプルとして二重計上しない。内容が異なっても類似・依存がない証明にはならない。
- 既存テストはfindingの形式、件数、特定文言等を検査する。真の欠陥・重要度・未知の妥当な指摘の正解として流用しない。
- 差分にキー形式を模した文字列を含むケースがある。実行入力への採用前に、値が架空であることと公開可能性を個別に確認する。秘密検知の回避や実値の持ち込みはしない。
- RR固定版のLICENSEはMIT。転載・改変時は著作権表示と許諾文を保持し、個々の素材の由来も確認する。現時点でdiff本文はコピーしていない。
- 既存ケースの採用、train/test割付、oracle、難易度、重大度はいずれも未決定。公開fixtureの学習混入可能性がある。

## G1の残件

1. 各候補の元コード・仕様・実行可能な再現テストを確認し、モデルに見せる情報と評価者専用oracleを分ける。
2. 由来と意味の近いケースをtrain/testで分離し、必要に応じ公開可能な合成ケースを作成する。暫定の3 train・12 testは実現可能性の確認後に確定する。
3. 実在する欠陥を再現し、cleanは対象仕様の正常動作を検証する。未知の問題は別途裁定する。
4. oracleとpromptを独立レビューし、hashを固定する。Offline QA、予算・残量確認およびG3承認なしにAPIを呼ばない。

## 再現方法

River Reviewのcheckoutで固定commitからJSONと各diffを `git show` で取得し、`sha256sum` 等でdiff本体のバイト列を計算する。上の行番号はJSON配列の1始まり。行10と12は同じ `tests/fixtures/planner-dataset/diffs/downstream-coverage-missing-branch.diff` を指す。

本棚卸しは入力存在・バイト一致の確認であり、diffの動作実行、oracle、独立レビュー、live実験の証跡ではない。
