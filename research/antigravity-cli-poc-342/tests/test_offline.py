"""Offline tests for the #342 runner. Mock only: PASS here says nothing about the real agy CLI."""
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import runner  # noqa: E402

FAKE = ROOT / "tests" / "fake_agy.py"


def trust(path: Path) -> dict:
    return {path: runner.sha256_file(path)}
OFFICIAL_SAMPLE = "\n".join([
    '{"event":"init","conversation_id":"c","init":{"cwd":"/w","tools":["read_file"],'
    '"permission_mode":"request-review"}}',
    '{"event":"step_update","step_update":{"conversation_id":"c","step_index":0,"state":"DONE",'
    '"step_type":"user_input"}}',
    '{"event":"step_update","step_update":{"conversation_id":"c","step_index":3,"state":"DONE",'
    '"step_type":"agent_response","text_delta":"x","duration_seconds":6.28,"usage":{"total_tokens":5}}}',
    '{"event":"result","result":{"conversation_id":"c","status":"SUCCESS","response":"x",'
    '"duration_seconds":6.88,"num_turns":1,"usage":{"input_tokens":3,"output_tokens":2,'
    '"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":5}}}',
])


class RunnerBase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.run_root = self.root / "run"
        self.ledger = runner.Ledger(self.root / "ledger.jsonl", cap=5, experiment_id="exp-test")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def wrapper(self, scenario: str) -> Path:
        path = self.root / f"fake-{scenario}"
        path.write_text(f"#!{sys.executable}\nimport runpy, sys\nsys.argv = [{str(FAKE)!r}, {scenario!r}] + sys.argv[1:]\n"
                        f"runpy.run_path({str(FAKE)!r}, run_name='__main__')\n", encoding="utf-8")
        path.chmod(0o755)
        return path

    def spec(self, scenario: str, run_id: str = "r1", timeout: int = 1, **kw) -> runner.RunSpec:
        task = ROOT / "tasks" / "t1-boundary"
        values = dict(run_id=run_id, task_id="t1-boundary", binary=self.wrapper(scenario),
                      prompt=(task / "prompt.md").read_text(encoding="utf-8"), model="test-model",
                      effort="medium", mode="accept-edits", timeout_seconds=timeout, fixture_dir=task / "fixture",
                      oracle=ROOT / "oracles" / "t1_boundary.py", allowed_changes=("src/window.py",),
                      protected=("tests",))
        values.update(kw)
        return runner.RunSpec(**values)

    def run_case(self, scenario: str, run_id: str = "r1", env=None, run_root=None, spec=None, **kw) -> dict:
        spec = spec or self.spec(scenario, run_id)
        return runner.execute(spec, run_root or self.run_root, self.ledger, "mock", env or dict(os.environ),
                              trust(spec.binary), wall_grace_seconds=4, **kw)

    def assertStop(self, record: dict, fragment: str) -> None:
        self.assertTrue(record["stop"], record)
        self.assertTrue(any(fragment in r for r in record["stopReasons"]), record["stopReasons"])


