"""Offline #390 research view. Only replay the versioned synthetic examples."""

import json
from copy import deepcopy
from html import escape
from pathlib import Path
import subprocess
import sys
import tempfile

import yaml

from agent_observability import render_table

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "fixtures/agent-observability/cases.yaml"


def replay():
    spec = yaml.safe_load(CASES.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        for case in spec["cases"]:
            name = case["name"]
            trace = tmp / (name + ".yaml")
            if "rawText" in case:
                trace = trace.with_suffix(".json")
                trace.write_text(case["rawText"], encoding="utf-8")
            elif "rawBytesHex" in case:
                trace.write_bytes(bytes.fromhex(case["rawBytesHex"]))
            else:
                trace.write_text(
                    yaml.safe_dump(case["trace"], sort_keys=False), encoding="utf-8"
                )
            args = [
                sys.executable,
                ROOT / "scripts/agent_observability.py",
                trace,
                "--as-of",
                spec["asOf"],
            ]
            if "topology" in case:
                args.extend(["--topology", ROOT / case["topology"]])
            if "topologyText" in case:
                topology = tmp / (name + ".topology.yaml")
                topology.write_text(case["topologyText"], encoding="utf-8")
                args.extend(["--topology", topology])
            if "staleAfterSeconds" in case:
                args.extend(["--stale-after-seconds", str(case["staleAfterSeconds"])])
            view = json.loads(subprocess.check_output(args))
            yield name, view


def trace_rows(views):
    for name, v in views:
        yield [
            name,
            v["execution"]["status"],
            v["verification"]["observedEvents"],
            v["verification"]["status"],
            v["authorization"]["status"],
            v["freshness"]["status"],
            ", ".join(v["diagnostics"]) or "—",
        ]


def joined_rows():
    from evidence_join import digest, join

    fixture = json.loads(
        (ROOT / "fixtures/evidence-join/synthetic.json").read_text(encoding="utf-8")
    )
    for name in (
        "baseline",
        "denied",
        "failed",
        "missing",
        "old-attempt",
        "conflict",
        "stale",
        "declared",
    ):
        plan, records = deepcopy((fixture["plan"], fixture["records"]))
        execution, qa = records[2:]
        if name == "denied":
            execution["data"]["authorization"] = "denied"
            qa["data"]["verification"] = "unknown"
        if name == "failed":
            qa["data"]["verification"] = "failed"
        if name == "declared":
            records[1]["data"]["mode"] = "declared"
        if name == "stale":
            qa["observedAt"] = "2026-12-18T23:59:59Z"
        # Only synthetic scenario setup. Freeze before introducing faults.
        if name in ("denied", "failed", "declared", "stale"):
            for row in records:
                plan["pins"][row["evidenceType"]] = row["artifactDigest"] = digest(row)
        if name == "missing":
            records.pop()
        if name == "old-attempt":
            qa["key"]["attemptRef"] = "try1"
        if name == "conflict":
            records.append(dict(qa, procedureRef="alternate"))
        result = join(plan, records)
        yield [
            name,
            result["execution"],
            result["verification"],
            result["authorization"],
            result["joinStatus"],
            "yes" if result["eligible"] else "no",
            ", ".join(result["reasonCodes"]) or "—",
        ]


def table(name, headers, rows):
    head = "".join(f'<th scope="col">{label}</th>' for label in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return f'<div tabindex="0" role="region" aria-labelledby="{name}-title"><table id="{name}" aria-labelledby="{name}-title"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def render(views):
    traces = table(
        "trace",
        ["ケース", "実行", "検証イベント数", "検証結果", "承認", "鮮度", "診断"],
        trace_rows(views),
    )
    results = table(
        "joined",
        ["ケース", "実行", "検証結果", "承認", "照合", "集計適格", "理由"],
        joined_rows(),
    )
    return (
        """<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>DAT | 合成記録の照合</title>
<style>
body{max-width:1160px;margin:auto;padding:3%;background:#f4f7fa;color:#17384a;font:15px/1.6 system-ui}
h1{font-size:1.6rem}h2{font-size:1.16rem;margin:1.6em 0 .35em}p{max-width:75ch}
div{overflow:auto;max-height:48vh;border-radius:9px;margin-top:12px}
table{border-spacing:0;width:100%;font:14px/1.5 monospace}
th,td{padding:10px;text-align:left;background:white;border-bottom:1px solid #dde8ec;white-space:nowrap}
tr:hover td{background:#e3f6f2}
td:first-child,th:first-child{position:sticky;left:0;z-index:1;white-space:normal;overflow-wrap:anywhere;min-width:7rem;max-width:28vw;box-shadow:2px 0 #d1dfe5}
th{position:sticky;top:0;z-index:2;background:#163747;color:white}
th:first-child{z-index:3}
td:last-child{min-width:9rem;max-width:42vw;overflow-wrap:anywhere;white-space:normal}
select{padding:7px;font:inherit}output,b{color:#06685c;font-weight:bold}
</style><body><b>DAT　/　合成データ・閲覧専用</b><h1>実行と検証の記録</h1>
<h2 id="trace-title">01　保存した実行記録</h2>
<p>基準時刻 """
        + escape(views[0][1]["asOf"])
        + """。実行終了や検証イベントから合格・許可は推定しません。unknown は不明です。</p>
<label>表示 <select><option>全ケース</option><option>診断あり</option><option>鮮度切れ</option><option>実行状態不明</option></select></label>　<output></output>
"""
        + traces
        + """
<h2 id="joined-title">02　共通証跡の照合実験</h2>
<p>上の記録は試行IDが不明なため、別の合成例を使用。基準時刻 2026-12-19T01:00:00Z。集計適格は失敗を含みます。照合の一致は承認を意味しません。</p>
"""
        + results
        + """
<script>
const menu=document.querySelector('select'), rows=document.querySelectorAll('#trace tbody tr');
function filter(){
 let count=0;
 for(const r of rows){
  const c=r.cells;
  r.hidden=![true,c[6].textContent!=='—',c[5].textContent==='stale',c[1].textContent==='unknown'][menu.selectedIndex];
  if(!r.hidden)count++;
 }
 document.querySelector('output').textContent=count+' / '+rows.length+' 件';
 document.querySelector('#trace').parentElement.scrollTop=0;
}
menu.addEventListener('change',filter);filter();
</script></body></html>"""
    )


if __name__ == "__main__":
    views = list(replay())
    print(
        "\n\n".join(render_table(v) for _, v in views)
        if sys.argv[1:] == ["--table"]
        else render(views)
    )
