#!/usr/bin/env python3
"""Pre-send check of W06 and the row checks of the Notebook code (#351, PR-C). Sends nothing; needs no Spark."""
from pathlib import Path
import base64
import gzip
import json
import shutil
import subprocess
import sys
import tempfile

PLAN_ROOT = Path(__file__).resolve().parents[1]
TOOL = PLAN_ROOT / "fabric" / "prepare_upload.py"
FIXTURE = PLAN_ROOT / "fixtures/synthetic/cases/ok-pair/SYN-ok-b1-T0-evaluation.yaml"
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"{'ok  ' if ok else 'FAIL'} {name}{'' if ok else f': {detail}'}")


def run(*args):
    return subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True, text=True)


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    extracted = run(PLAN_ROOT / "scripts" / "aea_extract.py", "--out", tmp / "good")
    good = tmp / "good" / json.loads(extracted.stdout)["snapshot_id"]
    accepted = run(TOOL, good)
    scope = {}
    exec(accepted.stdout, scope)
    sent = {name: gzip.decompress(base64.b64decode(packed)) for name, (_sha, packed) in scope.get("PAYLOAD", {}).items()}
    expected = {p.name: p.read_bytes() for p in good.iterdir()} | {"aea_analyze.py": (PLAN_ROOT / "scripts" / "aea_analyze.py").read_bytes()}
    check("the allowlisted snapshot is accepted and packed unchanged", accepted.returncode == 0 and sent == expected, accepted.stderr)

    def refuse(name, change, needle):
        bad = tmp / name.replace(" ", "-") / good.name
        shutil.copytree(good, bad)
        target = change(bad) or bad
        result = run(TOOL, target)
        check(f"refused without output: {name}", result.returncode == 2 and result.stdout == "" and needle in result.stderr, result.stderr)

    def edit(file, old, new):
        def change(bad):
            text = (bad / file).read_text(encoding="utf-8")
            assert old in text
            (bad / file).write_text(text.replace(old, new, 1), encoding="utf-8")
        return change

    refuse("synthetic file outside the allowlist", lambda bad: shutil.copy(FIXTURE, bad) and None, "files must be exactly")
    refuse("missing table", lambda bad: (bad / "attempt.jsonl").unlink(), "files must be exactly")
    refuse("changed value", edit("run.jsonl", '"input_tokens": 60182', '"input_tokens": 60183'), "run: differs")
    refuse("added field", edit("run.jsonl", '{"acceptance_passed"', '{"notes": "x", "acceptance_passed"'), "run: differs")
    stamp = json.loads((good / "snapshot.jsonl").read_text(encoding="utf-8"))["ingested_at"]
    for name, value in (("text in ingested_at", "note " + stamp), ("ingested_at without a time zone", "2026-12-11T00:00:00"),
                        ("ingested_at in another zone", "2026-12-11T09:00:00+09:00")):
        refuse(name, edit("snapshot.jsonl", stamp, value), "ingested_at: not the UTC form")
    refuse("impossible date in ingested_at", edit("snapshot.jsonl", stamp, "2026-13-11T00:00:00+00:00"), "rejected: ")
    refuse("synthetic run kind", edit("run.jsonl", '"run_kind": "real"', '"run_kind": "synthetic"'), "run: differs")
    refuse("another snapshot id", lambda bad: bad.rename(bad.parent / "snap-other"), "directory name")

    def linked_directory(bad):
        real = bad.rename(bad.parent / "real")
        bad.symlink_to(real, target_is_directory=True)

    def linked_table(bad):
        real = (bad / "run.jsonl").rename(bad.parent / "run.jsonl")
        (bad / "run.jsonl").symlink_to(real)

    refuse("symlinked directory", linked_directory, "rejected: ")
    refuse("symlinked table", linked_table, "rejected: ")

    # Notebook code: the part before the first Spark call is plain Python.
    notebook = {}
    exec((PLAN_ROOT / "fabric" / "v08_run.py").read_text(encoding="utf-8").split("# SPARK FROM HERE")[0], notebook)
    canon, flatten, DDL, NESTED = (notebook[k] for k in ("canon", "flatten", "DDL", "NESTED"))
    source = {t: [json.loads(line) for line in (good / f"{t}.jsonl").read_text(encoding="utf-8").splitlines()] for t in DDL}
    check("the row check accepts reordered rows", canon([{"n": 1}, {"n": 2}]) == canon([{"n": 2}, {"n": 1}]))
    for name, other in (("1.0", {"n": 1.0}), ("true", {"n": True}), ("text", {"n": "1"}), ("null", {"n": None}), ("a missing key", {})):
        check(f"the row check tells 1 from {name}", canon([{"n": 1}]) != canon([other]))
    decide, sql_agrees = notebook["decide"], notebook["sql_agrees"]

    def fails(action, needle):
        try:
            action()
        except AssertionError as error:
            return needle in str(error)
        return False

    flat = {t: flatten(rows) for t, rows in source.items()}
    later = flat | {"snapshot": [flat["snapshot"][0] | {"ingested_at": "2026-01-01T00:00:00.000001+00:00"}]}
    changed = flat | {"run": [flat["run"][0] | {"input_tokens": 1}] + flat["run"][1:]}
    check("a new snapshot is written", decide({t: [] for t in flat}, flat) == "written")
    check("the same snapshot is left unchanged", decide(flat, flat) == "unchanged")
    check("the same snapshot at another time is left unchanged", decide(flat, later) == "unchanged")
    check("a changed row is refused", fails(lambda: decide(flat, changed), "not replaced"))
    check("a half-written snapshot is refused", fails(lambda: decide(flat | {"decision": []}, flat), "not replaced"))
    means = {"T0": {"runs": 9, "meanTotalTokens": 10.0, "meanWallClockMs": 5.0}, "T1": {"runs": 9, "meanTotalTokens": 20.0, "meanWallClockMs": 6.0}}
    sql = [{"condition": k, "n": m["runs"], "tokens": m["meanTotalTokens"], "ms": m["meanWallClockMs"]} for k, m in means.items()]
    check("matching SQL totals pass", sql_agrees(sql, means) is None)
    check("no SQL rows are refused", fails(lambda: sql_agrees([], means), "SQL conditions"))
    check("a missing SQL condition is refused", fails(lambda: sql_agrees(sql[:1], means), "SQL conditions"))
    check("a different SQL value is refused", fails(lambda: sql_agrees([sql[0], sql[1] | {"tokens": 20.001}], means), "SQL differs"))
    KINDS = {"string": str, "timestamp": str, "bigint": int, "double": float, "boolean": bool, "array<string>": list}

    def misfits(tables):
        out = []
        for t, ddl in DDL.items():
            columns = {name: (kind, rest) for name, kind, *rest in (column.split() for column in ddl.split(", "))}
            for row in flatten(tables[t]):
                if set(row) != set(columns):
                    out.append((t, sorted(set(row) ^ set(columns))))
                out += [(t, k, v) for k, v in row.items() if k in columns and
                        not (type(v) is KINDS[columns[k][0]] or (v is None and not columns[k][1]))]
        return out

    check("the declared columns, types and nulls fit every row", misfits(source) == [], misfits(source)[:3])
    check("a type change does not fit", misfits(source | {"run": [source["run"][0] | {"input_tokens": 1.0}]}) != [])
    check("a null in a required column does not fit", misfits(source | {"run": [source["run"][0] | {"verdict": None}]}) != [])
    check("nested columns survive the text form", all(json.loads(flatten([row])[0][k]) == row[k] for row in source["snapshot"] for k in NESTED))

print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(not all(results))
