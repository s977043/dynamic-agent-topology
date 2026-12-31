"""Offline #407 example. Test pins describe synthetic inputs only."""
import json
import sys
import unittest

from test_mutation_independence import Receipt, fixture, inspect_pairs
from test_mutation_shadow import compare

PANEL = "d417ec2afa324283172c0661ff19a87c9d0736b50f5fdc0cff9e44fc43c9417f"
# Custodian source IDs are SHA256 of compact JSON ["custodian", n].
# Freeze row bindings separately. Never register a batch from its own contents.
REGISTRY = {
    "run-01": Receipt(
        "run-01", "actor-01",
        "7a45cb8dda08a68c4cc462f3f5a296997bd14929c97d5e6639f8e3e9a3e2cdb8",
        "2deee26256e65f739bdfe3d8400b58c0a63893bbf050cf6f7d7cf7aaeb5923c2", PANEL),
    "run-02": Receipt(
        "run-02", "actor-02",
        "9e88b3db90f763732e6a8076c2386fa2339e0a8d3f519e3956a4faf7b12836fd",
        "2cb055f434efceb90dd8696f011013f6be1a494611e7401f399c91daef1e6525", PANEL),
}


def examples():
    batches = []
    for n in (1, 2):
        batch, _ = fixture(n)
        for row in batch[1]:
            if row["id"] == "M9" or (n == 2 and row["group"] == "A"):
                row.update(raw="survived-non-equivalent", expectedFailure=False, confirmed=False)
        batches.append(batch)
    return batches


def export_pair(batches):
    result = inspect_pairs(batches, REGISTRY)
    if result["status"] != "FIXTURE_ONLY":
        return result
    reports = {ref: compare(rows) for ref, rows in batches}
    return {"version": 1, "status": "FIXTURE_ONLY",
            "records": [{"source": source, "report": reports[source["run"]]}
                        for source in result["sources"]]}


class Export(unittest.TestCase):
    def test_order_and_binding(self):
        a, b = examples()
        out = export_pair([a, b])
        self.assertEqual(out, export_pair([b, a]))
        self.assertEqual([r["source"]["run"] for r in out["records"]], ["run-01", "run-02"])
        self.assertNotIn("environment", json.dumps(out))
        for pair in ([a], [a, a], [a, (b[0], a[1])]):
            self.assertEqual(export_pair(pair)["status"], "INCONCLUSIVE")
        b[1][0]["ms"] += 1
        self.assertEqual(export_pair([a, b])["reason"], "binding")


if __name__ == "__main__":
    if sys.argv[1:] == ["--export"]:
        print(json.dumps(export_pair(examples()), sort_keys=True))
    else:
        unittest.main()
