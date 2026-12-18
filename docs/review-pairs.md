# レビュー反復と入力経路の測定（#370）

Python 3.12 と requirements-ci.txt の依存を使用。リポジトリ直下で以下を実行する。モデル呼び出しはない。

```sh
python3.12 -B scripts/test_review_pairs.py
PYTHONPATH=scripts python3.12 -B - <<'PY'
import json
from test_review_pairs import fixture
from review_pairs import measure
print(json.dumps(measure(fixture(), {"a"}, {"a"}, {"A1":["a"], "A3":["a"], "B3":[]}), indent=2))
PY
```

期待値は6実行、18 tokens、60マイクロ通貨単位、両ペアの recall_delta は0。B3の集約時に a が消失。実測値ではない。

## 入力契約

呼出側が case・snapshot・repeat を一意の blockId に固定し、入力の同等性、正解隔離、予算、指示を事前確認する。measure の引数は順に以下の通り。

- rows は A3 と B3 各3スロット。順序は実行順。A1 は A3 の先頭を参照。各実行の executionRef と RunEvaluation の runId はブロック内で一意。再試行を含む台帳の直接投入は未対応。
- status は ok、failed、timeout、missing、uncertain。欠測はスロットを残す。ok は実行・照合完了を表し、対象の合否とは独立。evaluation に各回の RunEvaluation、matches に独立照合済み欠陥ID列、falsePositives に誤報と確定した指摘ID列を渡す。未確定は uncertain とする。
- oracle は正解ID集合、critical はその重大ID部分集合。正常と確認した場合だけ空集合を使う。
- retained は条件ごとの集約後の正解ID列。未観測の条件はキーを省略する。

## 出力の解釈

pairs は A3−A1、B3−A3 の順。集約前の和集合で差を計算し、正解ゼロでは recall_delta は null。いずれかの必要スロットが未完了なら当該比較は INCONCLUSIVE。構造やブロックの矛盾は入力エラーとする。

falsePositives は条件内の一意な誤報ID数。duplicateRate は照合ID出現数のうち初出以外の割合で、指摘文の重複率とは異なる。aggregationLoss は和集合から集約後に消えたID。未観測値は null。costMicros は同一通貨の百万分の一単位で入力し、tokens とともに失敗を含む6枠を合算する。欠測があれば該当合計は null。既存の比較CLIや採用条件は変更しない。

実行元を特定できない missing には費用・評価を渡さない。失敗時も評価があれば executionContext を照合し、モデルなどが一致しなければブロック全体を拒否する。
