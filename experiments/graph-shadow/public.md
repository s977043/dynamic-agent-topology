# Python 3.12 公開例の選定

Python Software Foundation の公式ドキュメントから、外部環境に依存しない6課題を独立に選定。Python 3.12.16 で全出力を照合した。既存の合成12例を選定や調整に使わず、予約評価セットも参照していない。公開例はこの実験に新規投入する入力であり、学習履歴や別実験での未使用は保証しない。

| ID | 原典 | Python式 | 期待値 |
|---|---|---|---|
| U1 | [偶数個の中央値](https://docs.python.org/3.12/library/statistics.html#statistics.median) | `statistics.median([1, 3, 5, 7])` | `4.0` |
| U2 | [幅制限で単語を省略](https://docs.python.org/3.12/library/textwrap.html#textwrap.shorten) | `textwrap.shorten("Hello  world!", width=11)` | `'Hello [...]'` |
| U3 | [フォームの符号化](https://docs.python.org/3.12/library/urllib.parse.html#urllib.parse.quote_plus) | `urllib.parse.quote_plus('/El Niño/')` | `'%2FEl+Ni%C3%B1o%2F'` |
| U4 | [UTCの日時](https://docs.python.org/3.12/library/datetime.html#datetime.datetime.isoformat) | `datetime(2019, 5, 18, 15, 17, tzinfo=timezone.utc).isoformat()` | `'2019-05-18T15:17:00+00:00'` |
| U5 | [複合拡張子](https://docs.python.org/3.12/library/pathlib.html#pathlib.PurePath.stem) | `PurePosixPath('my/library.tar.gz').stem` | `'library.tar'` |
| U6 | [十進数の切り捨て](https://docs.python.org/3.12/library/decimal.html#decimal.Decimal.quantize) | `str(Decimal('7.325').quantize(Decimal('.01'), rounding=ROUND_DOWN))` | `'7.32'` |

U6 は原典の Decimal 値を文字列化。式は説明用で、文字列から実行しない。
