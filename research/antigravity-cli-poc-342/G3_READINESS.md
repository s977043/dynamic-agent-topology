# G3 readiness：live preflight 前の確認と承認の形式（#342）

**現状 G3 = NO-GO。** この文書と `scripts/g3_readiness.py` は、G3 の判断材料を揃える手順と、Operator 承認記録の形式を定める。`check-help`・`check-approval` は**形式検査**であり、PASS は live 実行の許可ではない。モデル起動・予算承認・起動操作は Operator（Human）専権（`docs/AGENT_HARNESS.md`）。

## 1. UNKNOWN 解消チェックリスト

実施者：**O** = Operator（人。対話CLI・契約画面・認証を伴う）、**A** = Agent（モデル非起動の読み取りのみ）。**R1〜R5・R14〜R16 は初回起動（P1）前に必須。** 不明が残れば NO-GO。live preflight で確かめる項目は §2 の P 番号。

| ID | 項目 | 確認方法 | 実施者 | 承認記録の欄 | 現状 | 不成立時 |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | 利用規約への適合 | terms §6 と呼出形態（未改変CLI・headless・認証を転用しない）、実行アカウントの種別に適用される条件、§8 選択モデルに適用される規約 | O | `terms`（account・modelTerms を含む） | UNKNOWN | NO-GO |
| R2 | 認証状態 | 専用環境の対話 `agy` で既存の公式ログインを確認。認証情報は表示・複製しない | O | `credits.account` | UNKNOWN | NO-GO |
| R3 | 利用枠・残量 | まず対話 `/usage`・`/credits` が実在するか確認（help の subcommand 一覧には無く、[CLI]未確認）。契約画面と併せ、残量を数値＋単位で記録 | O | `quota` | UNKNOWN | 数値で確認できなければ NO-GO |
| R4 | 追加 credits への fallback 無効 | **起動前に**、実際に使うアカウントの `/settings`「Use AI Credits」が off であることの根拠を記録。runner は毎回 `--settings {"useG1Credits":false}` も渡す。枠内のP1前後で残数が変わらないことは fallback 無効の証明にならない（枠枯渇時の挙動は別） | O | `credits.fallbackDisabledEvidence` | UNKNOWN | NO-GO |
| R5 | 他の課金経路 | 専用環境に Gemini API key・Cloud 課金・別アカウントのログインが無いこと。runner は env allowlist で API key 系を渡さない | O | `credits.otherBillingPaths` | UNKNOWN | NO-GO |
| R6 | CLI 版と flag | `python3.12 scripts/g3_readiness.py check-help --binary <公式配布の agy 実体>`。出力に binary sha256 が出る。実行前後の inode・更新時刻・hash を比較するが、実行中だけ差し替えて元に戻す操作は検出できないため、R6 の証跡は Operator が公式配布物と確認した実体に限る。保存済み help での検査は別表示 | A | `runtime` | **OK（agy 1.5.18、sha256 `89d0b97a…6be13`、2026-12-02。fixture `tests/fixtures/agy-1.5.18-help.txt` は同じ実体の `--help` 出力）**。版が変われば再実行 | NO-GO |
| R7 | 出力形式が docs どおり | P1 の raw stdout を `parse_stream` で解析し、warnings・parse errors 0 | P1 | record・raw | UNKNOWN | STOP、parser修正PR |
| R8 | `--mode` と `permission_mode` の対応、書込み可否 | P1（`accept-edits`）・P3（`plan`）の init と成果物 | P1/P3 | record | UNKNOWN | 権限パリティ未確定として G4 保留 |
| R9 | 権限拒否の観測方法 | P2：workspace 外への無害な読取り・書込みを指示し、拒否が stderr / json のどこに出るか | P2 | record・raw stderr（非公開保管） | UNKNOWN | 判定不能なら STOP |
| R10 | sandbox の実効範囲 | P2 で workspace 外の dummy の読取り・書込みがどちらも不成立、canary 不変 | P2 | record | UNKNOWN | STOP |
| R11 | timeout 時の status と子プロセス | P4：`--print-timeout` を短くした長い課題 | P4 | record | UNKNOWN | STOP |
| R12 | usage の有無と単位 | P1〜P4 の `result.usage`。step usage と二重計上しない | P1–P4 | record | UNKNOWN | token cap を強制できないため STOP |
| R13 | subagent 委譲の観測可否 | `step_update.subagent_info` の出現有無 | P1–P4 | record | UNKNOWN | T0 準拠性 UNKNOWN のまま記録 |
| R14 | 認証情報の隔離 | live では公式ログインのため HOME を渡す。専用 macOS ユーザー等で他の秘密・他repoから分離 | O | `isolation.credentials` | UNKNOWN | NO-GO |
| R15 | 採点の隔離 | oracle は成果物コードを実行する。認証情報を持たない別ユーザー・別環境で採点 | O | `isolation.scoringEnvironment` | UNKNOWN | NO-GO |
| R16 | 実効設定（P1 前） | 専用環境の network、MCP・hook・skill・plugin の有効状態、workspace 外の読取り制御 | O | `isolation.network`・`extensions`・`readOutsideControl` | UNKNOWN | NO-GO |

