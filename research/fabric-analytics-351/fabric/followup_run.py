# V03, V04, V05 and V09 on Fabric (#351). prepare_followup.py prints this after its payload and the helpers of v08_run.py.
# Needs the pilot_ tables of v08_run.py in the default Lakehouse. No backslash in this file.
from collections import Counter
def screen(case, spec, rows, a, c, x):
    """V04: differences between these rows and the canonical output, expect.json and the recorded values and states."""
    pairs = x.pair_rows(rows, spec, "synthetic", {}, {tuple(entry) for entry in case["registry"]}, [], {})
    by_run = {r["run_id"]: r for r in rows}
    return (c.diff_trees(case["canonical"], a.compare(rows, spec, {}))
            + c.diff_trees(case["blocks"], {p["block_id"]: {k: p[k] for k in ["comparable", "reject_reasons"]} for p in pairs})
            + c.diff_trees(case["cells"], {run_id: {k: by_run.get(run_id, {}).get(k) for k in cells} for run_id, cells in case["cells"].items()}))
def panel(pairs, decisions, scope, expected):
    """V03: (title, bars) of one scope. The recorded decision is named only as what its own scope allows."""
    rows = [p for p in pairs if p["comparison_scope"] == scope]
    (judgment,) = [d for d in decisions if d["decision_ref"].endswith("#judgment")]
    basis = judgment["scope"] == scope
    assert basis or scope in judgment["sensitivity_scopes"], "scope unknown to the decision"
    assert {(p["decision_ref"], p["decision_scope_match"]) for p in rows} == {(judgment["decision_ref"], "basis") if basis else (None, "sensitivity_only")}, "decision linked to the wrong scope"
    left_out = [p for p in rows if p["structural_status"] == "excluded"]
    assert all(p["exclusion_reason_code"] and p["exclusion_ref"] for p in left_out), "exclusion without reason"
    bars = sorted((p["block_id"], p["total_tokens_ratio"]) for p in rows if p["structural_status"] == "paired")
    assert len(bars) + len(left_out) == len(rows), "unexpected pair status"
    content = [bars, sorted([p["block_id"], p["exclusion_reason_code"], p["exclusion_ref"]] for p in left_out)]
    assert sha(json.dumps(content, ensure_ascii=False, sort_keys=True)) == expected, "blocks, ratios or exclusions differ from the record"
    note = "Decision on this scope: " + judgment["value"] if basis else "Sensitivity only. Decision (" + judgment["value"] + ") was made on " + judgment["scope"]
    title = scope + ": " + str(len(bars)) + " pairs"
    for p in left_out:
        title += ", without " + p["block_id"].replace("EXP-001-", "") + " (" + p["exclusion_reason_code"] + ")"
    return title + chr(10) + note, bars
def attempt_lines(attempts, runs, conditions, expected):
    """V05: recorded attempts beside the denominator. No rate is derived from them."""
    known = {r["run_id"] for r in runs}
    assert len(known) == len(runs) and {k: v["runs"] for k, v in conditions.items()} == Counter(r["condition"] for r in runs), "the denominator is not the complete runs"
    assert all(x["excluded_from_complete_denominator"] is True and x["run_id"] in known for x in attempts), "attempt inside the denominator"
    columns = ["attempt_id", "run_id", "record_level", "failure_class", "excluded_from_complete_denominator", "counts_as_attempt", "source_path", "source_anchor"]
    assert sha(json.dumps(sorted([x[k] for k in columns] for x in attempts), ensure_ascii=False, sort_keys=True)) == expected, "attempts differ from the curated record"
    levels = Counter(x["record_level"] for x in attempts)
    lines = ["complete runs " + str(len(runs)) + ", by condition " + json.dumps({k: v["runs"] for k, v in sorted(conditions.items())}),
             "recorded attempts " + str(len(attempts)) + " " + json.dumps(dict(sorted(levels.items()))) + ", outside the denominator; unrecorded attempts: unknown"]
    for x in sorted(attempts, key=lambda x: x["attempt_id"]):
        lines.append(" | ".join([x["attempt_id"], x["record_level"], x["failure_class"], "counts as attempt: " + (x["counts_as_attempt"] or "not recorded"), x["source_path"]]))
    return lines
def restore(rows):
    """Rows as aea_extract.py writes them: the JSON text columns become structures again."""
    return [{k: json.loads(v) if k in NESTED else v for k, v in row.items()} for row in rows]
def export_lines(tables):
    """V09: one line per table, name, SHA-256 and the gzip + base64 JSON Lines."""
    out = []
    for t in DDL:
        data = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + chr(10) for row in restore(tables[t])).encode("utf-8")
        out.append(" ".join(["V09 EXPORT", t + ".jsonl", hashlib.sha256(data).hexdigest(), base64.b64encode(gzip.compress(data, 9, mtime=0)).decode("ascii")]))
    return out
