# #342 実行計画・確認記録

区分：**[公式]** 公式docs/規約の記述、**[CLI]** インストール済みCLIの `--help` 等（モデル非起動）、**[実測]** 実行結果、**[解釈]** DATとしての判断。未確認は UNKNOWN。

## G0：リポジトリ確認（2026-12-02）

- 基準：`origin/main` = `ed4b1082a290005c7c0b010ddb709def77521e64`。専用worktree・branch `claude/dat-342-antigravity-cli-377b9c`、開始時の未コミット変更なし。
- Open PR：#341, #340（#339 さくら）、#337（deps）、#336、#334、#332。本PoCとファイルの重複なし。#339の `research/sakura-review-pilot/` の型（`research/<name>/`、CI非配線、PROPOSED表記、台帳・lock・retry 0）を踏襲する。
- 重複確認：#302（Claude Code T0/T1反復、Operator判断待ち）とはarm Aの実行環境が重なりうる。Run ID・予算・承認は流用しない。#248・EXP-001の資産は変更しない。
- 再利用：`scripts/review_package.py` の agy 呼出例（`-p --mode plan --sandbox --output-format json --print-timeout`）と `docs/AGENT_HARNESS.md:81` の既存知見（shell要求toolは自動拒否、拒否時は `response` 空で `denied_actions` に記録）。lock・台帳・fake runtime・秘密scanの型は `model_role_split_pilot.py` / `hard_task_calibrate.py` に倣い、import せず最小限を書き直した（両者はDocker・個別task前提で結合が強いため）。
- Schema：実験Runの正本は `ExecutionTrace` と `RunEvaluation` の分離（`docs/EXPERIMENTS.md`）。両schemaはEXP-001凍結対象で変更できないため、本PoCは候補形式 `dat-342-run-record/v0` で記録し、差分を下表に残してG5の採否材料にする。`run-observation.schema.json` はウェーブ観察用で対象外。

| 候補record | ExecutionTrace / RunEvaluation | 差分 |
| --- | --- | --- |
| `requested.model` / `effective.model{value,reason}` | Trace `model.id`（必須文字列） | requested/effectiveの区別とnull+理由を表せない |
| `usage.value`（input/output/thinking/cache_read/total） | Trace `summary.inputTokens/outputTokens` | thinking・cache・totalの欄なし |
| `exitCode`・`terminalStatus`・`effective.permissionMode`・`stopReasons` | 該当なし | 終了状態・権限・運用停止を表せない |
| `oracle`・`verdict` | Evaluation `taskSuccess`（必須boolean） | 未採点（`not_run`）・INCONCLUSIVEを表せない |
| `falseAccept`（Runtimeの自己申告SUCCESSかつoracle fail） | Evaluation `verifierFalseAccept` | 意味が異なる（Verifierの誤受理）。対応させない |
| 観測欄（exit/status/usage/tools）と評価欄（oracle/verdict/falseAccept） | TraceとEvaluationに分離 | 候補recordは1ファイルに平坦に持つ。正式化する場合は分割する |

## Phase 2：公式仕様（2026-12-02取得、ページに更新日表示なし）