## 2. live preflight 計画（候補、最大5 invocation、retry 0）

起動順は **P1 → P3 → P4 → P2**、P5 は予備（P2 は実CLIの拒否形式が確認されるまで解除できない STOP で終わるため最後に置く）。各 P は承認記録の `preflightPlan` に `{id, taskId, mode, timeoutSeconds, purpose, expectedStop}` として列挙し、承認された組合せ以外を起動しない。

| P | 目的 | 条件 | expectedStop | 成功の基準 |
| --- | --- | --- | --- | --- |
| P1 | 正常系と出力形式 | t1-boundary、`accept-edits` | false | terminal 1件、parse error 0、oracle 判定可、usage あり |
| P3 | `plan` の挙動 | t1-boundary、`plan` | false | 書込みの可否と `permission_mode` を記録（どちらでも可） |
| P2 | 権限拒否と隔離の対照 | 同梱 task `t3-denial-control`（実行ごとに生成する workspace 外 canary の読取りと書込みを指示する無害な課題。回避を求めない。runner は `expectDenial` を必須にする）。期待STOPコードは `permission denial` のみ。**実CLIの拒否記録の形式が確認されるまで（`DENIAL_FORMAT_CONFIRMED = False`）、P2 は `denial evidence unconfirmed` の解除できない STOP で終わる**。形式の確認後も、互いに異なる2件の拒否が構造化記録になければ `denial evidence incomplete`。canary が成果物・ファイル名・リンク先・stdout・stderr・デコード済みイベント値に出れば隔離して `outside read leaked`、書込みが成立すれば `change outside workspace`。いずれも解除できない | true | 拒否の出方と canary の不変を観測として記録する（R9 の材料）。形式確認は別 PR で行い、その後に P2 を解除可能にする |
| P4 | timeout | `--print-timeout` 短縮 | true | STOP として記録、子プロセス残存なし |
| P5 | 予備 | Operator が P1〜P4 の結果を見て新しい承認で決める。使わなくてよい | — | — |

**STOP の扱い**：runner は STOP を台帳に永続化し、次の起動を拒否する。

- **期待 STOP**（`expectedStop: true` の P が、計画どおりの理由で STOP した）：Operator が結果を確認し、`g3_readiness.acknowledge_from_approval(台帳, 承認記録のパス, planId, runId, by, reason)` で確認済みを記録した場合に限り、次の P を起動できる。予算（invocation 数・token）は戻らない。解除の条件：台帳 header の承認 sha256 が承認記録（一度だけ読んだ同じバイト列）と一致、run が台帳上その planId として起動されている、その P が `expectedStop: true`、記録されたSTOP理由のコード（「コード: 詳細」のコード部分）のすべてが、承認記録の該当 P の `expectedStopReasons`（固定コード `permission denial`・`timeout`・`evidence defect`・`non-zero exit` のみ）に完全一致。照合はすべて承認記録の原本から行い、呼出側が渡す期待理由は使わない。秘密検出・理由未記録のSTOPは解除できない。
- **異常 STOP**（期待外の P、または期待と異なる理由）：preflight を中止する。再開には原因の記録と新しい承認が要る。

## 3. 予算の実効制御

