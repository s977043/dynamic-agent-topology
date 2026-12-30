# #506 実測の範囲（旧READMEのCLI初期化状況を更新）

旧head 267348b7 の spec-lint と codeql は成功。既存6ファイルの固定値は変更なし。
Codex CLI 0.172.0-alpha.2。元の CODEX_HOME は ro。sqlite_home/log_dir だけの移動は失敗。
一時的な専用書込可能ホームから既存の読取専用設定・認証を参照すると EROFS を解消。
次に空ディレクトリでの環境指示探索が bwrap NETLINK_ROUTE で失敗。
リポジトリ外の算術smoke限定で project_doc_max_bytes=0、skills.enabled=false、
ephemeral、read-only、JSONL を指定。通常のリポジトリ指示・検査には適用しない。
ツール実行や隔離された実装作業の成立は未確認。

|算術smoke|入力|出力|秒|子CPU秒|子最大RSS bytes|請求|
|---|---:|---:|---:|---:|---:|---|
|1|13814|5|欠測|欠測|欠測|欠測|
|2|20708|5|13.624|6.891|262348800|欠測|

Linux RUSAGE_CHILDREN。最大RSSはプロセス群の同時使用量ではない。両方とも正答。
meter.usage は各 JSONL の単一完了ターンを集計。meter.totals には主役・補助役ごとの
一意な呼出IDと同一単位の確定請求額を渡す。欠測は None。台帳化前にHostが重複・主体・版を照合する。
失敗した呼出の費用や計測不能分をゼロとみなさない。生ログは公開しない。

HOLD 0/48。完了後のusageでは生成中の上限を強制できない。課題単位の全役合算上限を強制できる
Host、呼出別請求、独立した隔離実行の確認まで割付を開かない。品質・効率・運用安全の採用判断は保留。