| 項目 | [公式] | [CLI] agy 1.5.18 | [解釈] |
| --- | --- | --- | --- |
| 外部ハーネス利用 | terms §6：未改変ハーネスを別ハーネスのツール/サブエージェントとして呼ぶこと、headless CLI利用は許可。OAuth等の直接転用、ランタイム改変・迂回、raw model proxy化、entitlementの共有・プール・再販は禁止 | — | 1 task単位で公式CLIを起動し、認証ファイルに触れない設計なら適合しうる。最終判断はOperator |
| Headless | `-p/--print`、`--output-format text|json|stream-json`、`--json-schema` | 同左 | stream-jsonを採用 |
| model/effort | `--model <slug>`（`agy models` で一覧）、`--effort low|medium|high|xhigh|max`（モデルにより異なる） | `--model`、`--effort (low|medium|high|xhigh|max)` | 既存の `review_package.py` はeffortをmodel slugに含める（例 `gemini-3.8-flash-high`）。どちらが実効かはG3で確認 |
| slash command | — | `--disable-slash-commands`（print modeでslash command・skill展開を無効化） | prompt中の `/` による意図しない展開を防ぐため固定 |
| イベント | 各行 `{"event":<kind>, <kind>:{…}}`。`init` / `step_update` / `result`。`init` だけ `conversation_id` がトップレベル。`denied_actions` の記載なし | — | terminal = `result` 1件。0件/複数件/不正行はINCONCLUSIVE + STOP。未知eventは警告として記録 |
| status | SUCCESS, ERROR, CANCELED, INTERRUPTED, INVALID, WAITING, RUNNING | — | SUCCESSでもoracleで再判定 |
| 実効model/effort | `init.model` は上書き時のみ。実効effortの欄なし | — | effective effort は常に null+理由。model は init にあれば照合しdriftでSTOP |
| usage | `input/output/thinking/cache_read/total_tokens`。stepにもusageあり | — | terminalのusageのみ採用（二重計上防止） |
| 権限 | mode `default`/`auto`。`init.permission_mode` は `request-review`（既定）/`always-proceed`（承認回避時）。拒否はsoft-denyで **exit 0** 継続、stderrに通知 | `--mode accept-edits|auto|plan` | **docsとCLIでmode名が不一致**。exit 0 は成功を意味しない。`plan`/`accept-edits` のみ許可 |
| 承認回避 | `--dangerously-skip-permissions` | あり | 使用禁止（runnerが拒否） |
| sandbox | `--sandbox`（terminal制限） | あり | flagだけで完全隔離とみなさない |
| timeout | `--print-timeout`（既定0=無制限）。timeout時のstatusは記載なし | あり | runner側でwall-clock上限とprocess group停止を併用 |
| session | 既定ステートレス。`--continue`/`--conversation` で再開 | `--resume`/`-r`/`--remote-agent` も | 再開系flagは禁止 |
| credits | `useG1Credits` true で枠超過後に個人AI creditsを使用。既定値・Pro枠量はUNKNOWN | `--settings`（その回限り・保存しない） | `--settings '{"useG1Credits":false}'` を固定argvに含める。実効はUNKNOWN |
| ACP | `agy acp` 対応、状態（experimental等）はUNKNOWN | subcommand `acp` あり | 初期PoCの対象外 |

## G1：Mac環境（モデル非起動の読み取りのみ）

| 項目 | 結果 |
| --- | --- |
| OS | macOS 26.7.3 (25G342), arm64 |
| Python | 3.14.7（既定）、3.12.13（CI相当、`python3.12`） |
| agy | 1.5.18、binary sha256 `89d0b97a…6be13` |
| claude | 2.1.334、sha256 `99400f51…a127d` |
| codex | 0.171.0、`codex.js` sha256 `0e0c66f5…e2073` |
| Antigravity設定 | `~/.gemini/antigravity-cli/settings.json` は存在しない → `useG1Credits`・`agentMode`・`permissions.allow` の実効値は既定値に依存し UNKNOWN |
| 認証状態 | UNKNOWN（モデル起動や認証probeを伴うため未確認） |
| 契約・残量 | UNKNOWN（Google AI Pro/Claude/ChatGPTの契約は確認対象だが、CLIからの残量確認は `/credits` `/usage` の対話コマンドのみ） |
| Claude Code / Codex の課金経路・権限モード | UNKNOWN（`--help` 以上は未確認） |
| 子プロセス停止 | [実測/Mock] macOSで `start_new_session` + `killpg` により停止・残存なしを確認。zombieのみのgroupは EPERM を返すためleaderを先に回収する |

実施しなかった操作：`agy models`（認証・ネットワークを使う可能性）、`/credits`、ログイン、設定変更、更新。

## 計画

### 目的・範囲
- 範囲：Antigravity CLI headless の外部runner（Offline）、偽CLIによる異常系検証、T0 3-arm比較の事前登録案、共通fixture/oracle。
- 非範囲：live実行、Claude Code/Codex用parser（PR分割の4、G3通過時のみ）、schema・CI・Adapter契約の変更、ACP、自動適用。

