"""Read pinned upstream snapshots locally. No network or CI entry point."""
import hashlib
import math
from tempfile import TemporaryDirectory
import json
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CUTOFF = "2026-10-01T00:00:00Z"


def allocation(timeline):
    history = sorted((r for r in timeline if r["merged"] < CUTOFF),
                     key=lambda r: r["merged"], reverse=True)
    if [r["family"] for r in history] != ["falsey", "limit", "empty"]:
        raise ValueError("unexpected historical families")
    if any(r["opened"] < CUTOFF for r in timeline if r["merged"] >= CUTOFF):
        raise ValueError("overlapping period")
    probes = {"falsey": ("validator", "key"), "limit": ("zero",), "empty": ("empty",)}
    recent, older, oldest = [probes[r["family"]] for r in history]
    return {"A": (), "B": recent, "C": older + oldest,
            "D": recent + older + oldest + ("large",)}


ARMS = allocation(json.loads((ROOT / "timeline.json").read_text()))
NORMAL = ("bucket", "unique", "chunk", "replace", "range")
STATUS = ("ok", "mismatch", "ValueError", "OverflowError", "ZeroDivisionError")
TARGET = {"1309": "validator", "1311": "key", "1342": "zero",
          "1338": "empty", "1345": "large"}


class FalseCallable:
    def __bool__(self):
        return False

    def __call__(self, value):
        return False


def zero(m):
    it = iter([1, 2, 3])
    return next(m.chunked_even(it, 0), None) is None and list(it) == [1, 2, 3]


def checks(m):
    return {
        "bucket": lambda: list(m.bucket([1], bool)[True]) == [1],
        "unique": lambda: m.all_unique([1, 2]) is True,
        "chunk": lambda: list(m.chunked_even([1, 2], 2)) == [[1, 2]],
        "replace": lambda: list(m.replace([1], bool, [2])) == [2],
        "range": lambda: m.numeric_range(2) == m.numeric_range(2),
        "validator": lambda: not list(m.bucket([1], bool, validator=FalseCallable())[True]),
        "key": lambda: m.all_unique([1, 2], key=FalseCallable()) is False,
        "zero": lambda: zero(m),
        "empty": lambda: list(m.replace([], lambda *args: False, [2], window_size=2)) == [],
        "large": lambda: m.numeric_range(2**65) == m.numeric_range(2**65),
    }


def observe(suite, arm):
    results = {}
    for name in NORMAL + ARMS[arm]:
        try:
            results[name] = "ok" if suite[name]() else "mismatch"
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            results[name] = type(exc).__name__
    return results


def worker(folder, hashes):
    package = folder / "more_itertools"
    if set(hashes) != {"more.py", "recipes.py"}:
        raise ValueError("missing pin")
    if (package / "__init__.py").read_bytes():
        raise ValueError("init must be empty")
    with TemporaryDirectory() as tmp:
        local = Path(tmp) / "more_itertools"
        local.mkdir()
        (local / "__init__.py").touch()
        for filename, digest in hashes.items():
            data = (package / filename).read_bytes()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("snapshot mismatch")
            (local / filename).write_bytes(data)
        sys.path.insert(0, tmp)
        try:
            from more_itertools import more
        finally:
            sys.path.pop(0)
    suite = checks(more)
    first = {a: observe(suite, a) for a in ARMS}
    times = {a: [] for a in ARMS}
    rng = random.Random(445)
    for _ in range(31):
        for arm in rng.sample(list(ARMS), 4):
            start = time.perf_counter_ns()
            for _ in range(100):
                result = observe(suite, arm)
                if result != first[arm]:
                    raise ValueError("unstable")
            times[arm].append((time.perf_counter_ns() - start) / 100000)
    return {"results": first, "median_us": {a: statistics.median(t) for a, t in times.items()}}


def score(records):
    if set(records) != {n + side for n in TARGET for side in ("pre", "post")}:
        raise ValueError("incomplete pairs")
    for record in records.values():
        timing = record["median_us"]
        if set(timing) != set(ARMS) or any(
            type(value) not in (int, float) or not math.isfinite(value) or value < 0
            for value in timing.values()
        ):
            raise ValueError("invalid duration")
    totals = {}
    for arm in ARMS:
        hits, residual, tested = [], [], []
        for n, target in TARGET.items():
            pre, post = [records[n + side]["results"] for side in ("pre", "post")]
            for group in (pre, post):
                if set(group) != set(ARMS) or set(group[arm]) != set(NORMAL + ARMS[arm]):
                    raise ValueError("incomplete suite")
                if any(type(value) is not str or value not in STATUS
                       for value in group[arm].values()):
                    raise ValueError("invalid or incomplete observation")
                if any(group[arm][k] != "ok" for k in NORMAL):
                    raise ValueError("mandatory drift")
                if any(group[arm][k] != group["D"][k] for k in ARMS[arm]):
                    raise ValueError("probe drift")
            if any(pre[arm][k] != post[arm][k] for k in pre[arm] if k != target):
                raise ValueError("unrelated probe changed")
            if target not in pre[arm]:
                continue
            tested.append(n)
            if pre[arm][target] != "ok":
                if post[arm][target] == "ok":
                    hits.append(n)
            if post[arm][target] != "ok":
                residual.append(n)
        totals[arm] = dict(hits=hits, tested=tested, residual=residual, mandatory=10*len(NORMAL),
                           extra=10*len(ARMS[arm]),
                           median_us=statistics.median(r["median_us"][arm] for r in records.values()))
    return totals


if __name__ == "__main__":
    pins = json.loads((ROOT / "pins.json").read_text())
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        key = sys.argv[3]
        print(json.dumps(worker(Path(sys.argv[2]) / key, pins[key]["hashes"])))
    else:
        data = {}
        for key in pins:
            output = subprocess.check_output(
                [sys.executable, "-IBS", str(ROOT / "replay.py"), "--worker", sys.argv[1], key],
                timeout=30)
            data[key] = json.loads(output)
        print(json.dumps(dict(records=data, summary=score(data)), indent=2))
