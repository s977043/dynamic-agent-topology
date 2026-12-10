# W04 smoke test. SYNTHETIC ONLY: values copied from fixtures/synthetic/cases/{ok-pair,na-null-missing-zero}.
from pyspark.sql import functions as F
cols = "run_id string, block_id string, condition string, input_tokens long, output_tokens long, wall_clock_ms long, human_interventions long, verifier_false_accept boolean"
rows = [("SYN-ok-b1-T0", "SYN-ok-b1", "T0", 1000, 100, 10000, 0, None), ("SYN-ok-b1-T1", "SYN-ok-b1", "T1", 2000, 200, 15000, 0, False), ("SYN-ok-b2-T0", "SYN-ok-b2", "T0", 900, 100, 12000, 0, None), ("SYN-ok-b2-T1", "SYN-ok-b2", "T1", 1800, 200, 17000, 0, False), ("SYN-na-b1-T0", "SYN-na-b1", "T0", None, None, 10000, 0, None), ("SYN-na-b1-T1", "SYN-na-b1", "T1", 2000, 200, 15000, 0, False), ("SYN-na-b2-T0", "SYN-na-b2", "T0", 1000, 100, 10000, 0, None), ("SYN-na-b2-T1", "SYN-na-b2", "T1", 2000, 200, 15000, 0, None)]
spark.createDataFrame(rows, cols).write.format("delta").mode("overwrite").saveAsTable("syn_w04_run_metrics")
back = spark.table("syn_w04_run_metrics")
assert sorted(map(str, map(tuple, back.collect()))) == sorted(map(str, rows)), "round trip mismatch"
assert spark.sql("DESCRIBE DETAIL syn_w04_run_metrics").first()["format"] == "delta", "not delta"
pairs = back.withColumn("total", F.col("input_tokens") + F.col("output_tokens")).groupBy("block_id").pivot("condition", ["T0", "T1"]).agg(F.first("total")).withColumn("ratio", F.col("T1") / F.col("T0"))
ratios = dict(map(lambda r: (r["block_id"], r["ratio"]), pairs.collect()))
assert ratios == {"SYN-ok-b1": 2.0, "SYN-ok-b2": 2.0, "SYN-na-b1": None, "SYN-na-b2": 2.0}, ratios
assert back.filter("human_interventions = 0").count() == 8 and back.filter("input_tokens IS NULL").count() == 1, "null or zero changed"
print("W04 PASS", back.count(), "rows", sorted(ratios.items()), "spark", spark.version)