### 責務
- **Runtime Adapter（`adapters/antigravity/`）**：既存Manual Adapterを維持。実測値を得た後に値の取り方の文書（RunObservation schemaと混同しないよう `HEADLESS_OBSERVATION.md` 等の名前）を別PRで追加する。実行コードは置かない。今回は変更しない。
- **Runner（本ディレクトリ）**：起動・観測・停止・記録のみ。プロンプト生成やモデル判断を持たない。arm追加時の継ぎ目：Runtime固有のdriverは `build_argv`・出力の正規化（`Observation`）・固有のSTOP条件だけを持ち、Ledger・launch・snapshot・oracle・classify・recordは全armで共有し複製しない（arm間で判定がずれると比較が交絡するため）。
- **配置**：`research/<name>/` は #341 と同じ暫定規約。#341 の結論に従い、先にmergeされる側が `docs/REPOSITORY_GUIDE.md` に候補PoC置き場として1行追加する（`knowledge/research/` とは別）。ledger・lock・秘密scanは既存実装（`model_role_split_pilot.py`、`hard_task_calibrate.py`、#341）と同型で、両PRのmerge後に共通化を別途検討する。
- **Oracle**：workspace外に置き、成果物のみを判定。モデルの自己申告をGround Truthにしない。

### 安全境界
固定argv（追加引数を受け付けない）/ `shell=False` / 使い捨てtmp workspace / env allowlist（PATH, LANG, LC_ALL, TMPDIR。liveでは公式ログイン読込のためHOMEを加える想定。oracleはTMPDIRも除く）/ 起動前台帳計上 / cap・token cap（欠測時fail-closed）/ retry 0 / lock / in-flight検出でSTOP / `execute()` はmockと列挙したfake以外を拒否（live起動なし。台帳の混在検査はlive PRまで残す）/ 秘密検出時は最小記録のみ・workspace隔離 / 保護入力・外部canary・凍結入力の改変、許可外ファイル変更、init欠落・cwd不一致・未知mode、`WAITING`/`RUNNING`、model drift、`always-proceed`、子プロセス残存、timeout・cancel、証跡欠損でSTOP（oracle非実行）/ 権限拒否・非0終了もSTOP（原因が区別できないため、人の確認まで後続を止める）。STOP時は採点せず、非0終了かつterminal ERROR等だけFAIL、他はINCONCLUSIVE。

実験上の判定（PASS/FAIL/INCONCLUSIVE）と運用上の停止（`stop`）は別に記録する。

注意：liveでHOMEを渡すのはCLIが既存の公式ログインを読むため（mockでは渡さない）。認証ファイルの読み取りや複製はrunnerが行わない。

### 停止条件（G3以降）
UNKNOWN・権限不一致・課金懸念・証跡欠損・起動状態不明・429・認証失敗・秘密混入・未承認操作 → STOP、自動再試行なし。

### 受け入れ条件（本PR）
Offlineテスト全PASS（3.12）、既存validator・freeze検査PASS、独立レビューで未解決の必須指摘0、live起動0件。

### ロールバック
`research/antigravity-cli-poc-342/` の追加のみ。PRをrevertすれば元に戻る。

### PR分割
1. 本PR：計画 + Offline PoC（docs/research のみ、CI・schema非変更）。
2. G3 readiness：G1のUNKNOWN解消チェックリスト、実験単位で固定した台帳、Operator承認記録の形式、argvの `--help` 再照合 → [G3_READINESS.md](G3_READINESS.md)。
3. G3承認後：agyのlive preflight記録、`adapters/antigravity/` への観察手順追記。
4. G3を通過した場合のみ：arm A/B のdriver（arm Aは #302 / `model_role_split_pilot.py` の再利用可否を明記）、順序matrixの凍結。docs由来の推測コードを先に増やさないため、2〜3の後に置く。

## Gate判定（本PR時点）