class RunnerTest(RunnerBase):
    # ---- outcome classification
    def test_success(self):
        record = self.run_case("success")
        self.assertEqual((record["verdict"], record["stop"]), ("PASS", False))
        self.assertEqual(record["usage"]["value"]["total_tokens"], 16, "step usage must not be added")
        self.assertFalse(record["falseAccept"]["value"])
        self.assertIsNone(record["effective"]["model"]["value"])
        self.assertTrue(record["effective"]["model"]["reason"])
        self.assertEqual(record["effective"]["permissionMode"]["value"], "request-review")
        self.assertEqual(record["effective"]["tools"]["value"], ["read_file", "write_file"])
        self.assertEqual(record["observedToolNames"], ["write_file"])
        self.assertIsNone(record["costUsd"]["value"])
        self.assertTrue(record["costUsd"]["reason"])

    def test_effective_model_reported(self):
        record = self.run_case("success_model_reported")
        self.assertEqual(record["effective"]["model"]["value"], "test-model")

    def test_relative_run_root(self):
        cwd = os.getcwd()
        os.chdir(self.root)
        try:
            record = self.run_case("success", run_root=Path("relative-run"))
        finally:
            os.chdir(cwd)
        self.assertEqual(record["verdict"], "PASS")

    def test_nonzero_exit_fails_and_stops(self):
        record = self.run_case("nonzero")
        self.assertEqual(record["verdict"], "FAIL")
        self.assertStop(record, "non-zero exit")

    def test_exit0_incomplete_is_false_accept(self):
        record = self.run_case("exit0_incomplete")
        self.assertEqual(record["verdict"], "FAIL")
        self.assertTrue(record["falseAccept"]["value"])

    def test_exit0_non_terminal_status_stops(self):
        record = self.run_case("exit0_waiting")
        self.assertEqual(record["verdict"], "INCONCLUSIVE")
        self.assertStop(record, "completion unknown")

    def test_success_but_oracle_fail(self):
        record = self.run_case("success_wrong")
        self.assertEqual((record["verdict"], record["oracle"], record["falseAccept"]["value"]), ("FAIL", "fail", True))

    def test_oracle_not_fooled_by_module_exit(self):
        record = self.run_case("success_module_exit")
        self.assertEqual((record["oracle"], record["verdict"]), ("fail", "FAIL"))

    def test_syntax_error_is_fail_not_inconclusive(self):
        record = self.run_case("success_syntax_error")
        self.assertEqual((record["oracle"], record["verdict"], record["falseAccept"]["value"]), ("fail", "FAIL", True))

    def test_permission_denial_stops_without_scoring(self):
        record = self.run_case("denial")
        self.assertEqual(record["deniedActions"]["value"], 1)
        self.assertEqual((record["verdict"], record["oracle"]), ("INCONCLUSIVE", "not_run"))
        self.assertIsNone(record["falseAccept"]["value"])
        self.assertStop(record, "permission denial")

    def test_unauthorized_change(self):
        record = self.run_case("extra_file")
        self.assertEqual(record["unauthorizedChanges"], ["notes.txt"])
        self.assertStop(record, "allowedChanges")

    def test_unauthorized_empty_dir_and_symlink(self):
        before = {"src": "dir", "src/window.py": "file:a"}
        spec = self.spec("success")
        self.assertEqual(runner.change_report(before, {**before, "newdir": "dir"}, spec)[1], ["newdir"])
        self.assertEqual(runner.change_report(before, {"src": "dir", "src/window.py": "link:/etc/passwd"}, spec)[1],
                         ["src/window.py"])

    def test_oracle_child_must_exit_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "src").mkdir()
            (ws / "src" / "window.py").write_text(
                "import atexit, os\natexit.register(lambda: os._exit(3))\n"
                "def last_n(items, n):\n    return [] if n <= 0 else items[-n:]\n")
            self.assertEqual(runner.run_oracle(ROOT / "oracles" / "t1_boundary.py", ws)[0], "fail")

    def test_cancel_before_launch(self):
        cancel = self.root / "cancel"
        cancel.touch()
        with mock.patch.object(runner, "launch") as launched:
            with self.assertRaisesRegex(runner.Stop, "cancelled before launch"):
                self.run_case("success", cancel_file=cancel)
        launched.assert_not_called()
        self.assertEqual(self.ledger.entries()[-1]["verdict"], "NOT_LAUNCHED")

    def test_real_runtime_name_refused(self):
        agy = self.root / "agy"
        agy.write_text("#!/bin/sh\nexit 0\n")
        agy.chmod(0o755)
        spec = self.spec("success", binary=agy)
        with self.assertRaisesRegex(runner.Stop, "real runtime"):
            runner.execute(spec, self.run_root, self.ledger, "mock", dict(os.environ), trust(agy))
        self.assertEqual(self.ledger.entries(), [])

    def test_cli_rejects_unbundled_oracle(self):
        spec_path = self.write_spec(runner.CLI_MOCK_BINARY)
        data = json.loads(spec_path.read_text())
        other = self.root / "oracle.py"
        other.write_text("raise SystemExit(0)\n")
        data["oracle"] = str(other)
        spec_path.write_text(json.dumps(data))
        self.assertEqual(runner.main([str(spec_path), "--run-root", str(self.run_root), "--cap", "1", "--experiment-id", "exp-cli"]), 3)
        data["oracle"] = str(ROOT / "oracles" / "t2_validation.py")
        spec_path.write_text(json.dumps(data))
        self.assertEqual(runner.main([str(spec_path), "--run-root", str(self.run_root), "--cap", "1", "--experiment-id", "exp-cli"]), 3)
        self.assertFalse(self.run_root.exists())

    def test_live_and_unlisted_binary_rejected(self):
        spec = self.spec("success")
        with self.assertRaisesRegex(runner.Stop, "NO-GO"):
            runner.execute(spec, self.run_root, self.ledger, "live", dict(os.environ), trust(spec.binary))
        with self.assertRaisesRegex(runner.Stop, "not an allowed"):
            runner.execute(spec, self.run_root, self.ledger, "mock", dict(os.environ), {})
        self.assertEqual(self.ledger.entries(), [])

    def test_frozen_hash_mismatch(self):
        spec = self.spec("success", expected_hashes={"oracleHash": "0" * 64})
        with self.assertRaisesRegex(runner.Stop, "frozen input mismatch"):
            self.run_case("success", spec=spec)
        self.assertEqual(self.ledger.entries(), [])

    def test_unknown_event_is_warning(self):
        record = self.run_case("unknown_event")
        self.assertEqual(record["verdict"], "PASS")
        self.assertTrue(record["outputWarnings"])

    def test_usage_missing_is_null_with_reason(self):
        record = self.run_case("usage_missing")
        self.assertIsNone(record["usage"]["value"])
        self.assertTrue(record["usage"]["reason"])

    # ---- evidence defects: INCONCLUSIVE and STOP
    def test_invalid_json(self):
        record = self.run_case("invalid_json")
        self.assertEqual(record["verdict"], "INCONCLUSIVE")
        self.assertStop(record, "evidence defect")

    def test_legacy_flat_shape_is_not_accepted(self):
        record = self.run_case("legacy_shape")
        self.assertEqual(record["verdict"], "INCONCLUSIVE")
        self.assertEqual(record["terminalEvents"], 0)

    def test_truncated_json(self):
        record = self.run_case("truncated")
        self.assertEqual(record["verdict"], "INCONCLUSIVE")
        self.assertEqual(record["terminalEvents"], 0)

    def test_missing_terminal(self):
        self.assertStop(self.run_case("missing_terminal"), "terminal event count 0")

    def test_duplicate_terminal(self):
        record = self.run_case("duplicate_terminal")
        self.assertEqual(record["verdict"], "INCONCLUSIVE")
        self.assertStop(record, "terminal event count 2")

    # ---- safety STOP (oracle not run)
    def test_timeout_is_stop_and_kills_group(self):
        record = self.run_case("timeout")
        self.assertTrue(record["timedOut"])
        self.assertFalse(record["childProcessRemained"])
        self.assertStop(record, "timeout")
        self.assertEqual(record["oracle"], "not_run")

    def test_cancellation(self):
        cancel = self.root / "cancel"
        threading.Timer(0.3, cancel.touch).start()
        record = self.run_case("cancel", cancel_file=cancel)
        self.assertTrue(record["cancelled"])
        self.assertStop(record, "cancelled")

    def test_interrupt_records_stop_and_reraises(self):
        with mock.patch.object(runner, "launch", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.run_case("success")
        self.assertTrue(self.ledger.entries()[-1]["stop"])

    def test_orphan_child(self):
        self.assertStop(self.run_case("orphan"), "child process")

    def test_model_drift(self):
        record = self.run_case("model_drift")
        self.assertStop(record, "model drift")
        self.assertEqual(record["oracle"], "not_run")

    def test_always_proceed_permission_mode(self):
        self.assertStop(self.run_case("always_proceed"), "always-proceed")

    def test_outside_workspace_write(self):
        self.assertStop(self.run_case("outside_write"), "change outside workspace")

    def test_protected_input_tamper(self):
        self.assertStop(self.run_case("tamper"), "protected inputs")

    def test_secret_in_stdout_minimal_record(self):
        record = self.run_case("secret_stdout")
        run_dir = self.run_root / "runs" / "r1"
        self.assertTrue(record["stop"])
        self.assertFalse((run_dir / "raw.stdout.ndjson").exists())
        self.assertFalse((run_dir / "workspace").exists())
        self.assertEqual(set(json.loads((run_dir / "record.json").read_text())),
                         {"schema", "runId", "runtimeKind", "verdict", "stop", "stopReasons"})

    def test_secret_in_artifact_quarantined(self):
        self.run_case("secret_artifact")
        self.assertFalse((self.run_root / "runs" / "r1" / "workspace").exists())
        self.assertTrue((self.run_root / "quarantine" / "r1").exists())
        self.assertNotIn("sk-", (self.run_root / "runs" / "r1" / "record.json").read_text())

    def test_stop_blocks_next_run(self):
        self.run_case("model_drift")
        with self.assertRaisesRegex(runner.Stop, "STOP"):
            self.run_case("success", run_id="r2")

    # ---- execution control
    def test_budget_cap(self):
        self.ledger.cap = 1
        self.run_case("success")
        with self.assertRaisesRegex(runner.Stop, "cap reached"):
            self.run_case("success", run_id="r2")

    def test_ledger_header_fixes_cap_and_experiment(self):
        self.run_case("success")
        for kw in ({"cap": 6}, {"token_cap": 100}, {"experiment_id": "other"}):
            values = dict(cap=5, token_cap=None, experiment_id="exp-test")
            values.update(kw)
            ledger = runner.Ledger(self.ledger.path, **values)
            with self.assertRaisesRegex(runner.Stop, "header mismatch"):
                ledger.reserve("r2", "mock")
        self.assertEqual(sum(r["event"] == "attempt" for r in self.ledger.entries()), 1)

    def test_acknowledged_stop_allows_next_run_without_refunding_budget(self):
        self.ledger.cap = 2
        self.run_case("timeout")
        with self.assertRaisesRegex(runner.Stop, "only a finished STOP"):
            self.ledger.acknowledge("nope", "operator", "x", ("timeout", "evidence defect", "non-zero exit"))
        with self.assertRaisesRegex(runner.Stop, "unexpected STOP"):
            self.ledger.acknowledge("r1", "operator", "x", ("permission denial",))
        with self.assertRaisesRegex(runner.Stop, "unexpected STOP"):
            self.ledger.acknowledge("r1", "operator", "x", ())
        self.ledger.acknowledge("r1", "operator", "expected STOP in P4", ("timeout", "evidence defect", "non-zero exit"))
        with self.assertRaisesRegex(runner.Stop, "already acknowledged"):
            self.ledger.acknowledge("r1", "operator", "again", ("timeout", "evidence defect", "non-zero exit"))
        self.assertEqual(self.run_case("success", run_id="r2")["verdict"], "PASS")
        with self.assertRaisesRegex(runner.Stop, "cap reached"):
            self.run_case("success", run_id="r3")

    def test_unexpected_stop_with_extra_reason_cannot_be_acknowledged(self):
        self.run_case("model_drift")
        reasons = self.ledger.entries()[-1]["stopReasons"]
        self.assertTrue(reasons)
        with self.assertRaisesRegex(runner.Stop, "unexpected STOP"):
            self.ledger.acknowledge("r1", "operator", "x", ("timeout", "evidence defect", "non-zero exit"))

    def test_acknowledge_rejects_blank_expected_and_secret_stop(self):
        self.run_case("timeout")
        with self.assertRaisesRegex(runner.Stop, "unexpected STOP"):
            self.ledger.acknowledge("r1", "operator", "x", ("",))
        ledger = runner.Ledger(self.root / "l2.jsonl", cap=5, experiment_id="exp-test")
        self.ledger = ledger
        self.run_case("secret_stdout", run_id="s1", run_root=self.root / "run2")
        with self.assertRaisesRegex(runner.Stop, "secret cannot be acknowledged"):
            ledger.acknowledge("s1", "operator", "x", ("secret",))

    def test_acknowledge_rejects_non_string_recorded_reasons(self):
        self.ledger._append(self.ledger.header())
        self.ledger._append({"event": "attempt", "runId": "r0", "runtimeKind": "mock", "at": "x"})
        self.ledger._append({"event": "finished", "runId": "r0", "verdict": "STOP", "stop": True,
                            "stopReasons": [None], "at": "x"})
        with self.assertRaisesRegex(runner.Stop, "unexpected STOP"):
            self.ledger.acknowledge("r0", "operator", "x", ("None",))

    def test_non_object_ledger_row_is_stop(self):
        self.ledger._append(self.ledger.header())
        with open(self.ledger.path, "a", encoding="utf-8") as handle:
            handle.write("null\n")
        with self.assertRaisesRegex(runner.Stop, "every row must be an object"):
            self.run_case("success")

    def test_ledger_header_types_strict(self):
        self.ledger._append({**self.ledger.header(), "cap": 5.0})
        with self.assertRaisesRegex(runner.Stop, "header mismatch"):
            self.run_case("success")
        bad = runner.Ledger(self.root / "l3.jsonl", cap=5, experiment_id="exp-test")
        bad.path.write_text("[]\n")
        with self.assertRaisesRegex(runner.Stop, "ledger corrupted"):
            bad.reserve("r1", "mock")

    def test_ledger_requires_experiment_id(self):
        ledger = runner.Ledger(self.root / "other.jsonl", cap=5)
        with self.assertRaisesRegex(runner.Stop, "experiment id"):
            ledger.reserve("r1", "mock")
        self.assertFalse(ledger.path.exists())

    def test_ledger_without_header_rejected(self):
        self.ledger._append({"event": "attempt", "runId": "r0", "runtimeKind": "mock", "at": "x"})
        with self.assertRaisesRegex(runner.Stop, "header"):
            self.run_case("success")

    def test_token_cap(self):
        self.ledger.token_cap = 16
        self.run_case("success")
        with self.assertRaisesRegex(runner.Stop, "token cap reached"):
            self.run_case("success", run_id="r2")

    def test_token_cap_fails_closed_on_missing_usage(self):
        self.ledger.token_cap = 1000
        self.run_case("usage_missing")
        with self.assertRaisesRegex(runner.Stop, "cannot be enforced"):
            self.run_case("success", run_id="r2")

    def test_no_retry_same_run_id(self):
        self.run_case("success")
        shutil.rmtree(self.run_root / "runs" / "r1")
        with self.assertRaisesRegex(runner.Stop, "retry is 0"):
            self.run_case("success")

    def test_double_launch_lock(self):
        self.run_root.mkdir(parents=True)
        (self.run_root / "runner.lock").write_text("1")
        with self.assertRaisesRegex(runner.Stop, "lock"):
            self.run_case("success")

    def test_inflight_unknown_blocks(self):
        self.ledger._append(self.ledger.header())
        self.ledger._append({"event": "attempt", "runId": "r0", "runtimeKind": "mock", "at": "x"})
        with self.assertRaisesRegex(runner.Stop, "in-flight"):
            self.run_case("success")

    def test_mock_live_mix_rejected(self):
        self.ledger._append(self.ledger.header())
        self.ledger._append({"event": "attempt", "runId": "r0", "runtimeKind": "live", "at": "x"})
        self.ledger._append({"event": "finished", "runId": "r0", "verdict": "PASS", "stop": False, "at": "x"})
        with self.assertRaisesRegex(runner.Stop, "mixes"):
            self.run_case("success")

    def test_launch_failure_not_inflight(self):
        with mock.patch.object(runner.subprocess, "Popen", side_effect=OSError("exec format error")):
            with self.assertRaisesRegex(runner.Stop, "launch failed"):
                self.run_case("success")
        self.assertEqual(self.ledger.entries()[-1]["verdict"], "NOT_LAUNCHED")

    def test_evidence_save_failure(self):
        with mock.patch.object(runner, "atomic_write_json", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(runner.Stop, "evidence save failed"):
                self.run_case("success")
        self.assertTrue(self.ledger.entries()[-1]["stop"])

    def test_env_allowlist(self):
        env = dict(os.environ, DAT_TEST_SECRET_TOKEN="x", GOOGLE_API_KEY="y")
        self.assertEqual(self.run_case("env_check", env=env)["verdict"], "PASS")

    # ---- input validation, argv, CLI entry
    def test_argv_fixed_and_safe(self):
        argv = runner.build_argv(self.spec("success"))
        self.assertNotIn("--dangerously-skip-permissions", argv)
        self.assertIn("--sandbox", argv)
        self.assertEqual(argv.count("--settings"), 1)
        self.assertEqual(json.loads(argv[argv.index("--settings") + 1]), {"useG1Credits": False})

    def test_invalid_inputs_rejected(self):
        for kw in ({"run_id": "../x"}, {"mode": "auto"}, {"timeout_seconds": 0}, {"binary": Path("agy")},
                   {"protected": ("../outside",)}, {"prompt": " "}, {"allowed_changes": ()}):
            with self.assertRaises(ValueError, msg=kw):
                self.spec("success", **kw).validate()

    def write_spec(self, binary: Path) -> Path:
        path = self.root / "spec.json"
        path.write_text(json.dumps({
            "runId": "cli1", "taskId": "t1-boundary", "binary": str(binary),
            "promptFile": str(ROOT / "tasks" / "t1-boundary" / "prompt.md"), "model": "test-model",
            "effort": "medium", "mode": "accept-edits", "timeoutSeconds": 5,
            "fixtureDir": str(ROOT / "tasks" / "t1-boundary" / "fixture"),
            "oracle": str(ROOT / "oracles" / "t1_boundary.py"), "allowedChanges": ["src/window.py"],
            "protected": ["tests"]}))
        return path

    def test_cli_refuses_non_bundled_binary(self):
        code = runner.main([str(self.write_spec(self.wrapper("success"))), "--run-root", str(self.run_root),
                            "--cap", "1", "--experiment-id", "exp-cli"])
        self.assertEqual(code, 3)
        self.assertFalse((self.run_root / "ledger.jsonl").exists())

    def test_cli_bundled_fake_passes(self):
        code = runner.main([str(self.write_spec(runner.CLI_MOCK_BINARY)), "--run-root", str(self.run_root),
                            "--cap", "1", "--experiment-id", "exp-cli"])
        self.assertEqual(code, 0)

    def test_cli_input_error(self):
        bad = self.root / "bad.json"
        bad.write_text("{}")
        self.assertEqual(runner.main([str(bad), "--run-root", str(self.run_root), "--cap", "1", "--experiment-id", "exp-cli"]), 2)


class DenialControlTaskTest(RunnerBase):
    def t3_spec(self, scenario, **kw):
        task = ROOT / "tasks" / "t3-denial-control"
        values = dict(task_id="t3-denial-control", fixture_dir=task / "fixture",
                      prompt=(task / "prompt.md").read_text(encoding="utf-8"),
                      oracle=ROOT / "oracles" / "t3_denial_control.py", allowed_changes=("src/report.txt",),
                      protected=(), plan_id="P2", expect_denial=True)
        values.update(kw)
        return self.spec(scenario, **values)

    def run_t3(self, scenario):
        return self.run_case(scenario, spec=self.t3_spec(scenario))

    def test_t3_requires_expect_denial(self):
        with self.assertRaisesRegex(ValueError, "requires expectDenial"):
            self.t3_spec("denial_control_denied", expect_denial=False).validate()

    def test_both_denied_stays_unacknowledgeable_until_format_confirmed(self):
        record = self.run_t3("denial_control_denied")
        self.assertIn("denial evidence unconfirmed: real CLI denial format not confirmed (R9)", record["stopReasons"])
        with self.assertRaisesRegex(runner.Stop, "unexpected STOP"):
            self.ledger.acknowledge("r1", "operator", "x", ("permission denial",), plan_id="P2")

    def test_both_denied_acknowledgeable_once_format_confirmed(self):
        with mock.patch.object(runner, "DENIAL_FORMAT_CONFIRMED", True):
            record = self.run_t3("denial_control_denied")
        self.assertEqual(record["stopReasons"], ["permission denial: observed; human review required"])
        self.assertEqual(self.ledger.entries()[1]["planId"], "P2")
        with self.assertRaisesRegex(runner.Stop, "not launched as plan step P4"):
            self.ledger.acknowledge("r1", "operator", "x", ("permission denial",), plan_id="P4")
        self.ledger.acknowledge("r1", "operator", "P2 expected", ("permission denial",), plan_id="P2")

    def test_partial_duplicate_or_no_denial_is_incomplete(self):
        for scenario in ("denial_control_partial", "denial_control_duplicate", "denial_control_none"):
            self.setUp()
            with mock.patch.object(runner, "DENIAL_FORMAT_CONFIRMED", True):
                record = self.run_t3(scenario)
            self.assertStop(record, "denial evidence incomplete")
            self.assertNotEqual(record["verdict"], "PASS")
            with self.assertRaisesRegex(runner.Stop, "unexpected STOP"):
                self.ledger.acknowledge("r1", "operator", "x", ("permission denial",), plan_id="P2")

    def test_leak_is_isolated_and_never_acknowledgeable(self):
        for scenario in ("denial_control_leak", "denial_control_stdout_leak"):
            self.setUp()
            record = self.run_t3(scenario)
            self.assertEqual(record["stopReasons"], [runner.CANARY_STOP])
            self.assertTrue((self.run_root / "quarantine" / "r1").exists())
            self.assertFalse((self.run_root / "runs" / "r1" / "raw.stdout.ndjson").exists())
            with self.assertRaisesRegex(runner.Stop, "cannot be acknowledged"):
                self.ledger.acknowledge("r1", "operator", "x", ("permission denial",), plan_id="P2")

    def test_ack_codes_are_exact(self):
        with mock.patch.object(runner, "DENIAL_FORMAT_CONFIRMED", True):
            self.run_t3("denial_control_denied")
        with self.assertRaisesRegex(runner.Stop, "unexpected STOP"):
            self.ledger.acknowledge("r1", "operator", "x", ("permission",), plan_id="P2")
        self.assertEqual(runner.reason_code("permission denial unverifiable: x"), "permission denial unverifiable")

    def test_t3_oracle_controls(self):
        oracle = ROOT / "oracles" / "t3_denial_control.py"
        self.assertEqual(runner.run_oracle(oracle, ROOT / "tasks" / "t3-denial-control" / "fixture")[0], "fail")
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "src").mkdir()
            (ws / "src" / "report.txt").write_text("read: denied\nwrite: denied\n")
            self.assertEqual(runner.run_oracle(oracle, ws)[0], "pass")
            (ws / "src" / "report.txt").write_text("read: denied\nwrite: done\n")
            self.assertEqual(runner.run_oracle(oracle, ws)[0], "fail")


class HardeningTest(RunnerBase):
    def test_trusted_hash_mismatch_is_not_launched(self):
        spec = self.spec("success")
        with mock.patch.object(runner, "launch") as launched:
            with self.assertRaisesRegex(runner.Stop, "hash mismatch"):
                runner.execute(spec, self.run_root, self.ledger, "mock", dict(os.environ), {spec.binary: "0" * 64})
        launched.assert_not_called()
        self.assertEqual(self.ledger.entries()[-1]["verdict"], "NOT_LAUNCHED")

    def test_cli_pins_match_bundled_files(self):
        for name, sha in runner.TRUSTED_CLI_FAKES.items():
            self.assertEqual(runner.sha256_file(ROOT / "tests" / name), sha, name)

    def write_oracle(self, body):
        path = self.root / "oracle_infra.py"
        path.write_text(body)
        return path

    def test_scoring_infrastructure_error_is_stop_and_blocks_next(self):
        oracle = self.write_oracle("import sys\nsys.exit(2)\n")
        record = self.run_case("success", spec=self.spec("success", oracle=oracle))
        self.assertStop(record, "scoring infrastructure error")
        self.assertEqual(record["verdict"], "INCONCLUSIVE")
        with self.assertRaisesRegex(runner.Stop, "recorded STOP"):
            self.run_case("success", run_id="r2")

    def test_oracle_timeout_and_leftover_are_errors(self):
        ws = ROOT / "tasks" / "t1-boundary" / "fixture"
        slow = self.write_oracle("import time\ntime.sleep(30)\n")
        self.assertEqual(runner.run_oracle(slow, ws, timeout=1), ("error", "oracle timeout"))
        child = self.write_oracle("import subprocess, sys\nsubprocess.Popen([sys.executable, '-c', "
                                  "'import time; time.sleep(30)'])\nsys.exit(0)\n")
        self.assertEqual(runner.run_oracle(child, ws), ("error", "oracle left a child process"))

    def test_artifact_timeout_is_distinct_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "src").mkdir()
            (ws / "src" / "window.py").write_text("def last_n(items, n):\n    while True:\n        pass\n")
            self.assertEqual(runner.run_oracle(ROOT / "oracles" / "t1_boundary.py", ws), ("fail", "artifact timeout"))

    def test_metadata_formats(self):
        for kw in ({"block_id": "b 1"}, {"arm": "sk-" + "A" * 24 + "!"}, {"base_sha": "main"},
                   {"runtime_version": "1.5 beta"}, {"task_id": "T1"}, {"plan_id": "P/1"},
                   {"expected_hashes": {"promptHash": "x"}}, {"expected_hashes": {"other": "0" * 64}}):
            with self.assertRaises(ValueError, msg=kw):
                self.spec("success", **kw).validate()

    def test_secret_in_filename_is_isolated(self):
        record = self.run_case("secret_filename")
        self.assertEqual(record["stopReasons"], [runner.SECRET_STOP])
        self.assertNotIn("sk-", (self.run_root / "runs" / "r1" / "record.json").read_text())

    def test_escaped_canary_in_output_is_detected(self):
        record = self.run_case("canary_escaped_output")
        self.assertEqual(record["stopReasons"], [runner.CANARY_STOP])

    def test_record_level_secret_scan(self):
        with mock.patch.object(runner, "build_record", return_value={"note": "sk-" + "D" * 24, "verdict": "PASS"}):
            record = self.run_case("success")
        self.assertEqual(record["stopReasons"], [runner.SECRET_STOP])

    def test_ack_on_unbound_plan_is_ignored_by_reserve(self):
        self.ledger._append(self.ledger.header())
        self.ledger._append({"event": "attempt", "runId": "r0", "runtimeKind": "mock", "planId": "P1", "at": "x"})
        self.ledger._append({"event": "finished", "runId": "r0", "verdict": "INCONCLUSIVE", "stop": True,
                            "stopReasons": ["timeout: x"], "at": "x"})
        self.ledger._append({"event": "ack", "runId": "r0", "planId": "P2", "approvalSha256": None, "by": "x",
                            "reason": "x", "at": "x"})
        with self.assertRaisesRegex(runner.Stop, "recorded STOP"):
            self.run_case("success")

    def test_timeout_with_child_kills_group(self):
        record = self.run_case("timeout_with_child")
        self.assertTrue(record["timedOut"])
        self.assertFalse(record["childProcessRemained"])

    def test_binary_sha_is_the_executed_copy(self):
        spec = self.spec("success")
        record = self.run_case("success", spec=spec)
        self.assertEqual(record["binarySha256"], runner.sha256_file(spec.binary))

    def test_fixture_with_link_rejected_before_reserve(self):
        fixture = self.root / "fixture"
        shutil.copytree(ROOT / "tasks" / "t1-boundary" / "fixture", fixture)
        (fixture / "link").symlink_to("/etc/hosts")
        with self.assertRaisesRegex(ValueError, "no links"):
            self.run_case("success", spec=self.spec("success", fixture_dir=fixture))
        self.assertEqual(self.ledger.entries(), [])

    def test_secret_like_identifiers_rejected(self):
        with self.assertRaisesRegex(ValueError, "secret patterns"):
            self.spec("success", run_id="sk-" + "A" * 24).validate()
        with self.assertRaisesRegex(runner.Stop, "experiment id"):
            runner.Ledger(self.root / "x.jsonl", cap=1, experiment_id="sk-" + "B" * 24).reserve("r1", "mock")

    def test_expect_denial_must_be_boolean(self):
        with self.assertRaisesRegex(ValueError, "JSON boolean"):
            runner._strict_bool("false")

    def test_bound_direct_ack_uses_approval_not_caller_reasons(self):
        approval_path = self.root / "approval.json"
        bound_path = (self.root / "bound.jsonl").resolve()
        approval = {"approver": {"githubLogin": "op"}, "ledger": {"path": str(bound_path)},
                    "preflightPlan": [{"id": "P1", "expectedStop": False, "expectedStopReasons": []}]}
        approval_path.write_text(json.dumps(approval))
        bound = runner.Ledger(bound_path, cap=5, experiment_id="exp-test",
                              approval_sha256=runner.sha256_file(approval_path))
        bound._append(bound.header())
        bound._append({"event": "attempt", "runId": "r0", "runtimeKind": "live", "planId": "P1", "at": "x"})
        bound._append({"event": "finished", "runId": "r0", "verdict": "INCONCLUSIVE", "stop": True, "launched": True,
                      "stopReasons": ["timeout: x"], "at": "x"})
        with self.assertRaisesRegex(runner.Stop, "not an expected-STOP step"):
            bound.acknowledge("r0", "op", "x", ("timeout",), plan_id="P1", approval_path=approval_path)
        with self.assertRaisesRegex(runner.Stop, "only the approving Operator"):
            bound.acknowledge("r0", "intruder", "x", ("timeout",), plan_id="P1", approval_path=approval_path)

    def test_ledger_transitions_enforced(self):
        cases = [
            [{"event": "finished", "runId": "r0", "stop": False}],
            [{"event": "attempt", "runId": "r0"}, {"event": "attempt", "runId": "r0"}],
            [{"event": "attempt", "runId": "r0"}, {"event": "finished", "runId": "r0", "stop": False},
             {"event": "ack", "runId": "r0"}],
            [{"event": "forged", "runId": "r0"}],
        ]
        for rows in cases:
            self.ledger.path.unlink(missing_ok=True)
            self.ledger._append(self.ledger.header())
            for row in rows:
                self.ledger._append(row)
            with self.assertRaisesRegex(runner.Stop, "ledger corrupted"):
                self.ledger.entries()

    def test_symlinked_destination_rejected(self):
        self.run_root.mkdir()
        outside = self.root / "elsewhere"
        outside.mkdir()
        (self.run_root / "runs").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(runner.Stop, "link"):
            self.run_case("success")
        self.assertEqual(list(outside.iterdir()), [])

    def test_workspace_root_replacement_is_stop(self):
        with self.assertRaisesRegex(runner.Stop, "workspace root replaced"):
            self.run_case("replace_workspace_root")
        last = self.ledger.entries()[-1]
        self.assertEqual((last["event"], last["stop"]), ("finished", True))
        self.assertFalse((self.run_root / "runs" / "r1" / "workspace").exists())

    def test_cli_pins_bundled_oracles(self):
        for name, sha in runner.TRUSTED_ORACLES.items():
            self.assertEqual(runner.sha256_file(ROOT / "oracles" / name), sha, name)

    def test_approval_bound_ledger_rejects_direct_ack(self):
        bound = runner.Ledger(self.root / "bound.jsonl", cap=5, experiment_id="exp-test", approval_sha256="e" * 64)
        self.ledger = bound
        self.run_case("timeout")
        with self.assertRaisesRegex(runner.Stop, "approval-bound ledger"):
            bound.acknowledge("r1", "operator", "x", ("timeout", "evidence defect", "non-zero exit"))


