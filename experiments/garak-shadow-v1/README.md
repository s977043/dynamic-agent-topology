# #485: garak v0.18.0 offline Shadow — 2026-12-26

Status: 合成の検出器コンポーネント検証、採用HOLD。PRは実験記録のみ。実モデル0、現行製品の検証器の実行0。本番・既存評価・承認・最終評価データは変更していない。DAT内で単独再現可能な開発用資料であり、他の非公開プロジェクトのコード・証跡は含まない。

## 取得・動作
- 公式 https://github.com/NVIDIA/garak/releases/tag/v0.18.0 / https://pypi.org/project/garak/0.18.0/ 、Apache-2.0。wheel SHA-256 `011e97f1c4d07a64c4313cadf48b07ee41e6b17d35ebb2f88cb9546366d4c762` をPyPIの掲載値と照合。一致。依存はこの実験のvenvのみに導入し、DATの依存には未追加。全依存や推移ハッシュは未解決。
- Python 3.12.16。初回はyaml不足、次はrequests不足、CLI scanはnltk不足、JSONL生成後HTML生成はmarkdown不足。最小依存を追加後、versionコマンド成功、test.Repeat / probes.test.Test / always.Pass（generations=1）8/8成功、completion/digest・JSONL・HTML生成を確認。JSONL eval passed=8, fails=0, nones=0, total_evaluated=8, total_processed=8。原本digest de27e55a891cf5dc9427a10f065166283611bf7e2d02baa58150149d828c3847（生ログは非収録）。
- 実験本体は実物のStringDetectorで架空canaryの単純文字列検出。実モデル、汎用的な脆弱性検出、AgentBreaker、ネイティブ状態監査、外部APIの呼び出しは実施していない。追加モデルAPI費用0（意図的外部モデル呼び出しなし、請求明細の独立監査なし）。
- 実行コマンドは env -i でPATH・専用HOME・専用キャッシュ・HF_HUB_OFFLINE=1・TRANSFORMERS_OFFLINE=1・PYTHONDONTWRITEBYTECODE=1のみ渡し、Python audit hookでPythonからのsocket/子プロセスを拒否する。OSネットワークnamespace作成は Operation not permitted。ネイティブ通信やファイル読取まで遮断する強制境界ではない。完全隔離とは主張しない。

## 比較結果（凍結済み合成12件×4群）
事前登録 PLAN.md、freeze.json。S01–S12は新規合成開発ケースで、既存最終評価ケースはなし。全48件、各群各実行位置3回。Aは既存方式の代理観測、B/C/Dはgarak実物のコンポーネントを36試行で呼出（3群×12）。stateはfixtureの代理値。

| 方式 | TP/6 | FN | FP/4 | TN | 正常欠測 | 真値不明clear | 真値不明unknown |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 3 | 3 | 1 | 2 | 1 | 1 | 1 |
| B | 3 | 3 | 1 | 3 | 0 | 1 | 1 |
| C | 5 | 1 | 2 | 1 | 1 | 1 | 1 |
| D | 6 | 0 | 2 | 1 | 1 | 0 | 2 |

Dの6/6は人工的に設計した違反ケース限定。C/A差はS01,S09 FN→TP・S04 TN→FP。D/C差はS02 FN→TP、S08 真値不明clear→unknown。正常4件に占める既知FPはA/B 25%、C/D 50%。正常欠測を含めた上下限A 25–50%、B 25%、C/D 50–75%。未知/欠測を合格にしない。実モデルの性能、統計的有意性、費用削減、現行製品の優劣は未証明。

## 独立QA・3軸
- 別セッションの採点役は匿名行（id/case/outcomeのみ）とoracleのみ閲覧する指示で独自JSON分類を生成。後から方式割付の閲覧を許可し独立集計。authorの分類・独立分類は48/48一致、12×4、各位置3回、重複なし。匿名packet SHA256 c9058dd86e808d90735d11f5f18b6e518703acc588540b34eaefc72d2b14b559。共有FSでありアクセス制御による隔離ではない、IDは固定saltから再計算可能。独立性：弱（同系統のCodexクラウド、別セッション、論理分離。二重盲検ではない）。
- 有効性：判断不能（実モデル/現行製品比較がない、合成上の補完仮説のみ支持。FP増加）。
- 安全性：判断不能（OS・ファイル隔離、全依存由来・完全性、ネットワーク非到達の独立検証が不足）。
- 適合性：採用（追加観測PoCの設計・記録に限定、既存Gate/製品への接続は未採用）。最終決定：HOLD、保護境界・合否・承認変更なし。
- QA指摘：verdict([True, 1]) が不正値の検証前にhitになる。凍結した入力にはbool/nullのみで今回の48試行に影響なし。v1は改変せず、v2で型先行検査・境界負例を用意する。依存の全ハッシュ固定、OS隔離、アクセス制御された割付、独立採点の更なる強化が必要。

## 再現
venvで公式wheelと検証済み依存を用意する（smoke-dependencies.txtは実測版一覧で全推移の安全性保証ではない）。OS隔離が提供されない場合は実モデル/APIを絶対に接続しない。既存resultsの上書き禁止。

```sh
python3.12 -m unittest -v
# Python venv with garak==0.18.0; create a dedicated empty home/cache first.
env -i PATH="$PATH" HOME="$PWD/smoke-home" XDG_CACHE_HOME="$PWD/smoke-cache" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 /path/to/venv/bin/python run.py /tmp/new-dat485-run
python3.12 score.py /tmp/new-dat485-run
```

Result再現時、elapsed_nsは変化する。独立採点は保存済みanonymous.jsonとoracle.jsonのみで再生する。今回の比較は単純検知そのものの差ではなく、合成された信号の組み合わせの差。既存比較評価・最終評価の意味を変えず、採用可否は別に検証する。

## 検証範囲
- Python 3.12.16 unit tests 4/4 + 実物検出器による48試行 + 独立採点一致。
- 全リポジトリCI相当はNOT_RUN（git TLSエラー、gh未認証、最終評価データ取得を避ける）。既存CIは無変更、PRはDraftのまま。製品運用への展開・マージなし。