| Gate | 判定 | 理由 |
| --- | --- | --- |
| G0 | GO | main・関連作業・既存資産を確認済み |
| G1 | PARTIAL | CLI版・help・設定ファイル有無は確認。認証・契約残量・fallback実効値・Claude/Codex課金経路はUNKNOWN |
| G2 | GO（独立レビュー条件付き） | Offline runner・57テストPASS（3.12、#344時点。G3 readiness PRで64件）。レビュー結果は下記 |
| G3 | **NO-GO** | 規約適合のOperator判断、残量・追加課金なしの根拠、実効権限・隔離確認、Operator承認が未了 |
| G4 | NO-GO | G3未通過。arm A/Bのrunner未実装 |

## 独立レビュー記録

実施形態：本セッションとは文脈を共有しない別エージェントに、ファイルと正本の場所だけを渡した。読み取りのみ。

| Reviewer | 実行者 | 1回目 | 再レビュー |
| --- | --- | --- | --- |
| A Architecture | 別文脈のClaudeサブエージェント（Fable 5.2） | API 529 で失敗。再実行 | （追記） |
| B Security/Safety | Codex（別モデル） | REQUEST_CHANGES（必須8・推奨1） | （追記） |
| C Evaluation/QA | 別文脈のClaudeサブエージェント（Sonnet 5.5） | REQUEST_CHANGES（必須6・推奨9・参考3） | （追記） |

注：A・Cは本セッションから起動したサブエージェントであり、AGENTS.md の「PRを作ったセッション以外の独立レビュー」に当たるかは解釈が分かれる。merge判断にはPR作成後の別セッションのレビューを別途要する。

### 1回目の指摘と対応

| ID | 重大度 | 指摘 | 対応 |
| --- | --- | --- | --- |
| B-1 | 必須 | live境界が呼び出し側のJSONで開く | live起動を削除。CLI入口は同梱fake以外を拒否 |
| B-2 / C-10 | 必須 | `extraArgs` で `--settings` 等を上書き可、実験全体のcap未固定 | 追加引数を廃止。実験単位の台帳固定はG3 readiness PRで `Ledger.check_header` として実装（改変への耐性はlive PRの要件） |
| B-3 | 必須 | 公式のNDJSONは `event` キー＋ネスト。実装は平坦な `type` | 公式形式に合わせて書き直し、docsのサンプル行を回帰テスト化。旧形式は不成立になることをテスト |
| B-4 / C-9 | 必須/推奨 | CLIと採点がホスト権限を共有、STOP判定が採点後 | workspaceを使い捨てtmpに移動、oracleはコピーに対し別process・HOMEなしで実行、安全STOP時は採点しない。完全な隔離はG3要件として残す |
| B-5 / C-8 | 必須/推奨 | 許可外ファイル変更、symlink置換を見逃す | 全ツリーのpath・種別・内容のsnapshot比較、`allowedChanges` 必須化 |
| B-6 | 必須 | 停止後の無期限待機、割込み時のcleanupなし、CLIにcancel経路なし | drain期限、`finally` で回収、割込みで台帳STOP、`--cancel-file` 追加 |
| B-7 | 必須 | 起動後の異常が次回起動を止めない、CLI終了コードが0 | 証跡欠損・権限拒否・非0終了もSTOP永続化。終了コードを判定別に分離 |
| B-8 | 必須 | 秘密検出後も構造化記録・workspaceに値が残る | 秘密検出時は固定キーの最小記録のみ、workspaceを隔離。usageは型検査、mode/modelは列挙・slug検査 |
| B-9 | 推奨 | oracleがfixtureに `__pycache__` を書く | `-B` とコピー上での採点 |
| C-1 | 必須 | import時の `sys.exit(0)` でoracleを通過 | 別processで評価しnonce付き結果行を要求。`sys.exit`/`os._exit` をテスト |
| C-2 | 必須 | 相対 `--run-root` で全件INCONCLUSIVE | `resolve()`、回帰テスト追加 |
| C-3 | 必須 | 構文エラー等がINCONCLUSIVEになりfalse accept過少 | 読込不能はfail。falseAccept = SUCCESSかつoracle≠pass |
| C-4 | 必須 | promptがshell実行を要求し権限差を測ってしまう | promptからshell指示を削除。権限拒否はverdictでなくSTOP要因として別記録。パリティはprotocolの凍結前確定事項 |
| C-5 | 必須 | 記録項目の欠落 | block/arm/baseSha/runtimeVersion/binarySha256/tools/tool名/subagent events/artifactHash/runnerSha256/python版を追加 |
| C-6 | 必須 | permission_modeの不一致を検出しない | `always-proceed` はSTOP。`--mode` との対応はdocsに無いためUNKNOWNとして記録 |
| C-7 | 推奨 | 欠測が0と区別されない | `{value, reason}` 形式に統一 |
| C-11 | 推奨 | 起動前の失敗が永久in-flightになる | 実行可能性・run dirを予約前に検査、起動失敗は `NOT_LAUNCHED` で確定 |
| C-12 | 推奨 | 未知eventで全件不成立、exit codeが理由に出ない | 未知eventは警告、INCONCLUSIVEの理由にexit/statusを含める |
| C-13 / C-17 | 推奨/参考 | STOP後の残run・順序均衡・天井効果・反復の独立性 | protocol.json に事前登録事項として追記 |
| C-14 | 推奨 | stderrの文字列一致で判定 | stderr一致はヒントとして記録。構造化フィールドとともにSTOP要因（verdictには使わない） |
| C-15 | 推奨 | テスト不足 | 非SUCCESS status、oracle回避、相対path、CLI入口、公式サンプル、未知event等を追加（49件） |
| C-16 | 参考 | 件数の不一致 | 修正 |
| C-18 | 参考 | effective model未観測のPASSを区別 | `effective.model.reason` で区別可能 |

