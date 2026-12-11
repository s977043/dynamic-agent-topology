# V08 on Fabric (#351). Paste after the cell printed by prepare_upload.py, with aea_pilot_lh as the default Lakehouse.
# No backslash in this file: pasting turned it into a yen sign once.
import base64, gzip, hashlib, json, shutil, sys, tempfile
from pathlib import Path
NESTED = ["sources", "experiment_spec", "curated_seed"]  # kept as JSON text in Delta
REQ = " NOT NULL"
DDL = {
    "snapshot": "snapshot_id string NOT NULL, run_kind string NOT NULL, source_repo string NOT NULL, source_commit string NOT NULL, sources string NOT NULL, allowlist_version string NOT NULL, transform_version string NOT NULL, stable_input_digest string NOT NULL, expected_run_count bigint NOT NULL, expected_pair_count bigint NOT NULL, experiment_spec string NOT NULL, curated_seed string NOT NULL, ingested_at timestamp NOT NULL",
    "run": "snapshot_id string NOT NULL, run_id string NOT NULL, run_kind string NOT NULL, experiment string NOT NULL, scenario string NOT NULL, block_id string NOT NULL, condition string NOT NULL, runtime string NOT NULL, model string NOT NULL, effort string, repetition bigint, execution_order bigint, task_success boolean NOT NULL, regression_detected boolean NOT NULL, acceptance_passed bigint NOT NULL, acceptance_total bigint NOT NULL, topology_adherence double, topology_adherence_state string NOT NULL, boundary_violations bigint NOT NULL, handoff_failures bigint NOT NULL, human_interventions bigint NOT NULL, required_gates bigint NOT NULL, passed_gates bigint NOT NULL, evidence_completeness double NOT NULL, verifier_false_accept boolean, verifier_false_accept_state string NOT NULL, agent_invocations bigint NOT NULL, coordination_transitions bigint NOT NULL, wall_clock_ms bigint NOT NULL, input_tokens bigint, output_tokens bigint, total_tokens bigint, total_tokens_state string NOT NULL, verdict string NOT NULL, source_path string NOT NULL, source_blob_sha string NOT NULL, run_meta_blob_sha string NOT NULL",
    "attempt": "snapshot_id string NOT NULL, attempt_id string NOT NULL, run_id string NOT NULL, record_level string NOT NULL, failure_class string NOT NULL, excluded_from_complete_denominator boolean NOT NULL, counts_as_attempt string, source_path string NOT NULL, source_anchor string NOT NULL, source_blob_sha string NOT NULL",
    "pair": "snapshot_id string NOT NULL, experiment string NOT NULL, scenario string NOT NULL, block_id string NOT NULL, comparison_scope string NOT NULL, baseline_run_id string, baseline_source_path string, baseline_source_blob_sha string, candidate_run_id string, candidate_source_path string, candidate_source_blob_sha string, structural_status string NOT NULL, comparable boolean NOT NULL, reject_reasons array<string> NOT NULL, exclusion_reason_code string, exclusion_ref string, evidence_gate_state string NOT NULL, decision_ref string, decision_scope_match string NOT NULL, delta_task_success bigint, delta_regression_detected bigint, delta_human_interventions bigint, delta_boundary_violations bigint, delta_total_tokens bigint, delta_wall_clock_ms bigint, total_tokens_ratio double, wall_clock_ms_ratio double, null_reasons array<string> NOT NULL",
    "decision": "snapshot_id string NOT NULL, decision_ref string NOT NULL, kind string NOT NULL, target string, criterion bigint, value string NOT NULL, scope string NOT NULL, sensitivity_scopes array<string> NOT NULL, source_path string NOT NULL, source_anchor string NOT NULL, source_blob_sha string NOT NULL",
}
def canon(rows):
    """Order-free text form that keeps 1, 1.0, true, null and a missing key apart."""
    return sorted(json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows)
def flatten(rows):
    return [{k: json.dumps(v, ensure_ascii=False, sort_keys=True) if k in NESTED else v for k, v in row.items()} for row in rows]
def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
def untimed(tables):
    """Row text without ingested_at, the one column that may differ between two ingests of a snapshot."""
    return {t: canon([{k: v for k, v in row.items() if k != "ingested_at"} for row in rows]) for t, rows in tables.items()}
def decide(existing, rows):
    """An existing snapshot is compared and never replaced."""
    if not any(existing.values()):
        return "written"
    assert untimed(existing) == untimed(rows), "existing rows differ; not replaced"
    return "unchanged"