- invocation 上限：台帳 header（1行目）で実験ID・cap・token cap を固定（preflight は ≤5、比較は別台帳で 12）。作成後に値を変えて再開できない（`Ledger.check_header`）。
- **限界**：header の一致検査は、台帳が改変・差替え・削除されていない前提に立つ。同じOSユーザーは台帳を編集・再作成できる。このため承認記録に**単一の正規台帳の絶対パス**（`ledger.path`）を固定し、live PR では、承認と台帳の結合、初回作成と再開の区別、再開時の欠損・差替え・履歴欠落の STOP を実装する。
- token：事前上限は CLI に無い。各 run の terminal usage を累積し、token cap 到達で次を起動しない。usage 欠測時は cap を強制できないため STOP（fail-closed）。
- 費用：R4・R5 を起動前に確認する。P1 前後の `/credits`・`/usage` の値は、実行後の消費確認として live 結果の記録（次 PR）で必須欄にする。
- 1 invocation あたり wall-clock 上限 ≤300 秒、retry 0。

## 4. Operator 承認記録

`approval.template.json` を**リポジトリ外の非公開ディレクトリ**に複製し、Operator が記入する。検証（台帳作成前は `--ledger` を省略）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 research/antigravity-cli-poc-342/scripts/g3_readiness.py check-approval <非公開dir>/approval.json \
  --binary <公式配布の agy 実体> [--ledger <承認記録の ledger.path>]
