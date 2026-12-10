# 実接続準備と承認Gate（未承認 / live NO-GO）

Issue #339の次差分として、標準ライブラリの固定HTTPS接続層と、G3/G5の本人申告を照合するGateを準備した。**本作業で実API・疎通・実トークン読取は実施しない。** `tests/test_live_offline.py` の承認・HTTP応答・認証文字列はすべて架空のQA素材。接続層の作成やテスト成功は実行許可でもプロバイダー互換性の証明でもない。

## 入り口と権限

従来の `pilot.py run-offline` はFakeTransport以外を引き続き拒否する。`live.py` の `approval-template` と `readiness` は通信・環境変数読取をしない。`execute-live` だけが将来のOperator操作であり、準備担当Agent・CIは起動しない。`--operator-confirm-live` を省くと停止し、CI環境でも拒否する。承認は本人が別途記録するもので、Agentが値を埋めて自分を承認しない。

```bash
# 以下2つだけが準備作業用。台帳はGitの外の本人管理下の絶対パスを指定。
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py approval-template --ledger /absolute/operator-owned/sakura.sqlite
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py readiness --ledger /absolute/operator-owned/sakura.sqlite --approval /absolute/operator-owned/g3-approval.json
```

templateの未確認値はnull/falseで、実行可能な承認を生成しない。readinessのATTESTATION_VALIDは入力形式と整合性の確認であり、実際の本人承認・残量の技術的確認ではない。Git headと候補dirの未commit変更もCLIで検査する。実tokenは本人の専用プロセス環境変数 `SAKURA_AI_TOKEN` にだけ渡す。値・保管先・環境変数一覧を共有せず、引数・履歴・xtrace・Git・チャットへ出さない。本準備では設定不要。

## G3/G5の承認契約

本人が確認して記録する項目は `live.py approval-template` が列挙する。承認ファイルは台帳とは別のGit外の場所に置く。

| 項目 | 必須の意味 |
| --- | --- |
| approvalRef / operator / environment / executionId | 本人による承認記録、実行者、端末、実行の一意なID |
| reviewedHead / ciPassed / independentReviewRef | 実際にレビュー・CIを通過した同じ40桁head。値を宣言するだけでは証明にならない |
| caseAcceptanceRef | この限定的な合成ケース集合を使用する判断の記録 |
| planHash / ledgerPath | freeze・matrix・設定・preflight入力と、単一のGit外台帳への拘束 |
| allowedStages / stageLimits | G3はpreflight≤6/train≤18。G5はtest≤108のみ |
| maxTotalAttempts | 承認された累積上限（200以下）。G3候補24、G5候補132であり、200は自動承認しない |
| remainingRequests / attemptsAtQuotaCheck | 最新残量と、その確認時点のこの実行の累積消費。新しい承認の初回使用時に台帳の消費と一致が必要 |
| quotaReliable / quotaEvidenceRef / quotaCheckedAt | 表示不一致を含め残量を判断できる根拠と確認時刻。単に「-」や利用料金0円では不足 |
| freePlanConfirmed / billingConditionsKnown / expectedCostJPY | 最新の無償条件と費用が確定し、予想0円であること。未知や有料経路は拒否 |
| approvedAt / validUntil | UTC offset付き日時、未来/期限切れ拒否。候補実装は最大24時間、残量確認は最大1時間の鮮度制限 |
| publicSyntheticDataOnly | 採択済みの公開合成入力と正規化final findingsだけを送る確認 |
| trainReviewRef / burdenRuleRef / g3ApprovalRef | G5だけで必須。Train判断・採否/負担基準・既存G3承認に対応 |

G3へTestを混ぜない。G5はpreflight/Trainが全件正常終了し、Trainの最後の送信を行ったG3承認を参照し、その送信の終了後に承認された場合に限り実行できる。G5の残量確認（`quotaCheckedAt`）もTrainの最後の送信の終了より後でなければならず、Train中の残量で Test を承認しない。Trainの監査記録が壊れている場合は停止する。