def sql_agrees(rows, means):
    found = {r["condition"]: r for r in rows}
    assert len(rows) == 2 and set(found) == set(means) == {"T0", "T1"}, "SQL conditions: " + str(sorted(found))
    for k, m in means.items():
        for value, expected in [(found[k]["n"], m["runs"]), (found[k]["tokens"], m["meanTotalTokens"]), (found[k]["ms"], m["meanWallClockMs"])]:
            assert abs(value - expected) <= 1e-9 * abs(expected), "SQL differs: " + k
# SPARK FROM HERE
from pyspark.sql import functions as F
spark.conf.set("spark.sql.session.timeZone", "UTC")
FILES = Path("/lakehouse/default/Files")
# 1. Unpack outside the Lakehouse and check the SHA-256 computed before sending.
STAGE = Path(tempfile.mkdtemp())
for name, (expected, packed) in PAYLOAD.items():
    (STAGE / name).write_bytes(gzip.decompress(base64.b64decode(packed)))
    actual = hashlib.sha256((STAGE / name).read_bytes()).hexdigest()
    assert actual == expected, name
    print("V08 file", name, actual)
sys.path.insert(0, str(STAGE))
import aea_analyze as a
source = {t: flatten(a.read_table(STAGE, t)) for t in DDL}
# 2. Files and Delta tables with declared types, written only when the snapshot is new.
def read_back(t, prefix="pilot_"):
    df = spark.table(prefix + t).where(F.col("snapshot_id") == SNAPSHOT_ID)
    if t == "snapshot":
        df = df.withColumn("ingested_at", F.date_format("ingested_at", "yyyy-MM-dd'T'HH:mm:ss.SSSSSSxxx"))
    return [row.asDict(recursive=True) for row in df.collect()]
def ingest(rows, prefix="pilot_", folder="aea"):
    for t in DDL:
        spark.sql("CREATE TABLE IF NOT EXISTS " + prefix + t + " (" + DDL[t] + ") USING DELTA")
    if decide({t: read_back(t, prefix) for t in DDL}, rows) == "unchanged":
        return "unchanged"
    (FILES / folder / SNAPSHOT_ID).mkdir(parents=True, exist_ok=True)
    for name in PAYLOAD:
        (FILES / folder / SNAPSHOT_ID / name).write_bytes((STAGE / name).read_bytes())
    for t in DDL:
        df = spark.createDataFrame(rows[t], DDL[t].replace("ingested_at timestamp", "ingested_at string"))
        if t == "snapshot":
            df = df.withColumn("ingested_at", F.to_timestamp("ingested_at"))
        df.write.format("delta").mode("append").saveAsTable(prefix + t)
    return "written"
def state(prefix="pilot_", folder="aea"):
    """What must not move when the same snapshot comes again."""
    rows = {t: read_back(t, prefix) for t in DDL}
    out = Path(tempfile.mkdtemp())
    for t in DDL:
        restored = [{k: json.loads(v) if k in NESTED else v for k, v in row.items()} for row in rows[t]]
        (out / (t + ".jsonl")).write_text("".join(json.dumps(row, ensure_ascii=False) + chr(10) for row in restored), encoding="utf-8")
    result = a.analyze(out)
    files = [hashlib.sha256((FILES / folder / SNAPSHOT_ID / name).read_bytes()).hexdigest() for name in sorted(PAYLOAD)]
    versions = {t: spark.sql("DESCRIBE HISTORY " + prefix + t).agg(F.max("version")).first()[0] for t in DDL}
    return rows, result, {"versions": versions, "rows": {t: len(rows[t]) for t in DDL}, "ingested_at": rows["snapshot"][0]["ingested_at"], "files": sha(" ".join(files)),
                          "digest": rows["snapshot"][0]["stable_input_digest"], "sources": sha(rows["snapshot"][0]["sources"]), "result": sha(json.dumps(result, ensure_ascii=False, sort_keys=True))}
def check_schema(prefix):
    for t in DDL:
        declared = [(c.split()[0], c.split()[1], not c.endswith(REQ)) for c in DDL[t].split(", ")]
        actual = [(f.name, f.dataType.simpleString(), f.nullable) for f in spark.table(prefix + t).schema.fields]
        assert sorted(declared) == sorted(actual), (t, set(declared) ^ set(actual))
# First ingest into empty scratch tables of this run: every row comes back as sent, ingested_at included.
SCRATCH = "scratch_" + STAGE.name.lower().replace("-", "_") + "_"
try:
    assert ingest(source, SCRATCH, SCRATCH) == "written"
    check_schema(SCRATCH)
    assert all(canon(read_back(t, SCRATCH)) == canon(source[t]) for t in DDL), "Delta round trip changed a row"
    fresh = state(SCRATCH, SCRATCH)[2]
