#!/usr/bin/env python3
"""V09 on Fabric: reproduce the main aggregates from a downloaded Notebook (#351). Connects to nothing.

    python research/fabric-analytics-351/fabric/verify_export.py <notebook>.ipynb

Data comes from the `V09 EXPORT` lines of the Notebook output and aea_analyze.py from the payload in its source.
The aggregation uses nothing else and runs in an empty environment. The comparison after it needs this checkout and
requirements-ci.txt: the cell text, the canonical scripts and a fresh extraction. Exit 0 = same, 2 = not.
Keep the .ipynb out of the repository: it carries workspace and Lakehouse identifiers.
"""
from pathlib import Path
import base64
import gzip
import hashlib
import json
import re
import subprocess
import sys
import tempfile

import prepare_followup as f
from prepare_upload import c, e

LINE = re.compile(r"^V09 EXPORT (\w+)\.jsonl ([0-9a-f]{64}) (\S+)\s*$", re.MULTILINE)
CODE = re.compile(r'^PAYLOAD\["aea_analyze\.py"\] = \("([0-9a-f]{64})", "([^"]+)"\)$', re.MULTILINE)
RUNS = "experiments/EXP-001-t0-vs-t1/runs/pilot-codex"
# Fixed here, not read from the export (DECISION.md Limitations 1 and 2, curated seed).
EXCLUDED = {"all_18": {}, "excl_env_confounded_16": {"EXP-001-train-normalize-name-r01": "environment_confounded"}}


def joined(text):
    return "".join(text) if isinstance(text, list) else text or ""


def unpack(digest, packed):
    data = gzip.decompress(base64.b64decode(packed, validate=True))
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("content does not match its SHA-256")
    return data


def read_notebook(path):
    """({table: bytes}, analysis code) of the one cell that ran the current prepare_followup.py output."""
    wanted = f.cell().strip()
    cells = [x for x in json.loads(Path(path).read_text(encoding="utf-8"))["cells"] if x["cell_type"] == "code" and joined(x["source"]).strip() == wanted]
    if len(cells) != 1:
        raise ValueError(f"{len(cells)} cells hold the code of this repository, expected 1")
    output = "\n".join(joined(x.get("text")) + joined(x.get("data", {}).get("text/plain")) for x in cells[0]["outputs"])
    found = LINE.findall(output)
    if sorted(name for name, _, _ in found) != sorted(e.TABLES):
        raise ValueError(f"exported tables {sorted(name for name, _, _ in found)}")
    return {name: unpack(digest, packed) for name, digest, packed in found}, unpack(*CODE.search(joined(cells[0]["source"])).groups())


def isolated(tables, code):
    """Aggregates from the exported files only: no repository, environment variables or installed packages."""
    with tempfile.TemporaryDirectory() as tmp:
        for name, data in tables.items():
            (Path(tmp) / f"{name}.jsonl").write_bytes(data)
        (Path(tmp) / "aea_analyze.py").write_bytes(code)
        run = subprocess.run([sys.executable, "-I", "-S", "-B", "aea_analyze.py", "."], cwd=tmp, env={}, capture_output=True, text=True)
    if run.returncode:
        raise ValueError(f"analysis failed: {run.stderr[-300:]}")
    return json.loads(run.stdout)


def canonical():
    files = sorted((c.REPO_ROOT / RUNS).glob("*/evaluation.yaml"))

    def script(name, *args):
        return json.loads(subprocess.run([sys.executable, "-B", c.REPO_ROOT / "scripts" / name, *args], cwd=c.REPO_ROOT, capture_output=True, text=True, check=True).stdout)

    return {scope: {"summary": script("summarize_experiment.py", *[x for x in files if x.parent.name.rsplit("-", 1)[0] not in excluded]),
                    "comparison": script("compare_paired_blocks.py", "--baseline", "T0", "--candidate", "T1", *[f"--exclude={b}={r}" for b, r in excluded.items()], *files)}
            for scope, excluded in EXCLUDED.items()}


def rows_without_time(tables):
    return {name: sorted(json.dumps({k: v for k, v in row.items() if k != "ingested_at"}, sort_keys=True) for row in rows) for name, rows in tables.items()}


def verify(path):
    tables, code = read_notebook(path)
    result = isolated(tables, code)
    differences = c.diff_trees(canonical(), result)
    if differences:
        raise ValueError(f"differs from the canonical output: {differences[:5]}")
    rows = {name: [json.loads(line) for line in data.decode("utf-8").splitlines()] for name, data in tables.items()}
    fresh = e.build_real(c.load_json(c.ALLOWLIST_PATH), c.load_json(f.PLAN_ROOT / "contracts" / "curated-seed.json"))
    if rows_without_time(rows) != rows_without_time(fresh):
        raise ValueError("exported rows differ from a fresh extraction")
    return {"rows": {name: len(x) for name, x in rows.items()}, "tables": {name: hashlib.sha256(data).hexdigest() for name, data in tables.items()},
            "result_sha256": hashlib.sha256(json.dumps(result, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        print(json.dumps(verify(sys.argv[1]), indent=2, sort_keys=True))
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        print(f"rejected: {error}", file=sys.stderr)
        sys.exit(2)
