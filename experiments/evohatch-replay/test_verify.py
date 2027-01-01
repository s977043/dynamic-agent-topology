"""Offline regression tests for the evidence ZIP reader."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from check import MISSION, PIN, REGISTRY
from verify import verify


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fixture():
    entries = {name: b"{}" for name in (MISSION, REGISTRY, "negative.json")}
    report = {
        "evohatch_commit": PIN,
        "input_sha256": {name: digest(entries[name]) for name in (MISSION, REGISTRY)},
        "run_ids": ["one", "two"],
        "trace_sha256_by_run_id": {},
        "status": "review_passed",
        "calls": 6,
        "trace_events": 1,
        "same_result_and_trace": True,
        "negative_control": {
            "run_id": "three", "input_sha256": digest(entries["negative.json"]),
            "status": "inconclusive", "rejected": True,
        },
        "passed": True,
    }
    for label, run_id in (("first", "one"), ("second", "two"), ("negative", "three")):
        negative = label == "negative"
        terminal = {"status": "inconclusive" if negative else "review_passed",
                    "calls": 6, "input_tokens": 75, "output_tokens": 126}
        result = {"run_id": run_id, **terminal,
                  "supported_evidence_ids": ["E3"], "exploration_steps": 3}
        events = [{"event": "candidate_rejected"}] if negative else []
        events.append({"event": "mission_finished", **terminal})
        raw = "".join(json.dumps(event) + "\n" for event in events).encode()
        entries[f"{label}/trace.jsonl"] = raw
        entries[f"{label}/result.json"] = json.dumps(result).encode()
        report["trace_sha256_by_run_id"][run_id] = digest(raw)
    entries["report.json"] = json.dumps(report).encode()
    return entries


class VerifyTests(unittest.TestCase):
    def verify_entries(self, entries):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
            path = Path(directory) / "evidence.zip"
            with ZipFile(path, "w") as archive:
                for name, raw in entries.items():
                    archive.writestr(name, raw)
            return verify(path)

    def test_complete_bundle(self):
        self.assertEqual(self.verify_entries(fixture()),
                         {"verified_runs": 3, "verified_inputs": 3, "experiment_passed": True})

    def test_consistent_failed_experiment(self):
        entries = fixture()
        second = json.loads(entries["second/result.json"])
        second["supported_evidence_ids"] = []
        entries["second/result.json"] = json.dumps(second).encode()
        report = json.loads(entries["report.json"])
        report["same_result_and_trace"] = False
        report["passed"] = False
        entries["report.json"] = json.dumps(report).encode()
        self.assertEqual(self.verify_entries(entries),
                         {"verified_runs": 3, "verified_inputs": 3, "experiment_passed": False})

    def test_require_pass_exit_codes(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
            path = Path(directory) / "evidence.zip"
            cmd = [sys.executable, "-B", str(Path(__file__).with_name("verify.py")), str(path)]
            entries = fixture()
            for outcome in ("pass", "fail", "invalid"):
                with self.subTest(outcome=outcome):
                    if outcome == "fail":
                        report = json.loads(entries["report.json"])
                        result = json.loads(entries["second/result.json"])
                        result["supported_evidence_ids"] = []
                        entries["second/result.json"] = json.dumps(result).encode()
                        report["same_result_and_trace"] = report["passed"] = False
                        entries["report.json"] = json.dumps(report).encode()
                    elif outcome == "invalid":
                        del entries["first/trace.jsonl"]
                    with ZipFile(path, "w") as archive:
                        for name, raw in entries.items():
                            archive.writestr(name, raw)
                    checked = subprocess.run([*cmd, "--require-pass"], capture_output=True)
                    self.assertEqual(checked.returncode, ("pass", "fail", "invalid").index(outcome))
                    if outcome != "invalid":
                        self.assertIs(json.loads(checked.stdout)["experiment_passed"], outcome == "pass")
                    else:
                        self.assertEqual(checked.stdout, b"")

    def test_missing_trace(self):
        entries = fixture()
        del entries["first/trace.jsonl"]
        with self.assertRaisesRegex(ValueError, "missing"):
            self.verify_entries(entries)

    def test_changed_input_and_trace(self):
        for name in (MISSION, "first/trace.jsonl"):
            with self.subTest(member=name):
                entries = fixture()
                entries[name] += b" "
                with self.assertRaisesRegex(ValueError, "digest mismatch"):
                    self.verify_entries(entries)

    def test_trace_and_result_disagree(self):
        entries = fixture()
        result = json.loads(entries["first/result.json"])
        result["calls"] = 7
        entries["first/result.json"] = json.dumps(result).encode()
        with self.assertRaisesRegex(ValueError, "trace finish disagrees"):
            self.verify_entries(entries)

    def test_report_only_change(self):
        entries = fixture()
        report = json.loads(entries["report.json"])
        report["passed"] = False
        entries["report.json"] = json.dumps(report).encode()
        with self.assertRaisesRegex(ValueError, "archived results: passed"):
            self.verify_entries(entries)


if __name__ == "__main__":
    unittest.main()
