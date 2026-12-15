#!/usr/bin/env python3
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "agent_observability.py"
CASES = ROOT / "fixtures" / "agent-observability" / "cases.yaml"
EXAMPLES = ROOT / "examples" / "experiment-run"

failures = []


def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=ROOT,
    )


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


spec = yaml.safe_load(CASES.read_text(encoding="utf-8"))
as_of = spec["asOf"]

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    for case in spec["cases"]:
        name = case["name"]
        if "rawText" in case:
            path = tmp / f"{name}.json"
            path.write_text(case["rawText"], encoding="utf-8")
        elif "rawBytesHex" in case:
            path = tmp / f"{name}.yaml"
            path.write_bytes(bytes.fromhex(case["rawBytesHex"]))
        else:
            path = tmp / f"{name}.yaml"
            path.write_text(yaml.safe_dump(case["trace"], sort_keys=False), encoding="utf-8")
        args = [path, "--as-of", as_of]
        if "topology" in case:
            args += ["--topology", ROOT / case["topology"]]
        if "topologyText" in case:
            topology_path = tmp / f"{name}.topology.yaml"
            topology_path.write_text(case["topologyText"], encoding="utf-8")
            args += ["--topology", topology_path]
        if "staleAfterSeconds" in case:
            args += ["--stale-after-seconds", case["staleAfterSeconds"]]
        before = sha(path)
        first = run(*args)
        second = run(*args)
        if first.returncode != 0 or first.stderr:
            failures.append(f"{name}: exit {first.returncode}: {first.stderr}")
            continue
        if first.stdout != second.stdout:
            failures.append(f"{name}: same input and as-of must give identical output")
        if sha(path) != before:
            failures.append(f"{name}: input file must not be modified")
        view = json.loads(first.stdout)
        if view["source"]["name"] != path.name:
            failures.append(f"{name}: source.name {view['source']['name']!r}")
        if view["mode"] != "replay" or view["asOf"] != as_of:
            failures.append(f"{name}: mode/asOf {view['mode']!r} {view['asOf']!r}")
        actual = {k: v for k, v in view.items() if k not in {"schemaVersion", "mode", "asOf", "source"}}
        if actual != case["expect"]:
            failures.append(f"{name}: view differs\nexpected {json.dumps(case['expect'], sort_keys=True)}\nactual   {json.dumps(actual, sort_keys=True)}")
        if name == "rejected-identifiers-and-raw-fields":
            for leaked in ("CANARY", "<script", "/Users", "rm -rf", "prompt"):
                if leaked in first.stdout:
                    failures.append(f"{name}: output leaked {leaked!r}")

    # Existing sample traces: schema-valid, no diagnostics, and the view agrees with summary.
    for trace_name in ("T0-trace.yaml", "T1-trace.yaml"):
        trace_path = EXAMPLES / trace_name
        trace = yaml.safe_load(trace_path.read_text(encoding="utf-8"))
        result = run(trace_path, "--as-of", as_of)
        view = json.loads(result.stdout)
        if view["diagnostics"] or view["execution"]["status"] != "completed":
            failures.append(f"{trace_name}: expected a clean completed view, got {view['diagnostics']} {view['execution']}")
        if len(view["actors"]) != trace["summary"]["agentInvocations"]:
            failures.append(f"{trace_name}: actors must match summary.agentInvocations")
        if sum(e["count"] for e in view["edges"]["observed"]) != trace["summary"]["coordinationTransitions"]:
            failures.append(f"{trace_name}: observed handoffs must match summary.coordinationTransitions")

    # Table format keeps the replay label and the unknown axes visible.
    table = run(EXAMPLES / "T1-trace.yaml", "--as-of", as_of, "--format", "table")
    for text in ("mode: replay", "not a live feed", "execution: completed", "authorization: unknown", "freshness: unknown"):
        if text not in table.stdout:
            failures.append(f"table output must contain {text!r}")

    # Usage and I/O errors exit 2 without a view.
    for label, args in {
        "missing file": [tmp / "none.yaml", "--as-of", as_of],
        "as-of without timezone": [EXAMPLES / "T1-trace.yaml", "--as-of", "2026-12-15T12:00:00"],
        "negative threshold": [EXAMPLES / "T1-trace.yaml", "--as-of", as_of, "--stale-after-seconds", "-1"],
    }.items():
        result = run(*args)
        if result.returncode != 2 or result.stdout:
            failures.append(f"{label}: expected exit 2 with no stdout, got {result.returncode}")

if failures:
    print("\n".join(failures))
    sys.exit(1)
print(f"Agent observability projection passed: {len(spec['cases'])} synthetic cases.")
