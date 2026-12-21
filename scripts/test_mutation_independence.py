"""#407: test-only provenance sidecar. Never infer independence from A/B arms.

A receipt is supplied separately by the synthetic custodian. Its source digest
covers the original observation before anonymisation, not a timestamped copy.
The verifier cannot authenticate a real actor. The CLI has no trusted registry.
"""
import json
import re
import sys
import unittest
from dataclasses import dataclass, replace
from pathlib import Path

from test_mutation_shadow import PILOT, TESTS, compare, digest, sample


@dataclass(frozen=True)
class Receipt:
    run_ref: str
    actor_ref: str
    source_digest: str
    rows_digest: str
    manifest: str


def conditions(report, environment):
    return digest([report["manifest"], environment])


def binding(rows):
    """Bind the whole observation, independent of input order."""
    return digest(sorted(digest(row) for row in rows))


def hold(reason):
    return {"status": "INCONCLUSIVE", "reason": reason, "sources": []}


def inspect_pairs(batches, registry):
    """Only a complete, separately registered synthetic pair can be replayed."""
    if len(batches) != 2:
        return hold("need_two_batches")
    sources = []
    seen = [set() for _ in range(4)]
    panels = set()
    for ref, rows in batches:
        if not isinstance(ref, str) or not isinstance(rows, list):
            return hold("invalid_batch")
        if not all(isinstance(r, dict) for r in rows):
            return hold("invalid_row")
        if len(rows) != len(PILOT) * len(TESTS):
            return hold("incomplete")
        receipt = registry.get(ref)
        if not isinstance(receipt, Receipt) or receipt.run_ref != ref:
            return hold("unregistered")
        if not all(isinstance(value, str) and re.fullmatch(pattern, value)
                   for value, pattern in [(ref, r"run-[0-9]{2}"),
                                          (receipt.actor_ref, r"actor-[0-9]{2}"),
                                          (receipt.source_digest, r"[0-9a-f]{64}"),
                                          (receipt.manifest, r"[0-9a-f]{64}"),
                                          (receipt.rows_digest, r"[0-9a-f]{64}")]):
            return hold("invalid_receipt")
        if binding(rows) != receipt.rows_digest:
            return hold("binding")
        try:
            report = compare(rows)
        except (ValueError, TypeError, KeyError):
            return hold("invalid_row")
        if any(type(r.get("ms")) is not int or r["ms"] < 0
               or "cost" not in r or r["cost"] is not None for r in rows):
            return hold("metrics")
        panels.add(receipt.manifest)
        if len(panels) != 1 or any(conditions(report, r.get("environment")) != receipt.manifest
                                    for r in rows):
            return hold("conditions")
        if report["criticalLoss"]:
            return hold("human_review")
        if report["reasons"]:
            return hold("unresolved")
        # A row's run is a source revision, not an execution identity.
        # A repeated arm invalidates the pair even if the other arm is new.
        evidence = {row["evidence"] for row in rows}
        for used, values in zip(seen, [{ref}, {receipt.actor_ref}, {receipt.source_digest}, evidence]):
            if used & values:
                return hold("reused")
            used.update(values)
        sources.append({"run": ref, "actor": receipt.actor_ref,
                        "evidence": receipt.source_digest, "manifest": receipt.manifest,
                        "aggregate": digest(report)})
    return {"status": "FIXTURE_ONLY", "sources": sorted(sources, key=lambda s: s["run"])}


def fixture(n):
    rows = [sample(key, arm, "killed") | {"evidence": digest(["arm", n, arm]), "cost": None}
            for key in PILOT for arm in TESTS]
    ref = f"run-{n:02}"
    return (ref, rows), Receipt(ref, f"actor-{n:02}", digest(["source", n]),
                               binding(rows), conditions(compare(rows), rows[0]["environment"]))


class Independence(unittest.TestCase):
    def setUp(self):
        self.a, first = fixture(1)
        self.b, second = fixture(2)
        self.registry = {self.a[0]: first, self.b[0]: second}

    def test_distinct(self):
        out = inspect_pairs([self.a, self.b], self.registry)
        self.assertEqual(out["status"], "FIXTURE_ONLY")
        self.assertEqual(len(out["sources"]), 2)
        self.assertEqual(out, inspect_pairs([self.b, (self.a[0], self.a[1][::-1])], self.registry))
        self.assertNotIn("raw", json.dumps(out))

    def test_no_self_attestation(self):
        for batches, registry, reason in [
            ([self.a], self.registry, "need_two_batches"),
            ([self.a, self.b], {}, "unregistered"),
            ([self.a, self.a], self.registry, "reused"),
            ([self.a, (self.b[0], self.a[1])], self.registry, "binding"),
            ([self.a, (self.b[0], self.b[1][:-1])], self.registry, "incomplete"),
        ]:
            self.assertEqual(inspect_pairs(batches, registry), hold(reason))

    def test_cross_batch_environment_and_missing_metrics(self):
        second = self.registry[self.b[0]]
        changed = [r | dict(environment=digest("alternate")) for r in self.b[1]]
        receipt = replace(second, rows_digest=binding(changed),
                          manifest=conditions(compare(changed), changed[0]["environment"]))
        self.assertEqual(inspect_pairs([self.a, (self.b[0], changed)],
                                       self.registry | {self.b[0]: receipt}), hold("conditions"))
        for key in ("ms", "cost"):
            rows = [{k: v for k, v in row.items() if k != key} for row in self.b[1]]
            registry = self.registry | {self.b[0]: replace(second, rows_digest=binding(rows))}
            self.assertEqual(inspect_pairs([self.a, (self.b[0], rows)], registry), hold("metrics"))

    def test_receipt_and_arm_reuse(self):
        first, second = self.registry.values()
        for fields, reason in [
            (dict(actor_ref=first.actor_ref), "reused"),
            (dict(source_digest=first.source_digest), "reused"),
            (dict(manifest=digest("different")), "conditions"),
            (dict(actor_ref=""), "invalid_receipt"),
            (dict(manifest=[]), "invalid_receipt"),
            (dict(rows_digest=None), "invalid_receipt"),
            (dict(run_ref=first.run_ref), "unregistered"),
        ]:
            registry = self.registry | {self.b[0]: replace(second, **fields)}
            self.assertEqual(inspect_pairs([self.a, self.b], registry), hold(reason))
        for change, reason in [
            (dict(evidence=self.a[1][0]["evidence"], ms=50), "reused"),
            (dict(baseline=False), "unresolved"),
            (dict(attempt=2), "unresolved"),
            (dict(raw="TIMEOUT"), "unresolved"),
            (dict(raw="survived-non-equivalent", expectedFailure=False, confirmed=False),
             "human_review"),
        ]:
            rows = [r | change if r["group"] == "B" else r for r in self.b[1]]
            registry = self.registry | {self.b[0]: replace(second, rows_digest=binding(rows))}
            self.assertEqual(inspect_pairs([self.a, (self.b[0], rows)], registry), hold(reason))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--replay"]:
        batches = [(f"run-{i:02}", json.loads(Path(path).read_text()))
                   for i, path in enumerate(sys.argv[2:], 1)]
        print(json.dumps(inspect_pairs(batches, {})))
    else:
        unittest.main()