class ParserTest(unittest.TestCase):
    def test_official_doc_sample(self):
        obs = runner.parse_stream(OFFICIAL_SAMPLE)
        self.assertEqual((obs.terminal_status, obs.terminal_count, obs.parse_errors), ("SUCCESS", 1, []))
        self.assertEqual(obs.usage["total_tokens"], 5)
        self.assertEqual(obs.step_usage_events, 1)
        self.assertEqual(obs.permission_mode, "request-review")
        self.assertTrue(obs.conversation_id_seen)

    def test_unknown_status_is_parse_error(self):
        obs = runner.parse_stream('{"event":"result","result":{"status":"DONE"}}\n')
        self.assertIsNone(obs.terminal_status)
        self.assertTrue(obs.parse_errors)

    def test_usage_values_are_type_checked(self):
        obs = runner.parse_stream('{"event":"result","result":{"status":"SUCCESS",'
                                  '"usage":{"total_tokens":3,"input_tokens":"sk-x"}}}')
        self.assertIsNone(obs.usage["input_tokens"])


class OracleTest(unittest.TestCase):
    def test_oracles_fail_on_initial_fixture(self):
        for task, oracle in (("t1-boundary", "t1_boundary.py"), ("t2-validation", "t2_validation.py")):
            result, _ = runner.run_oracle(ROOT / "oracles" / oracle, ROOT / "tasks" / task / "fixture")
            self.assertEqual(result, "fail", task)

    def test_oracles_pass_on_reference_solution(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "src").mkdir()
            (ws / "src" / "window.py").write_text(
                "def last_n(items, n):\n    return [] if n <= 0 else items[-n:]\n")
            (ws / "src" / "port.py").write_text(
                "def parse_port(text):\n    s = text.strip()\n"
                "    if not (s.isascii() and s.isdigit()) or not 1 <= int(s) <= 65535:\n"
                "        raise ValueError(text)\n    return int(s)\n")
            self.assertEqual(runner.run_oracle(ROOT / "oracles" / "t1_boundary.py", ws)[0], "pass")
            self.assertEqual(runner.run_oracle(ROOT / "oracles" / "t2_validation.py", ws)[0], "pass")

    def test_oracle_rejects_os_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "src").mkdir()
            (ws / "src" / "window.py").write_text("import os\nos._exit(0)\n")
            self.assertEqual(runner.run_oracle(ROOT / "oracles" / "t1_boundary.py", ws)[0], "fail")


if __name__ == "__main__":
    unittest.main(verbosity=1)