残量確認は1時間で失効し送信ごとに再検査するため、Train 18件は途中で `quota check stale` により停止し得る。予約前の停止で安全側であり、残量を確認し直して新しい承認（`attemptsAtQuotaCheck` は台帳の累積数）を作れば、成功済みcallを再送せずに続きから再開できる。G3のTrain結果をTestの実行許可に読み替えない。各送信直前に期限・残量・累積/段階上限・freezeを再検査する。承認JSONはローカルの本人申告であり電子署名・身元確認システムではない。公開Issue/PR等の根拠と本人判断をOperatorが照合する。

## Operator実行手順（本人のみ、未承認の間は実行しない）

以下はOperator本人が承認後に追う手順の例で、Agent・CIは実行しない。パスは例で、台帳・承認・markerはGit外の本人管理ディレクトリ（例 `/absolute/operator-owned/sakura`、実パスに置き換える）に置く。`live.py` は `scripts/` 配下にあり、checkoutはreviewed headと一致し未commit変更がないこと。

### 1. 承認テンプレートの保存

```bash
mkdir -p -m 700 /absolute/operator-owned/sakura
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py approval-template --ledger /absolute/operator-owned/sakura/sakura.sqlite > /absolute/operator-owned/sakura/g3-approval.json
```

終了コード0でJSONが出たことを確認する（失敗時は `STOP:` 1行とexit 2）。null/falseの項目を本人が確認して埋める。G3テンプレートは `allowedStages=["preflight","train"]`、`stageLimits={"preflight":6,"train":18}`、`maxTotalAttempts=24`。`stageLimits` は `allowedStages` の各段階の固定上限と完全一致が必要。

### 2. `remainingRequests` と `quotaEvidenceRef` の埋め方

1. 承認作成の直前（1時間以内）に、さくらのクラウドのコントロールパネルでAI Engineの利用状況（無償枠のリクエスト残量・上限、料金）を表示する。画面名・項目名は確認時点の実画面に従い、そのまま記録する。
2. 残量が数値で表示される場合だけ、その値を `remainingRequests`（整数）に入れ、`quotaReliable=true` とする。readinessは1以上しか検査しないが、その承認で送る予定数（G3は24、G5は108、再承認では残りの件数）以上でないと途中で上限到達の `STOP` になるため、不足なら承認しない。`quotaCheckedAt` に表示を確認したUTC offset付き時刻を入れる。条件は `quotaCheckedAt` ≤ `approvedAt` < `validUntil` ≤ `approvedAt`+24時間で、さらに**各送信の時点で**「現在時刻 − `quotaCheckedAt`」が1時間以内であること（超えると次の送信前に `STOP`、手順5）。
3. `attemptsAtQuotaCheck` には確認時点の台帳の累積attempt数を入れる。初回は0。再承認時は、正常終了時の出力の `cumulativeAttempts`、または停止時は読み取り専用で `sqlite3 -readonly /absolute/operator-owned/sakura/sakura.sqlite 'SELECT COUNT(*) FROM attempts'` の値。
4. `quotaEvidenceRef` には、確認した画面名・項目名・表示値・確認時刻を本人が記録した場所の参照（非公開メモのIDや公開Issueコメントの URL など。トークン・アカウントIDを含めない）を入れる。スクリーンショットを公開物に載せる場合は識別情報を伏せる。
5. **残量表示が「-」・空欄・料金0円のみ等で数値の残量を判断できない場合は `quotaReliable=false` のままとし、readinessは `STOP` になる。これはNO-GOであり、推定値を入れて通さない。** サポート回答等で残量を確定できた場合だけ、その記録を `quotaEvidenceRef` に示して再判断する。

### 3. `SAKURA_AI_TOKEN` の設定（この方法に固定）

実行専用の新しいターミナルを開き、履歴を残さない設定にしてから、トークンを画面表示なしで読み込む。

```bash
zsh -f
```

```bash
unset HISTFILE
```

```bash
read -rs 'SAKURA_AI_TOKEN?SAKURA_AI_TOKEN: '
```

```bash
export SAKURA_AI_TOKEN
```

`zsh -f` は本人の設定（履歴共有・xtrace・プラグイン）を読み込まない。トークンはペーストで入力し、コマンド引数・ファイル・`.env`・クリップボード管理ツールに残さない。`set -x`、`env`、`printenv` を実行しない。このシェルでは下記の `readiness` と `execute-live` だけを実行し（readinessはトークンを読まない）、終了後は `unset SAKURA_AI_TOKEN` してから `exit` でシェルごと閉じる。トークンを他のシェル・IDE・Agentセッションに渡さない。

