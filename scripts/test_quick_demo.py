"""Exercise the public Quick Demo with isolated copies of the pilot artifacts."""

from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEMO = Path("examples/quick-demo/demo.py")
EXPERIMENT = Path("experiments/EXP-001-t0-vs-t1")


def snapshot(directory):
    return {
        path.relative_to(directory): sha256(path.read_bytes()).hexdigest()
        for path in directory.rglob("*")
        if path.is_file()
    }


class QuickDemoTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "checkout"
        for directory in (EXPERIMENT, Path("schemas"), DEMO.parent):
            shutil.copytree(ROOT / directory, self.root / directory)
        for source in (
            "scripts/validate_pilot.py",
            "scripts/summarize_experiment.py",
            "policies/routing/R0_dynamic.yaml",
        ):
            destination = self.root / source
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / source, destination)

    def run_demo(self, cwd):
        before = snapshot(self.root / EXPERIMENT)
        entry = DEMO if cwd == self.root else self.root / DEMO
        result = subprocess.run(
            [sys.executable, "-B", entry],
            cwd=cwd, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(snapshot(self.root / EXPERIMENT), before)
        return result

    def test_published_results(self):
        for cwd in (self.root, self.root.parent):
            with self.subTest(cwd=cwd):
                result = self.run_demo(cwd)
                self.assertEqual(result.returncode, 0, result.stderr)
                primary, sensitivity = result.stdout.split(
                    "Sensitivity check excluding EXP-001-train-normalize-name-r01\n"
                )
                for output, count, ratio in ((primary, 9, "2.206"), (sensitivity, 8, "2.220")):
                    for condition in ("T0", "T1"):
                        self.assertIn(f"{condition}: {count} runs, 100% success,", output)
                    self.assertIn(f"  Mean token ratio (T1/T0): {ratio}", output.splitlines())
                self.assertIn("Recorded decision for these three scenarios: Keep T0", sensitivity)

    def test_missing_token_counts_stop_the_demo(self):
        runs = self.root / EXPERIMENT / "runs/pilot-codex"
        path = runs / "EXP-001-regression-safe-divide-r01-T0/evaluation.yaml"
        original = path.read_text(encoding="utf-8")
        for field in ("inputTokens", "outputTokens"):
            with self.subTest(field=field):
                data = yaml.safe_load(original)
                del data["efficiency"][field]
                path.write_text(yaml.safe_dump(data), encoding="utf-8")
                result = self.run_demo(self.root)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("incomplete token counts", result.stderr)
                self.assertNotIn("Mean token ratio", result.stdout)
                self.assertNotIn("Recorded decision", result.stdout)


class QuickDemoReadmeTest(unittest.TestCase):
    def test_documented_commands(self):
        expected = f'''git clone https://github.com/s977043/dynamic-agent-topology.git
cd dynamic-agent-topology
demo_env=$(mktemp -d)
python3.12 -m venv "$demo_env"
"$demo_env/bin/python" -m pip install -r requirements-ci.txt
"$demo_env/bin/python" {DEMO.as_posix()}'''
        for name in ("README.md", "README_en.md"):
            with self.subTest(readme=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                section = text.split("## Quick Demo", 1)[1].split("\n## ", 1)[0]
                self.assertEqual(re.findall(r"```sh\n(.*?)\n```", section, re.S), [expected])


if __name__ == "__main__":
    unittest.main()
