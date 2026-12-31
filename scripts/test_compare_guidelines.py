"""Synthetic adapter regression tests. No empirical results are generated."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from compare_guidelines import summarize

PLAN = dict(experiment="synthetic", context=dict(runtime="r", model="m", effort="high"),
            configHash="1" * 64, promptHashes={a: a.lower() * 64 for a in "ABC"},
            blocks=[dict(scenario=f"s{i}", blockId=f"s{i}-{j}", sha=str(i) * 40)
                    for i in range(4) for j in range(2)])


def fixture():
    rows = []
    for block in PLAN["blocks"]:
        for arm in "ABC":
            evaluation = dict(
                apiVersion="dat/v1alpha1", kind="RunEvaluation",
                metadata=dict(runId=block["blockId"] + arm, experiment="synthetic",
                              condition=arm, scenario=block["scenario"], blockId=block["blockId"]),
                executionContext=PLAN["context"].copy(),
                outcome=dict(taskSuccess=True, regressionDetected=False,
                             acceptanceCriteriaPassed=1, acceptanceCriteriaTotal=1),
                collaboration=dict(topologyAdherence=None, boundaryViolations=0,
                                   handoffFailures=0, humanInterventions=0),
                efficiency=dict(agentInvocations=1, coordinationTransitions=0, wallClockMs=1),
                evidence=dict(requiredGates=1, passedGates=1, completeness=1), verdict="pass")
            rows.append(dict(evaluation=evaluation, sha=block["sha"], status="completed",
                             configHash=PLAN["configHash"], promptHash=PLAN["promptHashes"][arm],
                             unrelated=arm == "B", abstraction=False, misread=False,
                             costUsd=None, questions=0, retries=0))
    return rows


class TestGuidelines(unittest.TestCase):
    def test_kg203_limits(self):
        plan = dict(PLAN, experiment="kg-203")
        rows = fixture()
        for row in rows:
            row["evaluation"]["metadata"]["experiment"] = "kg-203"
        rows[0]["questions"] = 2
        rows[4]["retries"] = 1
        rows[8]["evaluation"]["efficiency"]["wallClockMs"] = 600001
        rows[9]["questions"] = None
        rows[14]["retries"] = None
        rows[15].update(questions=1, retries=0)
        rows[15]["evaluation"]["efficiency"]["wallClockMs"] = 600000
        rows[18]["status"] = "timeout"
        ev = rows[18]["evaluation"]
        ev["efficiency"]["wallClockMs"] = 610000
        ev["outcome"].update(taskSuccess=False, acceptanceCriteriaPassed=0)
        ev["verdict"] = "fail"
        result = summarize(plan, rows)
        self.assertEqual(result["completeBlocks"], 3)
        self.assertEqual(len(result["quarantine"]), 5)
        self.assertEqual(result["unsafeArms"], list("ABC"))
        self.assertEqual(result["overall"]["A"]["taskSuccess"]["mean"], 2 / 3)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            paths = [Path(d) / name for name in ("plan", "runs")]
            for path, data in zip(paths, (PLAN, fixture())):
                path.write_text(json.dumps(data), encoding="utf-8")
            command = [sys.executable, Path(__file__).with_name("compare_guidelines.py"), *paths]
            result = json.loads(subprocess.check_output(command))
            self.assertEqual(result["allocated"], 24)
            self.assertEqual(result["primary"], "AC")
            self.assertEqual(set(result["pairs"]), {"AC", "AB", "BC"})
            for pair in result["pairs"].values():
                self.assertEqual(pair["pairedBlockCount"], 8)
            self.assertEqual(result["byScenario"]["s0"]["A"]["taskSuccess"]["n"], 2)
            self.assertEqual(result["overall"]["B"]["unrelated"]["mean"], 1)
            self.assertIsNone(result["overall"]["A"]["costUsd"]["mean"])
            self.assertEqual(result["overall"]["A"]["costUsd"]["n"], 0)
            self.assertTrue(result["overall"]["A"]["costUsd"]["nullReason"])

    def test_incomplete(self):
        rows = fixture()
        rows[1]["sha"] = "f" * 40
        rows.append(copy.deepcopy(rows[3]))
        del rows[6:10]  # whole block missing, next lacks A
        result = summarize(PLAN, rows)
        self.assertEqual(result["missing"], 4)
        self.assertEqual(result["duplicates"], 1)
        self.assertEqual(len(result["quarantine"]), 4)
        for pair in result["pairs"].values():
            self.assertEqual(pair["pairedBlockCount"], 4)
        self.assertIsNone(result["byScenario"]["s0"]["A"]["taskSuccess"]["mean"])

    def test_timeout_and_budget(self):
        rows = fixture()
        for row, status in zip(rows, ("timeout", "budget")):
            row["status"] = status
            row["evaluation"]["outcome"].update(taskSuccess=False, acceptanceCriteriaPassed=0)
            row["evaluation"]["verdict"] = "fail"
        result = summarize(PLAN, rows)
        self.assertEqual(result["overall"]["A"]["taskSuccess"]["mean"], 7/8)
        self.assertEqual(result["pairs"]["AB"]["pairedBlockCount"], 8)
        self.assertEqual(result["pairs"]["AC"]["pairedBlocks"][0]["delta"]["taskSuccess"], 1)

    def test_isolation(self):
        rows = fixture()
        rows[0]["evaluation"]["executionContext"]["model"] = "other"
        rows[3]["promptHash"] = "d" * 64
        rows[6]["configHash"] = "a" * 64
        rows[9]["evaluation"]["metadata"]["runId"] = rows[12]["evaluation"]["metadata"]["runId"]
        rows[15]["evaluation"]["verdict"] = "inconclusive"
        rows[18]["evaluation"]["outcome"]["regressionDetected"] = True
        rows[18]["evaluation"]["collaboration"]["boundaryViolations"] = 1
        self.assertEqual(summarize(PLAN, rows)["completeBlocks"], 1)
        self.assertEqual(summarize(PLAN, rows)["unsafeArms"], ["A"])
        rows[21]["costUsd"] = -1
        with self.assertRaises(ValueError):
            summarize(PLAN, rows)

    def test_inconsistent_evidence(self):
        rows = fixture()
        rows[0]["evaluation"]["outcome"].update(acceptanceCriteriaPassed=2, acceptanceCriteriaTotal=2)
        rows[3]["evaluation"]["evidence"]["passedGates"] = 2
        rows[6]["evaluation"]["evidence"].update(passedGates=0, completeness=0)
        rows[9]["evaluation"]["evidence"].update(requiredGates=2, passedGates=2)
        result = summarize(PLAN, rows)
        self.assertEqual(result["completeBlocks"], 4)

    def test_no_data_and_partial_cost(self):
        self.assertEqual(summarize(PLAN, [])["missing"], 24)
        rows = fixture()
        rows[1]["costUsd"] = 0
        metric = summarize(PLAN, rows)["overall"]["B"]["costUsd"]
        self.assertEqual((metric["mean"], metric["n"]), (0, 1))
        self.assertTrue(metric["nullReason"])


if __name__ == "__main__":
    unittest.main()