### 4. G3: preflight → train

手順3のシェルで、reviewed headをcheckoutしたリポジトリのルートへ移動し、`python3.12` が使えることを確かめる（`zsh -f` は `.zshrc` を読まないため、PATHに無い場合は絶対パスで指定する）。

```bash
cd /absolute/path/to/dynamic-agent-topology
```

```bash
command -v python3.12
```

各段階の前に同じ承認でreadinessを通す。`--stage` の既定値はpreflightなので、段階は常に明示する。

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py readiness --ledger /absolute/operator-owned/sakura/sakura.sqlite --approval /absolute/operator-owned/sakura/g3-approval.json --stage preflight
```

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py execute-live --ledger /absolute/operator-owned/sakura/sakura.sqlite --approval /absolute/operator-owned/sakura/g3-approval.json --stage preflight --operator-confirm-live
```

preflight 6件が全件正常終了し、応答のJSON/model/finish/usageを確認してからTrainへ進む。`execute-live` の出力は状態と件数・usage小計だけなので、各callの中身は台帳を読み取り専用で確かめる。

```bash
sqlite3 -readonly /absolute/operator-owned/sakura/sakura.sqlite 'SELECT id,state,result,usage,audit FROM preflight ORDER BY id'
```

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py readiness --ledger /absolute/operator-owned/sakura/sakura.sqlite --approval /absolute/operator-owned/sakura/g3-approval.json --stage train
```

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py execute-live --ledger /absolute/operator-owned/sakura/sakura.sqlite --approval /absolute/operator-owned/sakura/g3-approval.json --stage train --operator-confirm-live
```

### 5. Train途中で残量確認が失効した場合の再承認

`quotaCheckedAt` から1時間を超えると次の送信前に `STOP` する。成功済みcallは再送されない。

1. 台帳は消さず、そのまま保持する。
2. 手順2で残量を確認し直す。
3. 新しい承認ファイル（例 `g3-approval-2.json`）を作る。`approvalRef`・`quotaEvidenceRef`・`remainingRequests`・`quotaCheckedAt`・`approvedAt`・`validUntil` を更新し、`attemptsAtQuotaCheck` を台帳の現在の累積attempt数にする。`executionId`・`ledgerPath`・`planHash`・`reviewedHead` は変えない。
4. トークン用シェルを閉じていれば手順3と§4冒頭をやり直し、新しい承認で `readiness --stage train` → `execute-live --stage train --operator-confirm-live` を再実行する。受理後は古い承認では予約できない。

### 6. G5: test（別承認）

手順3の最後でシェルを閉じているため、G5の実行（手順5の再承認後の再開も同じ）では手順3をやり直してトークンを設定し、§4冒頭の `cd` と `command -v python3.12` を行ってから実行する。

Train全件の正常終了、Train判断と採否・負担基準の承認を得た後、Trainの最後の送信の終了より後に残量を確認して別ファイルで承認する。G5承認の差分例（他の必須項目はG3と同様に埋める）:

```json
{
  "gate": "G5",
  "allowedStages": ["test"],
  "stageLimits": {"test": 108},
  "maxTotalAttempts": 132,
  "attemptsAtQuotaCheck": 24,
  "trainReviewRef": "<Train判断の記録の参照>",
  "burdenRuleRef": "<採否・負担基準の承認記録の参照>",
  "g3ApprovalRef": "<Trainの最後の送信を行ったG3承認のapprovalRef>"
}
```

`maxTotalAttempts` は累積上限（preflight 6 + Train 18 + Test 108 = 132、200以下）。`attemptsAtQuotaCheck` は0ではなく、残量確認時点の台帳の累積attempt数（G3完走後は24。手順2の3と同じ求め方で確かめる）。0のままだと台帳の消費と一致せず `STOP` する。

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py readiness --ledger /absolute/operator-owned/sakura/sakura.sqlite --approval /absolute/operator-owned/sakura/g5-approval.json --stage test
```

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/sakura-review-pilot/scripts/live.py execute-live --ledger /absolute/operator-owned/sakura/sakura.sqlite --approval /absolute/operator-owned/sakura/g5-approval.json --stage test --operator-confirm-live
```

Test中に残量確認が失効した場合も手順5と同じく、G5の新しい承認を作って再開する。

