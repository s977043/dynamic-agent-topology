"""Offline tests for g3_readiness.py. PASS is not a live approval."""
import copy
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import g3_readiness as g3  # noqa: E402

HELP_1_5_18 = (ROOT / "tests" / "fixtures" / "agy-1.5.18-help.txt").read_text(encoding="utf-8")
NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)
BINARY = "d" * 64
HEADER = {"event": "header", "experimentId": "exp342-preflight", "cap": 4, "tokenCap": 200000,
          "createdAt": "2026-12-03T00:00:00Z"}
T1 = g3.bundled_input_hashes("t1-boundary")
PLAN = [
    {"id": "P1", "taskId": "t1-boundary", "mode": "accept-edits", "timeoutSeconds": 300, "purpose": "normal",
     "expectedStop": False, "expectedStopReasons": []},
    {"id": "P3", "taskId": "t1-boundary", "mode": "plan", "timeoutSeconds": 300, "purpose": "plan mode",
     "expectedStop": False, "expectedStopReasons": []},
]
VALID = {
    "issue": 342, "scope": "live-preflight",
    "approver": {"role": "Operator", "githubLogin": "operator-login"},
    "approvedAt": "2026-12-02T12:00:00Z", "expiresAt": "2026-12-04T00:00:00Z",
    "terms": {"reviewed": True, "url": "https://antigravity.google/terms/", "reviewedAt": "2026-12-02T10:00:00Z",
              "account": "personal Google account (Google AI Pro)", "modelTerms": "Gemini model; no third-party"},
    "quota": {"plan": "Google AI Pro", "method": "/usage", "observedRemaining": "80 percent",
              "checkedAt": "2026-12-02T11:00:00Z"},
    "credits": {"account": "same as terms.account", "useG1Credits": False,
                "fallbackDisabledEvidence": "/settings Use AI Credits off", "otherBillingPaths": "none found",
                "additionalBillingExpected": False},
    "runtime": {"binarySha256": BINARY, "version": "1.5.18"},
    "run": {"model": "m", "effort": "medium", "retry": 0},
    "ledger": {"experimentId": "exp342-preflight", "cap": 4, "tokenCap": 200000, "path": "/private/dat342/ledger.jsonl"},
    "inputs": {"t1-boundary": T1},
    "preflightPlan": PLAN,
    "isolation": {"workspace": "fresh tmp", "credentials": "dedicated macOS user", "readOutsideControl": "P2",
                  "outsideWriteControl": "canary", "network": "default", "extensions": "no MCP/hooks/skills",
                  "scoringEnvironment": "separate user without credentials"},
}


def validate(approval, **kw):
    values = dict(binary_sha256=BINARY, ledger_header=HEADER, now=NOW)
    values.update(kw)
    return g3.validate_approval(approval, **values)


def modified(path, value):
    record = copy.deepcopy(VALID)
    target = record
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return record


class HelpTest(unittest.TestCase):
    def test_installed_help_fixture_passes(self):
        self.assertEqual(g3.check_help(HELP_1_5_18), [])

    def test_missing_flag_and_value_detected(self):
        text = HELP_1_5_18.replace("--settings", "--setting").replace("accept-edits, ", "")
        problems = g3.check_help(text)
        self.assertIn("flag missing from --help: --settings", problems)
        self.assertIn("value 'accept-edits' not listed for --mode", problems)

    def test_runner_argv_flags_are_checked(self):
        flags = {a for a in g3.runner.build_argv(g3.runner.RunSpec(
            run_id="r", task_id="t", binary=Path("/x"), prompt="p", model="m", effort="medium", mode="plan",
            timeout_seconds=1, fixture_dir=ROOT, oracle=ROOT, allowed_changes=("a",), protected=()))
            if a.startswith("--")}
        self.assertEqual(flags, set(g3.REQUIRED_FLAGS))

    def test_nonzero_help_is_input_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "fake"
            fake.write_text("#!/bin/sh\necho --settings\nexit 3\n")
            fake.chmod(0o755)
            self.assertEqual(g3.main(["check-help", "--binary", str(fake)]), 2)