finally:
    for t in DDL:
        spark.sql("DROP TABLE IF EXISTS " + SCRATCH + t)
    shutil.rmtree(FILES / SCRATCH, ignore_errors=True)
print("V08 first ingest into empty tables: written, all rows equal", fresh["rows"])
# The kept tables.
kept = ingest(source)
check_schema("pilot_")
rows, result, before = state()
assert untimed(rows) == untimed(source) and before["result"] == fresh["result"], "kept tables differ"
print("V08 schema", {t: len(DDL[t].split(", ")) for t in DDL}, "columns match declared type and nullability")
print("V06 ingest into kept tables:", kept, "| payload ingested_at", source["snapshot"][0]["ingested_at"], "| stored", before["ingested_at"])
# 3. V06: the same snapshot again, at another time, with a changed row, and a synthetic one in its own table.
retimed = dict(source, snapshot=[dict(source["snapshot"][0], ingested_at="2026-01-01T00:00:00.000001+00:00")])
for label, again in [("same", source), ("other time", retimed)]:
    assert ingest(again) == "unchanged" and state()[2] == before, label
changed = dict(source, run=[dict(source["run"][0], input_tokens=source["run"][0]["input_tokens"] + 1)] + source["run"][1:])
try:
    refused = "accepted: " + ingest(changed)
except AssertionError as error:
    refused = str(error)
assert refused == "existing rows differ; not replaced" and state()[2] == before, refused
spark.createDataFrame([("snap-syn-w06", "synthetic", "SYN-ok-b1-T0", 1000), ("snap-syn-w06", "synthetic", "SYN-ok-b1-T1", 2000)], "snapshot_id string, run_kind string, run_id string, input_tokens bigint").write.format("delta").mode("overwrite").saveAsTable("syn_w06_run")
assert spark.table("syn_w06_run").count() == 2 and state()[2] == before, "real snapshot moved"
print("V06 again: unchanged | other time: unchanged | changed row:", refused, "| synthetic beside it: no change")
print("V06 state", json.dumps(before, sort_keys=True))
# 4. V07: every run, pair, attempt and decision row points to a source of the snapshot.
known = {(s["path"], s["blob_sha"]) for s in json.loads(source["snapshot"][0]["sources"])}
refs = [(r["source_path"], r["source_blob_sha"]) for t in ["run", "attempt", "decision"] for r in read_back(t)]
refs += [(r["source_path"].replace("evaluation.yaml", "run-meta.yaml"), r["run_meta_blob_sha"]) for r in read_back("run")]
refs += [(r[side + "_source_path"], r[side + "_source_blob_sha"]) for r in read_back("pair") for side in ["baseline", "candidate"]]
assert all(ref in known for ref in refs), "untraceable row"
print("V07 source references", len(refs), "untraceable 0, sources", len(known))
# 5. SQL beside the Python aggregates.
means = result["all_18"]["summary"]["EXP-001-t0-vs-t1"]["conditions"]
totals = spark.sql("SELECT condition, count(*) n, avg(total_tokens) tokens, avg(wall_clock_ms) ms FROM pilot_run WHERE snapshot_id = '" + SNAPSHOT_ID + "' GROUP BY condition ORDER BY condition").collect()
sql_agrees(totals, means)
for r in totals:
    m = means[r["condition"]]
    print("V08 SQL", r["condition"], r["n"], r["tokens"], r["ms"], "| Python", m["runs"], m["meanTotalTokens"], m["meanWallClockMs"])
print("V08 paired", {s: v["comparison"]["pairedBlockCount"] for s, v in result.items()}, "token ratio", {s: v["comparison"]["meanTotalTokensRatio"] for s, v in result.items()})
print("V08 PASS spark", spark.version, "python", sys.version.split()[0])
# 6. Chart of the 18-run scope, the basis of the recorded decision (V03).
import matplotlib.pyplot as plt
confounded = {x["blockId"] for x in json.loads(source["snapshot"][0]["curated_seed"])["exclusions"]}
pairs = sorted((r["block_id"], r["total_tokens_ratio"]) for r in read_back("pair") if r["comparison_scope"] == "all_18")
fig, ax = plt.subplots(figsize=(9, 4.3))
ax.barh([b.replace("EXP-001-", "") + (" *" if b in confounded else "") for b, _ in pairs], [ratio for _, ratio in pairs])
ax.axvline(1, color="black", linewidth=1)
ax.set_title("T1 / T0 total tokens per paired block (EXP-001, all 18 runs)" + chr(10) + "Recorded decision: Keep T0 (made on these 18 runs)")
ax.set_xlabel("ratio (1 = same tokens)   * environment differs between T0 and T1: descriptive only")
fig.tight_layout()
plt.show()