## 通信と証跡

送信先は `https://api.ai.sakura.ad.jp/v1/chat/completions` だけ。`http.client.HTTPSConnection` と検証付きTLSを使い、proxy環境変数・任意URL・redirectを使用しない。単一送信はPOSIX実時間タイマーで330秒、応答は最大4MiB。HTTPエラー本文を読まず、認証ヘッダー・内部reasoning・raw応答を保存しない。401/403/redirect/model異常は停止。timeout/通信断はunknown、in-flightも再開時unknownとし、再送しない。429/5xxの自動retryは0回で、失敗を保持して全後続・再開を永続停止する。Operator確認なしの待機後の自動継続もしない。preflightの失敗は後続・再開を止める。

preflightはTrain素材だけの固定6送信（Q13/Q15/Q14の一次、Q13/Q15の自己再点検、Q15のVerifier）。二次probeには形式検証用の合成空findingsを渡す。このprobeは実験blockではなく品質比較・共有AのEvidenceには数えない。実応答のJSON/model/finish/usageを確認した後にのみTrainへ進む。現実に対応しているかは未観測。

preflight・Train・Testの全予約を同一SQLiteのattemptsへcommitしてから送信し、試行ID・stage・call・request hashを保持する。送信後は正常化findings、数値usage、UTC・所要時間、HTTP/finish/failure、input/prompt hashと承認参照を残す。失敗usageも保持。`live.report` はpreflightを含む消費とusage小計/欠測を表示し、品質集計の `pilot.snapshot` は指定splitと累積attemptを渡す。成功済みcallを再送しない。

実行markerはledgerと同じ場所に一意作成し、ledgerが消えた場合や、既存markerのそばで未初期化のledgerに置き換わった場合は新規として再開しない。新しい承認を台帳が受理した後は、それより前の承認（古い残量確認）では予約しない。fakeとliveは同じ台帳に混在できず、承認参照の無記録な書換え・台帳/予定集合/予約対応の破損を拒否する。本人が台帳・marker・承認を全て意図的に消去/改竄する行為まで防止する仕組みではない。

1 executionは1 reviewed head/freeze。Train後にprompt等の変更が必要ならSTOPし、旧台帳・消費を保持したまま、承認された版移行/予算引継ぎを別途設計・レビューする。新規台帳で消費をリセットしてやり直すことは許可しない。自動移行や自動oracle訂正は実装しない。

## 未達の判断

- G1: 局所再現性と、限定的feasibility/役割指示pilot用に合成15件を使えることは別セッションで確認済み。難易度/代表性/効果は未実証で、実務レビュー能力の一般化に使わない。
- G2: 接続/Gate準備（#341）のOffline QA・別セッションの独立レビュー・CIは完了し、merge済み。実API・実測は未実施。今後の接続/Gate差分は新たに独立レビューとOffline QAが必要。
- G3: 最新の残量・費用、本人Operator/端末/保存先/範囲/期限の承認が必要。表示制約で判断不能ならNO-GO。
- G5: 実preflight/Trainは未実施。protocol.yamlの提案採否・負担基準の承認、実測設定の凍結、Test別承認が必要。

この資料に実行許可・実測結果は含まれない。実APIを開始する前には実際のreviewed head/CIと未確認項目を埋めた具体案を本人へ提示する。


## 採否・負担基準の提案（G5まで未承認）

protocol.yamlに、case内平均→case間平均の既知recall差、重大recall/precision/clean誤指摘率の非悪化と、C/Bの追加価値の判定方法を記録した。負担候補はcase内3反復の論理経路平均からcaseごとの比を作り、その中央値でC/Aのtoken・時間比≤2.5、C/B≤1.25。これは文献から効果が実証された閾値ではなく、追加コストを制限するための提案である。欠測・分母0・未裁定・36 paired不足はINCONCLUSIVE。独立レビューと本人のG5承認を得るまでは最終基準ではない。現集計は自動採用判定をせず、レビューでこれらを適用する。

`summarize` のdecisionWorksheetは、case平均recall差、重大micro recall/precision/clean誤指摘率の差、case別論理token/時間平均とC/A・C/B比の中央値・欠測を出す。提案閾値を適用する独立判定者用の数値表であり、自動verdictや実行許可ではない。