# FOLLOWUP SPARK FROM HERE
from pyspark.sql import functions as F
spark.conf.set("spark.sql.session.timeZone", "UTC")
WORK = Path(tempfile.mkdtemp())
CODE_DIR = WORK / "repo" / "plan" / "scripts"
CODE_DIR.mkdir(parents=True)
for name, (expected, packed) in PAYLOAD.items():
    (CODE_DIR / name).write_bytes(gzip.decompress(base64.b64decode(packed)))
    actual = hashlib.sha256((CODE_DIR / name).read_bytes()).hexdigest()
    assert actual == expected, name
    print("file", name, actual)
sys.path.insert(0, str(CODE_DIR))
import aea_analyze as a, aea_contract as c, aea_extract as x
EXPECTED = json.loads((CODE_DIR / "expected.json").read_text(encoding="utf-8"))
def kept():
    """Rows and versions of the real tables."""
    out = {}
    for t in DDL:
        df = spark.table("pilot_" + t).where(F.col("snapshot_id") == SNAPSHOT_ID)
        if t == "snapshot":
            df = df.withColumn("ingested_at", F.date_format("ingested_at", "yyyy-MM-dd'T'HH:mm:ss.SSSSSSxxx"))
        out[t] = [row.asDict(recursive=True) for row in df.collect()]
    return out, {t: spark.sql("DESCRIBE HISTORY pilot_" + t).agg(F.max("version")).first()[0] for t in DDL}
real, versions = kept()
# V04: the synthetic cases go through a Delta table of their own, which this run creates and drops.
SYN_DDL = "case_name string NOT NULL, " + DDL["run"]
for name in ["source_path", "source_blob_sha", "run_meta_blob_sha"]:
    SYN_DDL = SYN_DDL.replace(name + " string" + REQ, name + " string")
SYN = "scratch_syn_" + WORK.name.lower().replace("-", "_")
sent = [dict(row, case_name=name) for name, case in EXPECTED["cases"].items() for row in case["rows"]]
try:
    spark.sql("CREATE TABLE " + SYN + " (" + SYN_DDL + ") USING DELTA")
    spark.createDataFrame(sent, SYN_DDL).write.format("delta").mode("append").saveAsTable(SYN)
    back = [row.asDict(recursive=True) for row in spark.table(SYN).collect()]
finally:
    spark.sql("DROP TABLE IF EXISTS " + SYN)
assert not spark.catalog.tableExists(SYN), "synthetic table is still there"
assert canon(back) == canon(sent), "Delta round trip changed a synthetic row"
for name, case in EXPECTED["cases"].items():
    rows = [{k: v for k, v in row.items() if k != "case_name"} for row in back if row["case_name"] == name]
    problems = screen(case, EXPECTED["spec"], rows, a, c, x)
    assert not problems, (name, problems)
    print("V04", name, "runs", len(rows), "status", case["canonical"]["status"], json.dumps({b.replace("SYN-", ""): v["reject_reasons"] or "comparable" for b, v in case["blocks"].items()}))
again, versions_again = kept()
assert versions_again == versions and all(canon(again[t]) == canon(real[t]) for t in DDL), "real tables moved"
print("V04 PASS", len(EXPECTED["cases"]), "cases,", len(back), "rows, synthetic table dropped, real tables unchanged", json.dumps(versions))
# Aggregates of the real rows, from Delta only.
DATA = WORK / "data"
DATA.mkdir()
for line in export_lines(real):
    _, _, name, digest, packed = line.split(" ")
    (DATA / name).write_bytes(gzip.decompress(base64.b64decode(packed)))
result = a.analyze(DATA)
digest = sha(json.dumps(result, ensure_ascii=False, sort_keys=True))
assert digest == EXPECTED["result"], "aggregates differ from the local result"
print("aggregates SHA-256", digest)
(conditions,) = [v["conditions"] for v in result["all_18"]["summary"].values()]
for line in attempt_lines(real["attempt"], real["run"], conditions, EXPECTED["shown"]["attempts"]):
    print("V05", line)
import matplotlib.pyplot as plt
fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
for ax, scope in zip(axes, ["all_18", "excl_env_confounded_16"]):
    title, bars = panel(real["pair"], real["decision"], scope, EXPECTED["shown"]["panels"][scope])
    ax.barh([b.replace("EXP-001-", "") for b, _ in bars], [ratio for _, ratio in bars])
    ax.axvline(1, color="black", linewidth=1)
    ax.set_title(title, fontsize=10)
    print("V03", title.replace(chr(10), " | "), "| token ratio", result[scope]["comparison"]["meanTotalTokensRatio"])
axes[1].set_xlabel("T1 / T0 total tokens per paired block (1 = same tokens)")
fig.tight_layout()
plt.show()
shutil.rmtree(WORK)
print("PASS spark", spark.version, "python", sys.version.split()[0], "| work folder removed", not WORK.exists())
# V09: what verify_export.py reads from the downloaded Notebook.
for line in export_lines(real):
    print(line)
