# RunObservation の計測の取り決め

日々の観測記録（RunObservation、[RUN_OBSERVATION_DESIGN.md](RUN_OBSERVATION_DESIGN.md)）を数えるときの規則。誰が数えても同じ件数になることを目的にする。項目の定義は [schemas/run-observation.schema.json](../schemas/run-observation.schema.json) と設計を正とし、ここには写さない。

## 1. 観測記録で言えること・言えないこと

- 観測記録は、どの構成で何件の作業が行われ、どう終わったかの観察件数である。構成の優劣の根拠にしない
- 記録の作業は難度・規模・担当がそろっておらず、T0 には確認役がいないので見落としを数えられない。件数や手戻り数を構成間で比べて「T1 が良い」などと結論づけない
- 構成の比較は、事前登録した実験（[EXPERIMENTS.md](EXPERIMENTS.md)）で行う。観測記録は、実験の仮説や候補を探す材料にとどめる

## 2. 集計対象

- 対象は store 直下の `<store>/<project>/<observationId>.yaml` だけ。それより深い・浅い位置の YAML は数えない。`run_observation.py sum` はそうしたファイルを `warning: not counted ...` として出す
- validator を通らない記録は数えない（`sum` は `skipped invalid` として出す）
- `observationId` は store 全体で一意とする。`run_observation.py save` は、同じ `observationId`（ファイル名または記録内の `metadata.observationId`）が store のどこかにあれば保存を拒否する。store に読めない・解析できない YAML が 1 件でもあれば、重複を確かめられないので、パスと理由を示して保存を拒否する（記録は書き込まない）。`sum` は集計対象の記録に重複があれば該当パスを示して終了コード 1 で止まり、表を出さない。重複は件数を出す前に解消する。`sum` に `--store` を複数渡したときは、store を横断して同じように確かめる

## 3. 期間で数えるときの基準時刻

- 期間（「ある日時以降」など）は記録の `endedAt` で判定する。ファイルの更新時刻（mtime）は、コピーや再保存で変わり再現できないので使わない
- `endedAt: unknown` の記録は期間に入れられないので、「判定不能」として別に件数を出す（`sum` の `endedAt unknown` 行）。期間内に含めたり、除外して黙って捨てたりしない
- 新しい記録では `endedAt: unknown` を避ける。`run_observation.py save` は既定で拒否する。ほかに確かな終了時刻がなければ保存する時刻を入れる。終了時刻を本当に決められない場合（過去の記録の取り込みなど）だけ `--allow-unknown-ended` を付ける
- 時刻は記録の時差表記を保ったまま比較する（JST の区切りは `+09:00` で書く）

## 4. 除外条件

次に当たる記録は、集計に入れる前に除外し、除外した件数と理由を集計と一緒に示す。

- 動作確認・試験用に作った記録（実際の作業がない）
- 同じ作業を重複して記録したもの（同じ PR・同じウェーブ）
- validator を通らない記録

除外は記録ファイルを削除・書き換えずに、集計側の一覧で行う。

例外として、validator の定義変更で無効になった記録（例: same-session の助言だけで `independentReview: 'yes'` とした記録）は、Human の承認のうえで記録を直す。直すまでは `skipped invalid` として件数を別に示し、集計には入れない。

## 5. 記録単位の変化（2026-10-23）

2026-10-23 を境に、記録の単位が変わった。それより前は 1 件が複数の作業をまとめたウェーブを指すことがあり、以後は作業の区切り（PR の merge・close、Human 判断待ちなど）ごとに 1 件を記録する。前後で 1 件の重さが違うので、2026-10-23 をまたいで件数を合計・比較しない。またぐ場合は前後を別の表に分ける。

## 6. 集計時の正規化

- `reviews[].decision` は自由文字列のまま保存し、集計で次の正規値に寄せる。対応は `scripts/validate_run_observation.py` の `DECISION_ALIASES` を正とする

  | 正規値 | 受け付ける別名 |
  |---|---|
  | `approve` | `approve`、`approved`、`merge-ok` |
  | `changes-requested` | `changes-requested`、`changes-required`、`request-changes` |
  | `comment` | `comment`、`comments` |
  | `unknown` | `unknown` |

  これ以外の値は `other` に数え、validator が警告を出す。新しく書く記録は正規値を使う
- `topologyBasis.independentReview: 'yes'` は、`separate-session` / `separate-model` / `human` の `role: advisory` レビューが 1 件以上あるときだけ許す。`same-session` の助言だけの記録は `no` とする

## 7. 任意項目

次の項目は任意で、ない記録は「未記録」として数える（`unknown` とは区別しない）。比較に使う場合は、記録がある件数を分母と一緒に示す。

- `interruptionKind`: `outcome: interrupted` の中断の種類。`interrupted` で欠けていると validator が警告する（エラーにはしない）
- `rework.triggers`: 手戻りのきっかけ（`dat/v1alpha2` では非推奨）
- `rework.sources`: 手戻りの出どころ別の回数（`dat/v1alpha2` のみ）。集計での扱いは [設計 §5.5.8](RUN_OBSERVATION_DESIGN.md#558-記録の扱い集計の分母)
- `taskDifficulty`: 作業の難度。構成を選ぶ前に記録する（結果を見てから付けない）
- `model[].effort`: モデルの Effort
- `usage.totalTokens` / `usage.costUsd`: token 数と費用。分からなければ `unknown`

## 8. 記録の偏り（`sum` の `record coverage` 節）

`run_observation.py sum` は終わりの注意書きの直前に `record coverage` 節を出し、集計結果がどの記録に偏っているかを示す。分母は validator を通った記録の件数で、`denominator:` 行に invalid の件数と一緒に出す。期間と `apiVersion` では分けない。

- プロジェクト別の件数と割合。1 つのプロジェクトが大半を占めるなら、他の表もそのプロジェクトの傾向を強く映す。プロジェクト × 構成の件数は最初の表で読む
- `endedAt: unknown` の割合（期間に入れられない記録、§3）と `taskDifficulty` が未記録または `unknown` の割合（難度をそろえて比べられない記録、§7）
- `apiVersion` 別の件数。手戻りの出どころの表にどの記録が入るかは [設計 §5.5.8](RUN_OBSERVATION_DESIGN.md#558-記録の扱い集計の分母) による

どれも記録の偏りを示す観察値で、構成の優劣の根拠にしない（§1）。全期間の合算なので、2026-10-23 をまたぐ件数の読み方は §5 に従う。