### 再レビュー（ループ2）

- C：**APPROVE**。C-1〜C-6 は解決または許容（C-6・C-9 はdocs不足・G3要件として許容）。新規：C-19（参考：nonceの窃取）、C-20〜C-22（推奨）、C-23（参考）。
- B：**REQUEST_CHANGES**。B-2・B-9 は解決、他は部分解決。新規：B-10（必須：採点子の異常終了を無視）、B-11（推奨：一時領域の後始末漏れ）。Codexの読み取り専用環境では一時ディレクトリを作れず、テストを実行できなかった（静的判定）。

| ID | ループ2の対応 |
| --- | --- |
| B-1 | `execute()` が `runtimeKind≠mock` と列挙外のbinaryを予約前に拒否。CLI入口は `tests/fake_agy_success` 固定 |
| B-3 | init欠落・`permission_mode` 欠落/未知値・`init.cwd` とworkspaceの不一致をSTOP |
| B-4 | 異常が1つでもあれば採点しない。mockではHOMEも渡さない（liveでのHOMEの扱いはG3要件） |
| B-5 | 空ディレクトリもsnapshot対象。許可パスも通常ファイルのままでなければ許可外。許可外変更は採点前にSTOP |
| B-6 | 起動直後と結果確定前にもcancelを確認 |
| B-7 | 終了コード0で `WAITING`/`RUNNING` はSTOP |
| B-8 | 隔離先を 0700 に制限。外部の秘匿領域への移送はlive要件として残す |
| B-10 | oracleは子の終了コード0も必須。atexitで非0終了するケースをテスト |
| B-11 | 予約後の処理全体を `try/finally` で一時領域回収。起動後の例外も台帳にSTOPを記録 |
| C-19 | nonceを成果物import後にstdinから読む（同一process内の探索までは防げない） |
| C-20 | `falseAccept` は oracle=fail のときだけtrue、未採点はnull+理由 |
| C-21 | `subagentDelegation` をnull+理由にし、観測件数は別欄 |
| C-22 | `expectedHashes`（prompt/fixture/oracle）を予約前に照合し、実行後の変化もSTOP |
| C-23 | protocolの分母定義で対応済み（STOP起因の未実施は別記） |

