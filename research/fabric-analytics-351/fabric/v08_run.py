# V08 on Fabric (#351). Paste after the cell printed by prepare_upload.py, with aea_pilot_lh as the default Lakehouse.
import base64, gzip, hashlib, json, sys
from pathlib import Path
# 1. Ingest: files -> Lakehouse Files, checked against the SHA-256 computed before sending.
ROOT = Path("/lakehouse/default/Files/aea") / SNAPSHOT_ID
ROOT.mkdir(parents=True, exist_ok=True)
written = [(ROOT / name).write_bytes(gzip.decompress(base64.b64decode(packed))) for name, (sha, packed) in PAYLOAD.items()]
assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha for name, (sha, packed) in PAYLOAD.items()), "upload changed"
sys.path.insert(0, str(ROOT))
import aea_analyze as a
TABLES = ["snapshot", "run", "attempt", "pair", "decision"]
source = {t: a.read_table(ROOT, t) for t in TABLES}
# 2. Normalize: nested snapshot columns become JSON text, everything else keeps its type. Files -> Delta -> read back.
NESTED = ["sources", "experiment_spec", "curated_seed"]
flat = {t: [{k: json.dumps(v, ensure_ascii=False, sort_keys=True) if k in NESTED else v for k, v in row.items()} for row in source[t]] for t in TABLES}
frames = {t: spark.read.json(spark.sparkContext.parallelize([json.dumps(row) for row in flat[t]])) for t in TABLES}
saved = [frames[t].write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable("aea_" + t) for t in TABLES]
back = {t: [row.asDict(recursive=True) for row in spark.table("aea_" + t).collect()] for t in TABLES}
key = lambda row: json.dumps(row, sort_keys=True)
assert all(sorted(back[t], key=key) == sorted(flat[t], key=key) for t in TABLES), "Delta round trip changed a row"
# 3. Compare: aggregates from the Delta rows only.
OUT = Path("/tmp/aea_delta")
OUT.mkdir(exist_ok=True)
restored = {t: [{k: json.loads(v) if k in NESTED else v for k, v in row.items()} for row in back[t]] for t in TABLES}
dumped = [(OUT / (t + ".jsonl")).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in restored[t]), encoding="utf-8") for t in TABLES]
result = a.analyze(OUT)
spark.createDataFrame([(SNAPSHOT_ID, scope, json.dumps(v, ensure_ascii=False, sort_keys=True)) for scope, v in result.items()], "snapshot_id string, comparison_scope string, result_json string").write.format("delta").mode("overwrite").saveAsTable("aea_v08_result")
final = {r["comparison_scope"]: json.loads(r["result_json"]) for r in spark.table("aea_v08_result").collect()}
assert final == result, "result round trip changed"
# 4. SQL cross-check of the Python aggregates.
sql = {r["condition"]: r for r in spark.sql("SELECT condition, count(*) n, avg(total_tokens) tokens, avg(wall_clock_ms) ms FROM aea_run GROUP BY condition").collect()}
means = final["all_18"]["summary"]["EXP-001-t0-vs-t1"]["conditions"]
assert all(sql[k]["n"] == means[k]["runs"] and abs(sql[k]["tokens"] - means[k]["meanTotalTokens"]) < 1e-9 * sql[k]["tokens"] and abs(sql[k]["ms"] - means[k]["meanWallClockMs"]) < 1e-9 * sql[k]["ms"] for k in ["T0", "T1"]), "SQL differs"
text = json.dumps(final, ensure_ascii=False, sort_keys=True)
print("V08 rows", {t: len(back[t]) for t in TABLES}, "spark", spark.version, "python", sys.version.split()[0])
print("V08 result sha256", hashlib.sha256(text.encode("utf-8")).hexdigest())
print("V08 paired", {scope: v["comparison"]["pairedBlockCount"] for scope, v in final.items()}, "token ratio", {scope: v["comparison"]["meanTotalTokensRatio"] for scope, v in final.items()})
# 5. Chart from the Delta pair table. The decision was made on all 18 runs; the 16-run scope is sensitivity only (V03).
import matplotlib.pyplot as plt
pdf = spark.sql("SELECT block_id, comparison_scope, total_tokens_ratio, structural_status FROM aea_pair WHERE comparison_scope = 'all_18' ORDER BY block_id").toPandas()
fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.barh([b.replace("EXP-001-", "") for b in pdf["block_id"]], pdf["total_tokens_ratio"])
line = ax.axvline(1, color="black", linewidth=1)
title = ax.set_title("T1 / T0 total tokens per paired block (EXP-001, all 18 runs)\nRecorded decision: Keep T0 (made on these 18 runs)")
label = ax.set_xlabel("ratio (1 = same tokens)")
fig.tight_layout()
plt.show()