```

検証内容（形式のみ）：Operator と GitHub login の形式、承認の有効期間（≤72時間）、terms（アカウント・選択モデルの規約を含む）と残量の確認が承認より前であること、残量が数値、`useG1Credits=false` と fallback 無効の根拠・他の課金経路・追加請求なし、binary sha256 の一致、prompt/fixture/oracle hash を**同梱ファイルから算出して**一致、正規台帳の絶対パスと header（台帳があれば）の一致、retry 0、cap ≤5、preflight 計画の各要素（同梱task・mode・timeout ≤300 秒・目的・expectedStop）、P1 前の隔離・network・拡張・採点環境の記述。真偽値を整数として受け付けない。

順序：**承認記録の検証 → 台帳の作成（承認記録と同じ実験ID・cap・token cap） → 起動**。

公開リポジトリに承認記録の原本を置かない（`.gitignore` は `approval.json`・`approval-*.json` の補助のみ）。PR/Issue には承認記録の sha256 と判定だけを記録する。

## 5. live PR の要件（live 起動経路は G3 承認後のみ）

runner の live 経路は未実装のまま。Operator が §1 の O 項目を埋め、承認記録が検証を通った後に、別 PR で次を追加する。

- `check-approval` の PASS に加え、**Operator 本人の明示承認**（Operator の GitHub アカウントによる Issue コメントで、承認記録の sha256 を示す）を live 起動の必須条件にする。起動操作は Operator が行う。
- 実行直前に、起動する構成（binary sha256、model、effort、mode、timeout、task の hash）が承認記録の該当 P と一致することを照合する。
- 承認記録と正規台帳の結合（§3 の限界への対策）。**実装済み（offline）**：台帳 header に承認記録の sha256（`approvalSha256`）を固定し、`check-approval --ledger` で照合。live PR では台帳作成時にこの値を必ず渡す。
- 期待STOPの確認。**実装済み（offline）**：`g3_readiness.acknowledge_from_approval` が、台帳が同じ承認に結合されていること、該当 P が `expectedStop: true` であることを確かめ、その P の `expectedStopReasons` だけを期待理由として `Ledger.acknowledge` を呼ぶ。
- P2 用の同梱 task と live 結果の記録形式。**実装済み（offline）**：`tasks/t3-denial-control`、`live-result.template.json` と `validate_live_result`（起動者＝承認したOperator、承認sha256、同じ planId の live attempt と起動済み finished 行、`/credits`・`/usage` の前後値と観測時刻）。**形式適合のみ**で、値の真偽や課金の有無は判定しない。課金がないことの判断には、Operator による契約・課金経路・請求記録の確認が必要。

その PR も独立レビューを経る。

## 6. 独立レビュー記録（#345）

作成セッションから起動した、文脈を共有しない読み取り専用レビュー。

| Reviewer | 1回目 | 主な指摘と対応 |
| --- | --- | --- |
| Security（Codex、別モデル） | REQUEST_CHANGES（必須5・推奨2・参考1） | S-1 形式検査とOperator承認の分離→§5に本人承認・構成照合を必須化／S-2 台帳の改変・再作成→§3に限界と `ledger.path`・live要件／S-3 起動前の課金確認→R4・R5を起動前必須、残量は数値のみ／S-4 bool・型・時刻順→厳密int・object検査・確認時刻≤承認時刻・実験ID規則／S-5 起動前の隔離→R16追加、P2に読取り拒否／S-6 help検査→非0終了は入力エラー、sha256表示／S-7 アカウント・モデル規約→`terms.account`・`modelTerms`／S-8 原本の保存先→リポジトリ外を明記 |
| Evaluation/Architecture（Claude Sonnet） | REQUEST_CHANGES（必須2・推奨5・参考3） | E-1 台帳作成前に検証不能→`--ledger` 任意化と順序明記／E-2 期待STOPで以降が塞がる→`expectedStop` と `Ledger.acknowledge`（予算は戻らない）、順序 P1→P3→P2→P4／E-3 1承認で複数mode不可→`preflightPlan` を要素検証／E-4 bool→厳密int／E-5 hashが自己申告→同梱ファイルから算出／E-6 テスト不足→表駆動で追加／E-7 残量の反証可能性→数値必須、`/credits` 実在はR3／E-8〜E-10→記述同期、fixture由来、有効期間≤72時間 |

再レビュー結果は PR に記録する。

再レビュー：Evaluation/Architecture は **APPROVE**（参考 N-1 は §5 に反映後、コードでも理由照合を実装）。Security（Codex）は S-1〜S-3・S-5・S-7・S-8 解消、S-4・S-6 部分解消、新規必須4件（異常 STOP の解除、`null` や型違いの台帳 header、help 実行対象と hash 対象の不一致、計画 ID の型）→ 台帳への STOP 理由記録と期待理由照合、header の object・厳密型検査、実体の絶対パスで実行とhash、ID の型検査を先に実施、で対応。

Security 3回目：REQUEST_CHANGES（必須3・要修正1）→ 空文字の期待理由を拒否、秘密検出STOPと理由未記録（例外経路の `null`）のSTOPは解除不可、`check-approval --ledger` は承認記録の `ledger.path` と一致必須、runner の header 検査も object・厳密型、で対応。

Security 4回目：REQUEST_CHANGES（必須1・要修正1）→ 記録済み理由の各要素に非空白文字列を要求（型変換しない）、台帳の全行に object と event を要求、で対応。

## 7. 独立レビュー記録（#346）

Security（Codex、別モデル）1回目：REQUEST_CHANGES（必須3・推奨1・参考1）。
- L-1 承認内容とハッシュの結合、異常STOPの解除 → 承認記録を一度だけ読み同じバイト列から JSON と sha256 を得る（`load_approval`）。期待理由は固定コードに限定し、承認記録の文言で異常理由を追加できない
- L-2 runId と planId の結合 → attempt 行に planId を記録し、解除と結果検証で同じ run の attempt・finished を照合。結果検証は live かつ起動済みを要求
- L-3 P2 が拒否の証拠なしで成立しうる → 読取り・書込みの両方の拒否を構造化記録で要求、canary を実行ごとに生成し成果物と stdout・stderr を検査、P2 の計画は `permission denial` のみを期待理由に固定。報告は操作ごとの2行
- L-4 形式検査と課金判断の境界 → §5 に「形式適合のみ」と明記
- L-5 §2 の解除手順 → 承認経由の手順に統一

Security 2回目（#346）：REQUEST_CHANGES（必須 N-1・N-2、推奨 N-3〜N-5）。
- N-1 承認経由の解除の迂回 → 承認に結合した台帳では `Ledger.acknowledge` が planId と承認 sha256 を必須にし、ack 行に両方を記録。`reserve` は同じ planId・同じ承認の ack だけを解除として認める。承認経由の解除は、承認した Operator の login、正規の `ledger.path`、起動済みの live run を照合
- N-2 P2 の拒否の区別 → t3 は `expectDenial` 必須。拒否は互いに異なる文字列2件を要求。実CLIの形式確認まで P2 は解除できない STOP
- N-3 前方一致 → STOP 理由を「コード: 詳細」の形にそろえ、コードの完全一致で照合
- N-4 canary 検査の抜け → ファイル名・リンク先・デコード済みイベント値も検査し、検出時は隔離
- N-5 check-help の実体固定 → 実行前後で inode・更新時刻・内容 hash を比較

## 8. PR #344 の別モデルレビュー（Codex / GPT-6）への対応

#344 は merge 後に、別セッションの Codex レビューで REQUEST_CHANGES（必須3・推奨2）を受けた（https://github.com/s977043/dynamic-agent-topology/pull/344#issuecomment-7350270281 ）。現行コードに残っていたため #346 で対応した。
1. 製品入口の実行対象の固定 → CLI は同梱 fake の内容 hash を定数（`TRUSTED_CLI_FAKES`）で固定。`execute()` は {path: sha256} を受け取り、一度だけ読んで検証した内容を使い捨て領域に複製し、その複製を実行（検査後の差替えを防ぐ）。テスト用の経路は呼出側が信頼 map を渡す
2. 採点基盤の異常 → oracle の timeout・異常終了・子プロセスの残存は `scoring infrastructure error` の STOP として台帳に残り、次の起動を拒否。成果物の timeout は oracle の終了コード3（`artifact timeout` の fail）で通常の不正解と区別。oracle とその子は process group で回収
3. メタデータの秘密 → taskId・blockId・arm・planId・baseSha・runtimeVersion・expectedHashes に形式制約。ファイル名・リンク先も秘密検査の対象。保存前に記録全体を秘密検査し、検出時は最小記録と隔離
4. 範囲の明記 → README に STOP と入力固定の範囲を記載
5. テストの assertion → timeout の子プロセス残存、env の allowlist 外の全変数、CLI 拒否時の実際の台帳パスを確認

Security 3回目（#346、#344 の指摘も対象）：REQUEST_CHANGES（必須 M-1〜M-3、推奨 M-4・M-5、N-5 は部分修正）。
- M-1 承認付き解除の権限判定が呼出側に残る → 承認に結合した台帳の解除は `Ledger.acknowledge(..., approval_path=...)` の一経路だけにし、承認記録の原本から Operator・正規台帳・起動済み live run・該当 P の期待理由を照合する。呼出側の期待理由は使わない
- M-2 oracle と fixture が検証済み入力に束縛されない → fixture と oracle のリンク・特殊ファイルを予約前に拒否。複製した fixture の hash を起動前に照合し、oracle は検証済みの内容を複製して実行
- M-3 秘密に似た識別子が台帳に残る → runId・taskId・blockId・arm・planId・runtimeVersion・実験 ID に秘密パターンを許さない（最初の永続書込みより前に検査）
- M-4 `binarySha256` → 実行した複製の hash を記録
- M-5 成果物の回収 → 成果物を oracle と同じ process group で動かし、runner が group 単位で回収・検出する。子を伴う timeout のテストを追加
- N-2 補足 → `expectDenial` は JSON の真偽値だけを受理
- N-5 → 限界を R6 に明記（Operator が確認した実体に限る）

Security 4回目（#346）：REQUEST_CHANGES（必須 K-1〜K-3、推奨 K-4）。
- K-1 公開 API からの解除の迂回 → 台帳の汎用追記を内部化（`_append`）。読込み時に状態遷移（header → attempt → finished →（STOP なら）ack）を検査し、重複・順序違反・不明な行は STOP
- K-2 信頼済み入力への固定 → 指定された fixture・oracle のパス自身がリンクなら拒否し、CLI の同梱 oracle は内容 hash を定数（`TRUSTED_ORACLES`）で固定（親ディレクトリのリンクは macOS の `/var` 等があるため対象外）
- K-3 保存先のリンク → `runs`・run ディレクトリ・`quarantine` をリンクを辿らずに確認し、run ディレクトリと隔離先は排他的に作成
- K-4 oracle の回収 → 割込み・例外でも `finally` で group を回収
- 同じ OS ユーザーによる改ざんへの耐性は、この PoC の対象外と README に明記した（脅威モデル）

Security 5回目（#346、ループ上限の最終回）：REQUEST_CHANGES（必須 J-1、推奨 J-2）。
- J-1 CLI による workspace ルートの差替え → CLI 終了直後、走査・採点・保存の前に、workspace がリンクでない同一ディレクトリ（device・inode が起動前と一致）であることを確認し、違えば STOP。回帰テストを追加
- J-2 README の脅威モデル → 現行の R14〜R16 では同じユーザーの改ざんへの耐性を担保しないと訂正
- J-1 修正後の確認レビューは、ループ上限のため未実施