テスト：55件、Python 3.12で3回連続PASS、残存プロセスなし、fixtureへのキャッシュ書込みなし。

### Reviewer A（再実行、ループ2の版に対して）

**REQUEST_CHANGES**（必須1・推奨5・参考2）。

| ID | 重大度 | 指摘 | 対応 |
| --- | --- | --- | --- |
| A-1 | 必須 | ExecutionTrace / RunEvaluation との適合確認なしにG2をGO | 対応・差分表をG0節に追加。凍結schemaは変えず候補形式を維持 |
| A-2 | 推奨 | `--effort` 等の出典なし | `agy --help`（1.5.18）とdocsで確認済みの行を表に追加。review_package.pyのslug方式との差はG3で確認 |
| A-3 | 推奨 | Runtime固有部と共通部の継ぎ目が未定義 | 責務節に追記。Adapter文書名は `HEADLESS_OBSERVATION.md` 等 |
| A-4 | 推奨 | arm A/B parserをG3前に置く分割順 | PR分割をG3 readiness→live preflight→arm A/Bの順に変更 |
| A-5 | 推奨 | `research/` はmain未導入 | #341と同じ暫定規約である旨とREPOSITORY_GUIDE追記方針を記載 |
| A-6 | 推奨 | 件数・許可外変更・HOMEの記述ずれ | 同期 |
| A-7 | 参考 | ledger等の4本目の再実装 | merge後の共通化検討を記載 |
| A-8 | 参考 | `main()` の重複検査 | 削除（`execute()` 側で判定） |

### 再レビュー（ループ3）

B：**REQUEST_CHANGES**。解消6件（B-2/5/7/9/10/11）、部分5件。新規 B-12（必須）、B-13（推奨）。Codex環境では一時ディレクトリを作れず静的判定。

| ID | ループ3の対応 |
| --- | --- |
| B-1 | `execute()` は列挙binaryに加え、`agy`/`claude`/`codex`/`gemini` の名前またはPATH上の実体を予約前に拒否 |
| B-3 | init の `cwd`・`tools` 欠落もSTOP（実CLIの期待tool一覧はUNKNOWNのため照合はG3） |
| B-4 | CLI入口は同梱の `tasks/`・`oracles/` 以外を拒否。成果物のOSレベル隔離はG3要件 |
| B-6 | 起動前のcancelは `Popen` 前に `NOT_LAUNCHED` で確定。起動しないことをテスト |
| B-8 | `quarantine/` をgit除外に追加（0700）。run_root外への移送はlive要件 |
| B-12 | CLI用fakeを `.py` にし、`sys.executable -I -B` で起動（PATH非依存） |
| B-13 | nonceは識別用で改ざん防止ではない旨にコメントとREADMEを訂正 |

テスト：57件、Python 3.12で3回連続PASS。

### 再レビュー（ループ4・5、最終）

| Reviewer | 判定 | 内容 |
| --- | --- | --- |
| B | ループ4：REQUEST_CHANGES → ループ5：**APPROVE** | ループ4で解消11件、B-1は受容可、B-4（CLIで同梱task/fixture/oracleの組を固定）が必須残件。`BUNDLED_TASKS` で組を固定し、不一致は予約前にSTOPで解消。新規なし。実効権限・追加credits設定・成果物のOS隔離のG3延期に同意 |
| A | **APPROVE** | A-1〜A-8解消。参考 N-1（非範囲の記述ずれ）は修正。N-2（mock専用分岐 `.py` 起動・`BUNDLED_TASKS`・`REAL_RUNTIME_NAMES` が共有部にある）は、live PRでdriver側かCLI入口側へ寄せる |
| C | **APPROVE**（ループ2） | 以降の変更はB/Aへの対応で、判定ロジックの変更（許可外変更・`WAITING` のSTOP化、STOP時の非採点）はC-20の定義と整合 |

未解決の必須指摘：0。最終テスト：57件、Python 3.12で3回連続PASS、残存プロセスなし、fixtureへの書込みなし。ループは5回で終了した。