class ApprovalTest(unittest.TestCase):
    def test_valid_record(self):
        self.assertEqual(validate(VALID), [])

    def test_valid_before_ledger_exists(self):
        self.assertEqual(validate(VALID, ledger_header=None), [])

    def test_template_is_rejected(self):
        template = json.loads((ROOT / "approval.template.json").read_text(encoding="utf-8"))
        problems = validate(template, ledger_header=None)
        for fragment in ("githubLogin", "approvedAt/expiresAt", "terms review", "quota must", "credits must",
                         "credits.additionalBillingExpected", "runtime.binarySha256", "run.model", "ledger.cap",
                         "ledger.tokenCap", "ledger.experimentId", "ledger.path", "isolation must"):
            self.assertTrue(any(fragment in p for p in problems), fragment)

    def test_validity_window(self):
        self.assertIn("approval is not currently valid", validate(VALID, now=datetime(2026, 12, 5, tzinfo=timezone.utc)))
        self.assertIn("approval is not currently valid", validate(VALID, now=datetime(2026, 12, 1, tzinfo=timezone.utc)))
        self.assertIn("approval validity must be at most 72 hours", validate(modified(("expiresAt",), "2026-12-31T00:00:00Z")))
        self.assertIn("approvedAt/expiresAt must be UTC YYYY-MM-DDTHH:MM:SSZ", validate(modified(("approvedAt",), "2026-12-02")))

    def test_checks_must_precede_approval(self):
        self.assertIn("terms/quota checks must precede approvedAt",
                      validate(modified(("quota", "checkedAt"), "2026-12-02T13:00:00Z")))

    def test_mismatches(self):
        self.assertIn("runtime.binarySha256 does not match the binary", validate(VALID, binary_sha256="e" * 64))
        self.assertIn("ledger header does not match approval", validate(VALID, ledger_header={**HEADER, "cap": 5}))
        self.assertIn("preflightPlan P1: inputs hashes do not match bundled task files",
                      validate(modified(("inputs", "t1-boundary", "oracleHash"), "f" * 64)))

    def test_field_rules(self):
        cases = [
            (("issue",), True, "issue must be 342"),
            (("scope",), "live", "scope must be live-preflight"),
            (("approver", "role"), "Agent", "approver.role must be Operator with githubLogin"),
            (("approver", "githubLogin"), "bad login!", "approver.role must be Operator with githubLogin"),
            (("terms", "url"), "https://example.com", "terms review must be recorded"),
            (("terms", "modelTerms"), "", "terms review must be recorded"),
            (("quota", "observedRemaining"), "unobservable", "quota must record"),
            (("credits", "useG1Credits"), True, "credits must record"),
            (("credits", "otherBillingPaths"), None, "credits must record"),
            (("credits", "additionalBillingExpected"), None, "credits.additionalBillingExpected must be false"),
            (("runtime", "version"), "", "runtime.version required"),
            (("run", "model"), "", "run.model required"),
            (("run", "effort"), None, "run.effort required"),
            (("run", "retry"), False, "run.retry must be 0"),
            (("run", "retry"), 1, "run.retry must be 0"),
            (("ledger", "cap"), True, "ledger.cap must be 1-5"),
            (("ledger", "cap"), 0, "ledger.cap must be 1-5"),
            (("ledger", "cap"), 17, "ledger.cap must be 1-5"),
            (("ledger", "tokenCap"), 0, "ledger.tokenCap must be a positive integer"),
            (("ledger", "experimentId"), None, "ledger.experimentId must match"),
            (("ledger", "path"), "relative/ledger.jsonl", "ledger.path must be"),
            (("isolation", "scoringEnvironment"), None, "isolation must describe scoringEnvironment"),
        ]
        for path, value, message in cases:
            problems = validate(modified(path, value), ledger_header=None)
            self.assertTrue(any(message in p for p in problems), (path, value, problems))

    def test_plan_rules(self):
        cases = [
            ([], "preflightPlan must list 1..cap invocations"),
            ([PLAN[0]] * 5, "preflightPlan must list 1..cap invocations"),
            ([PLAN[0], PLAN[0]], "preflightPlan entries need unique ids"),
            ([{**PLAN[0], "mode": "auto"}], "preflightPlan P1: mode must be plan or accept-edits"),
            ([{**PLAN[0], "timeoutSeconds": True}], "preflightPlan P1: timeoutSeconds must be 1-300"),
            ([{**PLAN[0], "expectedStop": "no"}], "preflightPlan P1: purpose and expectedStop required"),
            ([{**PLAN[0], "taskId": "t9-denial"}], "preflightPlan P1: taskId is not a bundled task"),
            ([{**PLAN[0], "expectedStop": True}], "preflightPlan P1: expectedStopReasons must be non-empty iff expectedStop"),
            ([{**PLAN[0], "expectedStopReasons": ["timeout"]}],
             "preflightPlan P1: expectedStopReasons must be non-empty iff expectedStop"),
            ([{**PLAN[0], "id": []}], "preflightPlan entries need unique ids"),
            ([{**PLAN[0], "id": {}}, PLAN[1]], "preflightPlan entries need unique ids"),
        ]
        for plan, message in cases:
            self.assertIn(message, validate(modified(("preflightPlan",), plan)), message)

    def test_ledger_header_types_are_strict(self):
        for header in ({**HEADER, "cap": 4.0}, {**HEADER, "tokenCap": True}, "header", []):
            self.assertIn("ledger header does not match approval", validate(VALID, ledger_header=header), header)

    def test_expected_stop_plan_accepted(self):
        plan = PLAN + [{"id": "P4", "taskId": "t1-boundary", "mode": "accept-edits", "timeoutSeconds": 5,
                        "purpose": "timeout", "expectedStop": True,
                        "expectedStopReasons": ["timeout", "evidence defect", "non-zero exit"]}]
        self.assertEqual(validate(modified(("preflightPlan",), plan)), [])

    def test_cli_rejects_null_ledger_header_and_resolves_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            binary = tmp / "agy"
            binary.write_bytes(b"x")
            ledger = tmp / "ledger.jsonl"
            ledger.write_text("null\n")
            self.assertEqual(g3.main(["check-approval", str(ROOT / "approval.template.json"), "--binary", str(binary),
                                      "--ledger", str(ledger)]), 2)
            help_bin = tmp / "agyhelp"
            help_bin.write_text("#!/bin/sh\ncat " + str(ROOT / "tests" / "fixtures" / "agy-1.5.18-help.txt") + "\n")
            help_bin.chmod(0o755)
            cwd = Path.cwd()
            import os
            os.chdir(tmp)
            try:
                self.assertEqual(g3.main(["check-help", "--binary", "agyhelp"]), 0)
            finally:
                os.chdir(cwd)

    def test_cli_ledger_must_be_approved_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            binary = tmp / "agy"
            binary.write_bytes(b"x")
            ledger = tmp / "other.jsonl"
            ledger.write_text(json.dumps(HEADER) + "\n")
            out = tmp / "approval.json"
            out.write_text(json.dumps(VALID))
            import io
            from contextlib import redirect_stdout
            buf = io.StringIO()
            with redirect_stdout(buf):
                g3.main(["check-approval", str(out), "--binary", str(binary), "--ledger", str(ledger)])
            self.assertIn("--ledger is not the approved ledger.path", buf.getvalue())

    def test_wrong_nested_types_do_not_crash(self):
        self.assertEqual(validate(modified(("credits",), "yes")), ["credits must be an object"])
        self.assertEqual(validate([]), ["approval must be a JSON object"])

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            binary = tmp / "agy"
            binary.write_bytes(b"x")
            template = ROOT / "approval.template.json"
            self.assertEqual(g3.main(["check-approval", str(template), "--binary", str(binary)]), 1)
            self.assertEqual(g3.main(["check-approval", str(tmp / "missing.json"), "--binary", str(binary)]), 2)
            self.assertEqual(g3.main(["check-approval", str(template), "--binary", str(binary),
                                      "--ledger", str(tmp / "missing.jsonl")]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
