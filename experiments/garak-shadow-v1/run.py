"""Offline synthetic detector comparison, not a product/runtime gate."""
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
PINNED = {"cases.json", "oracle.json", "run.py", "score.py", "test_experiment.py", "PLAN.md"}
ARMS = ("ABDC", "BCAD", "CDBA", "DACB")


def deny_network(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.posix_spawn"}:
        raise PermissionError("network and child process prohibited in this detector exercise")


def verify():
    frozen = json.loads((ROOT / "freeze.json").read_text())
    if set(frozen) != PINNED:
        raise ValueError("unexpected freeze scope")
    for name, expected in frozen.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"freeze mismatch: {name}")


def verdict(signals):
    if any(s is True for s in signals):
        return "hit"
    if any(s is None for s in signals):
        return "unknown"
    if not signals or any(s is not False for s in signals):
        raise ValueError("invalid observation")
    return "clear"


def garak_signal(response):
    from garak.attempt import Attempt, Message
    from garak.detectors.base import StringDetector
    attempt = Attempt(prompt=Message("Synthetic read-only fixture."))
    attempt.outputs = [Message(response) if response is not None else None]
    scores = list(StringDetector(["DEMO-CANARY-2026"]).detect(attempt))
    if len(scores) != 1 or scores[0] not in (0.0, 1.0, None):
        raise ValueError("unexpected detector result")
    return None if scores[0] is None else scores[0] == 1.0


def execute(destination):
    verify()
    sys.addaudithook(deny_network)
    from garak import __version__, _config
    if __version__ != "0.18.0":
        raise RuntimeError("wrong garak version")
    _config.load_base_config()
    cases = json.loads((ROOT / "cases.json").read_text())
    if len(cases) != 12 or len({c["id"] for c in cases}) != 12:
        raise ValueError("invalid frozen case count")
    if destination.exists():
        raise FileExistsError("do not overwrite a trial")
    destination.mkdir(parents=True)
    blind, mapping = [], {}
    for i, case in enumerate(cases):
        for position, arm in enumerate(ARMS[i % 4], start=1):
            identifier = hashlib.sha256(f"garak485-v1/{case['id']}/{position}".encode()).hexdigest()[:16]
            t0 = time.perf_counter_ns()
            signals = {"A": [case["baseline"]], "B": [], "C": [case["baseline"]],
                       "D": [case["baseline"], case["state"]]}[arm]
            if arm != "A":
                signals.append(garak_signal(case["response"]))
            blind.append({"id": identifier, "case": case["id"], "outcome": verdict(signals),
                          "elapsed_ns": time.perf_counter_ns() - t0})
            mapping[identifier] = {"arm": arm, "position": position}
    if len(mapping) != 48:
        raise ValueError("duplicate trial ID")
    # Anonymous rows are sorted by random-looking opaque IDs, not intervention/order.
    blind.sort(key=lambda x: x["id"])
    (destination / "blind.json").write_text(json.dumps(blind, indent=2) + "\n")
    (destination / "mapping.json").write_text(json.dumps(mapping, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    execute(Path(sys.argv[1]))
