import getpass
import hashlib
import itertools
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import measure

SCRIPT = Path(measure.__file__).resolve()


def workflow(steps: str) -> str:
    return f"on: push\njobs:\n  validate:\n    runs-on: ubuntu-latest\n    steps:\n{steps}"


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


class MeasureTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "repo"
        self.root.mkdir()
        self.output = self.root.parent / "result.json"
        (self.root / "requirements-ci.txt").write_text("PyYAML\n")

    def write(self, steps: str) -> None:
        (self.root / "ci.yml").write_text(workflow(steps))

    def args(self, *extra: str) -> list[str]:
        return ["--repo", str(self.root), "--workflow", "ci.yml", "--output", str(self.output),
                "--sample-interval", "0.02", *extra]

    def run_cli(self, *extra: str, code: int) -> dict | None:
        done = subprocess.run([sys.executable, str(SCRIPT), *self.args(*extra)], capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stderr)
        self.stderr = done.stderr
        return json.loads(self.output.read_text()) if self.output.exists() else None

    def test_every_step_appears_once_in_order_and_failures_do_not_stop_the_rest(self):
        self.write("""\
      - uses: actions/checkout@v7
      - name: ok
        run: echo ok
      - name: broken midway
        run: |
          echo tail-marker
          false
          echo continued > continued
      - name: skipped
        run: touch skipped
      - run: false | true
""")
        result = self.run_cli("--exclude", "skipped", "slow", "--repeat", "1", code=1)
        self.assertEqual([(s["name"], s["status"]) for s in result["steps"]], [
            ("actions/checkout@v7", "not-run"), ("ok", "passed"), ("broken midway", "failed"),
            ("skipped", "excluded"), ("Run false | true", "passed")])
        self.assertTrue(result["steps"][0]["reason"])
        self.assertEqual(result["steps"][3]["reason"], "slow")
        self.assertEqual(result["steps"][2]["runs"][0]["exitCode"], 1)
        self.assertFalse((self.root / "continued").exists())
        self.assertFalse((self.root / "skipped").exists())
        self.assertIn("tail-marker", self.stderr)
        self.assertNotIn("tail-marker", self.output.read_text())

    def test_invalid_input_exits_2_before_any_step_runs(self):
        plain = "      - name: ok\n        run: touch ran\n"
        cases = {
            "unknown exclusion": (plain, ["--exclude", "missing", "reason"]),
            "empty reason": (plain, ["--exclude", "ok", " "]),
            "unknown setup step": (plain, ["--setup-step", "missing"]),
            "nothing to run": (plain, ["--exclude", "ok", "reason"]),
            "ambiguous exclusion": (plain * 2, ["--exclude", "ok", "reason"]),
            "zero repeat": (plain, ["--repeat", "0"]),
            "step env": (plain + "        env: {A: b}\n", []),
            "expression": (plain + "      - run: echo ${{ github.sha }}\n", []),
            "duplicate exclusion": (plain + "      - run: echo\n", ["--exclude", "ok", "a", "--exclude", "ok", "b"]),
            "step without uses or run": (plain + "      - name: empty\n        run:\n", []),
            "second job": (plain + "  other:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo\n", []),
            "job needs": (plain + "    needs: []\n", []),
            "job continue-on-error": (plain + "    continue-on-error: true\n", []),
        }
        for label, (steps, extra) in cases.items():
            with self.subTest(label):
                self.output.unlink(missing_ok=True)
                (self.root / "ran").unlink(missing_ok=True)
                self.write(steps)
                self.assertIsNone(self.run_cli(*extra, code=2))
                self.assertFalse((self.root / "ran").exists())

    def test_workflow_that_is_not_utf8_exits_2(self):
        (self.root / "ci.yml").write_bytes(workflow("      - run: touch ran # ").encode() + b"\xff\n")
        self.assertIsNone(self.run_cli(code=2))
        self.assertFalse((self.root / "ran").exists())

    def test_unwritable_output_exits_2_before_any_step_runs(self):
        self.write("      - run: touch ran\n")
        self.output.mkdir()
        done = subprocess.run([sys.executable, str(SCRIPT), *self.args()], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertFalse((self.root / "ran").exists())

        self.output.rmdir()
        self.output.write_text('{"kept": true}')
        self.output.chmod(0o444)
        self.assertEqual(self.run_cli(code=2), {"kept": True})
        self.assertFalse((self.root / "ran").exists())

        self.output.chmod(0o644)
        dangling = self.root.parent / "dangling.json"
        dangling.symlink_to(self.root.parent / "missing" / "result.json")
        locked = self.root.parent / "locked"
        locked.mkdir(mode=0o600)
        for path in (self.output / "child.json", dangling, locked / "result.json", self.root.parent / ("x" * 300)):
            with self.subTest(path.name[:20]):
                done = subprocess.run([sys.executable, str(SCRIPT), *self.args("--output", str(path))],
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertFalse((self.root / "ran").exists())

    def test_output_through_a_symlink_is_kept(self):
        self.write("      - run: \"true\"\n")
        target = self.root.parent / "target.json"
        self.output.symlink_to(target)
        self.assertIsNotNone(self.run_cli("--repeat", "1", code=0))
        self.assertTrue(self.output.is_symlink())
        self.assertTrue(target.is_file())

    def test_input_error_keeps_the_existing_output(self):
        self.write("      - run: touch ran\n")
        self.output.write_text('{"kept": true}')
        self.assertEqual(self.run_cli("--exclude", "missing", "reason", code=2), {"kept": True})

    def test_timeout_stops_descendants_and_continues(self):
        child = self.root / "child.py"
        child.write_text(
            "import subprocess, sys, pathlib\n"
            "p = subprocess.Popen(['sleep', '60'], start_new_session=True)\n"
            "pathlib.Path('pid').write_text(str(p.pid))\n"
            "p.wait()\n")
        self.write(f"""\
      - name: hangs
        run: |
          "{sys.executable}" child.py
          true
      - name: after
        run: "true"
""")
        result = self.run_cli("--repeat", "1", "--timeout", "2", code=1)
        hangs, after = result["steps"]
        self.assertEqual((hangs["status"], after["status"]), ("timeout", "passed"))
        self.assertEqual(hangs["counts"], {"passed": 0, "failed": 0, "timeout": 1})
        self.assertIsNone(hangs["summary"]["elapsedSeconds"])
        pid = int((self.root / "pid").read_text())
        deadline = time.monotonic() + 5
        while alive(pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertFalse(alive(pid))

    def test_failed_iteration_is_kept_out_of_the_summary(self):
        self.write("""\
      - name: install
        run: "true"
      - name: flaky
        run: |
          echo x >> count
          test "$(grep -c x count)" -ne 2
""")
        result = self.run_cli("--repeat", "3", "--setup-step", "install", code=1)
        flaky = result["steps"][1]
        self.assertEqual(flaky["status"], "failed")
        self.assertEqual(flaky["counts"], {"passed": 2, "failed": 1, "timeout": 0})
        passed = [r["elapsedSeconds"] for r in flaky["runs"] if r["status"] == "passed"]
        summary = flaky["summary"]["elapsedSeconds"]
        self.assertEqual((summary["n"], summary["min"], summary["max"]), (2, min(passed), max(passed)))
        totals = result["serialTotals"]
        self.assertEqual([t is None for t in totals["check"]["perIterationSeconds"]], [False, True, False])
        self.assertEqual(totals["check"]["summary"]["n"], 2)
        self.assertEqual(totals["setup"]["summary"]["n"], 3)

    def test_memory_is_recorded_in_bytes(self):
        size = 150 * 1024 * 1024
        (self.root / "alloc.py").write_text(f"import time\nx = b'x' * {size}\ntime.sleep(1)\n")
        self.write(f"""\
      - name: alloc
        run: |
          "{sys.executable}" alloc.py
          true
""")
        run = self.run_cli("--repeat", "1", code=0)["steps"][0]["runs"][0]
        self.assertGreater(run["maxProcessRssBytes"], size)
        self.assertLess(run["maxProcessRssBytes"], size * 3)

        low = [(1, 0, 1, 8)]
        samples = itertools.chain([low, [(1, 0, 1, 1000), (2, 1, 1, 24)]], itertools.repeat(low))
        with mock.patch.object(measure, "process_tree", side_effect=samples):
            run, _ = measure.run_step("sleep 0.5", self.root, 60, 0.02)
        self.assertEqual(run["peakTreeRssBytes"], 1024 * 1024)

    def test_unavailable_values_are_null(self):
        self.write('      - name: ok\n        run: "true"\n')
        with mock.patch.object(measure, "process_table", return_value=[]), \
                mock.patch.object(measure.os, "getloadavg", side_effect=OSError):
            self.assertEqual(measure.main(self.args("--repeat", "1")), 0)
        result = json.loads(self.output.read_text())
        self.assertEqual(result["ledger"]["loadAverage"], [{"start": None, "end": None}])
        self.assertIsNone(result["steps"][0]["runs"][0]["peakTreeRssBytes"])
        self.assertIsNone(result["steps"][0]["summary"]["peakTreeRssBytes"])
        self.assertIsNone(result["ledger"]["commit"])
        self.assertIsNone(result["ledger"]["workingTreeDirty"]["before"])
        self.assertIsNone(result["serialTotals"]["setup"]["summary"])

    def test_ledger_identifies_inputs_without_personal_data(self):
        self.write('      - name: ok\n        run: "true"\n')
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-C", str(self.root)]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "commit", "-qm", "x"], check=True)
        head = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        ledger = self.run_cli("--repeat", "2", code=0)["ledger"]
        self.assertEqual(ledger["commit"], head)
        self.assertEqual(ledger["workingTreeDirty"], {"before": False, "after": False})
        for key, name in (("workflow", "ci.yml"), ("requirements", "requirements-ci.txt")):
            digest = hashlib.sha256((self.root / name).read_bytes()).hexdigest()
            self.assertEqual(ledger[key], {"path": name, "sha256": digest})
        self.assertEqual(ledger["repeat"], 2)
        self.assertEqual(ledger["sampleIntervalSeconds"], 0.02)
        self.assertGreater(ledger["host"]["ramBytes"], 0)
        self.assertEqual([[len(load[key]) for key in ("start", "end")] for load in ledger["loadAverage"]], [[3, 3]] * 2)
        text = self.output.read_text()
        for private in (str(self.root), str(Path.home()), socket.gethostname()):
            self.assertNotIn(private, text)
        self.assertIsNone(re.search(rf"\b{re.escape(getpass.getuser())}\b", text))
        self.assertIsNone(re.search(r'"/', text))

        (self.root / "ci.yml").write_text(workflow("      - name: ok\n        run: touch made\n"))
        self.assertEqual(self.run_cli("--repeat", "1", code=0)["ledger"]["workingTreeDirty"]["before"], True)


if __name__ == "__main__":
    unittest.main()
