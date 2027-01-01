# EvoHatch の合成実行を DAT から再検証する

[#481](https://github.com/s977043/dynamic-agent-topology/issues/481) の反復検証に向けた小規模な対照。仮説は、固定した EvoHatch のコードと公開合成入力で別プロセスを2回起動すると、両方が期待値を満たし、実行IDを除いた結果と順序付きイベントが一致すること。

Python 3.12、Git、tar を使用する。

```sh
python3.12 experiments/evohatch-replay/check.py --fetch
```

`--fetch` は公開コミットを一時リポジトリに取得して検証し、終了時に一時ファイルを片付ける。Git の対話入力は不要。ネットワーク接続は固定コミットの取得に使用する。取得済みの環境では、checkout を渡せばオフラインで実行できる。

```sh
git clone https://github.com/s977043/EvoHatch.git ../EvoHatch
git -C ../EvoHatch checkout --detach f4d2532c304da18f13a4dfb8957bdbd0f3c16e91
python3.12 experiments/evohatch-replay/check.py ../EvoHatch
```

検証器は Git の置換参照を無効にして指定コミットから実行ファイルと入力を展開し、公開の mock registry を使って2回起動する。出力の JSON には実行ID、入力ハッシュ、Python 版、比較結果が入る。一致と期待値を満たせば終了コード0、観測差や期待値不一致は1、版違いや実行エラーは2。

Python 3.12.14 で、固有の実行IDを持つ2回がそれぞれ `review_passed`。根拠IDは E3、探索3ステップ、mock 呼び出し6回で、23イベントは順序も含め一致した。これは単一の合成タスクでの決定論的な反復であり、実モデルの安定性、実環境での隔離や副作用、構成間の優劣は未測定。

負の対照は、合成証拠 E3 に追加した句を採点の必須語句に指定する。mock の回答にこの句が含まれないため、候補の棄却イベントと `inconclusive` の終了を期待する。検証器が終了コード0を返すには、元の2回の一致に加えて、この棄却の確認も必要。

出力の `trace_sha256_by_run_id` は正常2回と負の対照それぞれの JSONL 原本バイトの SHA-256。各トレースの末尾に終了イベントが一つだけあり、状態・呼び出し数・mock の入出力トークン数がサマリーと一致する場合に検証を続ける。一時トレースは終了時に片付けるため、ハッシュだけから元のトレースは復元できない。

原本を後から照合する場合は、`--evidence-zip` に新しいファイル名を渡す。

```sh
python3.12 experiments/evohatch-replay/check.py --fetch --evidence-zip evohatch-evidence.zip
```

ZIP 内の `report.json` は標準出力と同じ判定を含む。各実行の `result.json` の `run_id` を引いて、同じディレクトリの `trace.jsonl` の SHA-256 を `trace_sha256_by_run_id` と照合できる。正常・対照の合成入力と mock registry も同梱する。保存先の親ディレクトリにはハードリンクが使えるファイルシステムを指定する。ZIP は書き込みを完了してから保存先に配置し、既存 ZIP は上書きせず終了コード2を返す。3実行の証跡が揃った時点で保存するため、途中で起動や検証に失敗した場合は標準エラーを確認する。

ZIP を受け取った側は EvoHatch を起動せずに照合できる。

```sh
python3.12 -B experiments/evohatch-replay/verify.py evohatch-evidence.zip
```

入力3件とトレース3件の SHA-256、実行ID、結果と終了イベントの対応を確認する。照合に成功すると終了コード0と、件数・実験の合否（`experiment_passed`）を含む JSON を返す。実験に失敗した記録でも証跡が整合していれば終了コード0で、`experiment_passed` は false になる。欠落・重複・不一致は終了コード2を返す。この確認の対象は ZIP 内の整合性。採点の再実行や、信頼済みの外部ハッシュ・署名による出所確認は別途必要。

照合器の回帰テストは `python3.12 -B experiments/evohatch-replay/test_verify.py` で実行できる。テスト内で最小の合成 ZIP を作るため、EvoHatch の checkout やネットワークは不要。

自動処理で実験の合格も必須にする場合は、`verify.py --require-pass evohatch-evidence.zip` を使う。照合に成功して実験も合格なら終了コード0、証跡が整合した実験失敗なら同じ JSON を出力して終了コード1、証跡の欠落・不一致なら終了コード2を返す。
