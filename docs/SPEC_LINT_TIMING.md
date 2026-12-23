# spec-lint の実行時間（2026-12-23 UTC スナップショット）

[spec-lint](../.github/workflows/spec-lint.yml) の成功した初回実行では、`Test hard task calibration` が validate の合計秒数の **main 80.3%**（5362 / 6678）、**PR 81.6%**（5248 / 6433）を占めた。最初にこのステップ内の処理別時間を測る。今回の計測で検査内容や必須条件は変更していない。

## 計測結果

単位は秒。各セルは **中央値 / P90**。中央値は中央の値（偶数なら中央2値の平均）、P90 は昇順の先頭から ceil(0.9 × 件数) 番目。各行を実行ごとに計算してから集計したため、行の中央値同士を足しても合計の中央値とは一致しない。

| 区間またはステップ | main push（20件） | pull_request（17件） |
|---|---:|---:|
| Run 作成から validate 開始まで | 7 / 19 | 7 / 22 |
| validate 開始から終了まで | 309.5 / 462 | 387 / 467 |
| Run 作成から validate 終了まで | 328 / 469 | 394 / 475 |
| Test hard task calibration | 245 / 387 | 315 / 391 |
| Test model role split pilot kit | 15 / 18 | 15 / 19 |
| Validate run observation fixtures | 10.5 / 14 | 13 / 15 |
| Test read-only agent observability projection | 7 / 9 | 8 / 9 |
| Test Quick Demo | 3 / 5 | 4 / 5 |
| Install validation dependencies | 3 / 4 | 3 / 4 |

ステップは合計時間上位4件と Quick Demo、依存導入を抜粋。各行とも集計対象全件で成功。開始待ちはスケジューリング等も含む。GitHub API の時刻は秒単位で、同じ秒内に完了した処理は0秒となる。CodeQL・Scorecard・レビュー待ちは集計外。

## 母集団と制約

[Run #1381](https://github.com/s977043/dynamic-agent-topology/actions/runs/51211612216) までの spec-lint を Run 番号降順でイベントごとに20件ずつ抽出した。下記は Run 作成時刻（UTC）。

- main push は 12月20日 01:48:39 から 12月21日 17:14:22。20件すべて対象。
- pull_request は 12月21日 15:24:09 から 12月23日 00:46:24。承認待ち [#1378](https://github.com/s977043/dynamic-agent-topology/actions/runs/51196110963)、キャンセル [#1376](https://github.com/s977043/dynamic-agent-topology/actions/runs/51194193750)、再実行 [#1365](https://github.com/s977043/dynamic-agent-topology/actions/runs/50854366345) を除いた17件。除外分を0秒や成功扱いにせず、古い Run で補充もしない。

同じPRの複数のRunも個別に数えた。期間、変更内容、ジョブの構成や実行環境を揃えていないため、PRイベント自体が時間差を生んだとは判断できない。失敗・再試行を含む開発者の総待ち時間も推定しない。

## 次の計測

同じリビジョンと入力で calibration のケース別時間を複数回記録し、反復処理や初期化に時間が集中するか調べる。改善案は同一の検査件数・判定結果を維持した上で validate 全体の中央値と P90 を比較する。依存導入の中央値は両群3秒のため、キャッシュ改善の優先度は下げる。

## 再集計

GitHub CLI と Python 3.12 を使用。下記は採取時の対象IDを固定し、Actions の読み取り権限で初回のジョブを取得する。API上の保存期間経過後は再取得できない場合がある。出力はイベント、項目、件数、中央値、P90、合計秒数の順。

```python
from collections import defaultdict
from datetime import datetime
import json
import math
import statistics
import subprocess

groups = {
    "push": {
        50855429852: "2026-12-21T17:14:22Z",
        50847861971: "2026-12-21T16:36:15Z",
        50843363413: "2026-12-21T16:13:57Z",
        50834457407: "2026-12-21T15:29:35Z",
        50830618725: "2026-12-21T15:10:29Z",
        50828619636: "2026-12-21T15:00:42Z",
        50809572428: "2026-12-21T13:19:20Z",
        50805258419: "2026-12-21T12:55:15Z",
        50804123774: "2026-12-21T12:48:32Z",
        50802855793: "2026-12-21T12:41:07Z",
        50801374048: "2026-12-21T12:32:27Z",
        50799632435: "2026-12-21T12:22:19Z",
        50798023379: "2026-12-21T12:13:06Z",
        50795944832: "2026-12-21T12:00:56Z",
        50792469425: "2026-12-21T11:39:33Z",
        50726575878: "2026-12-21T04:14:00Z",
        50714450015: "2026-12-21T02:27:58Z",
        50701085879: "2026-12-21T00:28:51Z",
        50700225609: "2026-12-21T00:20:48Z",
        50566896551: "2026-12-20T01:48:39Z",
    },
    "pull_request": {
        51211612216: "2026-12-23T00:46:24Z",
        51211186144: "2026-12-23T00:43:58Z",
        51208544236: "2026-12-23T00:28:53Z",
        51194453931: "2026-12-22T23:10:12Z",
        51194084973: "2026-12-22T23:08:12Z",
        51180620091: "2026-12-22T21:58:58Z",
        51079403198: "2026-12-22T14:14:55Z",
        51039262541: "2026-12-22T10:54:22Z",
        51029807036: "2026-12-22T10:06:21Z",
        50933619922: "2026-12-22T00:18:09Z",
        50932870703: "2026-12-22T00:13:35Z",
        50931276756: "2026-12-22T00:03:59Z",
        50920466241: "2026-12-21T23:01:05Z",
        50843708809: "2026-12-21T16:15:36Z",
        50842093479: "2026-12-21T16:07:39Z",
        50834522207: "2026-12-21T15:29:56Z",
        50833390226: "2026-12-21T15:24:09Z",
    },
}

def seconds(start, end):
    return int((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds())

for event, runs in groups.items():
    values = defaultdict(list)
    for run_id, created in runs.items():
        url = f"repos/s977043/dynamic-agent-topology/actions/runs/{run_id}/attempts/1/jobs?per_page=100"
        job, = json.loads(subprocess.check_output(["gh", "api", url]))["jobs"]
        assert job["name"] == "validate" and job["conclusion"] == "success"
        values["wait"].append(seconds(created, job["started_at"]))
        values["job"].append(seconds(job["started_at"], job["completed_at"]))
        values["total"].append(seconds(created, job["completed_at"]))
        for step in job["steps"]:
            if step["conclusion"] == "success":
                values[step["name"]].append(seconds(step["started_at"], step["completed_at"]))
    for name, v in sorted(values.items(), key=lambda p: -sum(p[1])):
        print(event, name, len(v), statistics.median(v), sorted(v)[math.ceil(.9 * len(v)) - 1], sum(v))
```
