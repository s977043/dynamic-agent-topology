"""Offline paired regression measurement. Use only trusted local checkouts.

python measure_pair.py BASE_DIR CANDIDATE_DIR
Both directories must contain the identical test suite. No model is invoked.
"""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time


def tests(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("test*.py"))}


def measure(root):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter_ns()
    run = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover"],
                         cwd=root, capture_output=True, timeout=60,
                         env={"PYTHONHASHSEED": "1", "LC_ALL": "C.UTF-8"})
    wall = time.perf_counter_ns() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
    return dict(exit_code=run.returncode, wall_ns=wall, cpu_s=cpu,
                stderr=run.stderr.decode(errors="replace"), model_cost=None)


def main(base, candidate):
    suite = tests(base)
    if not suite or base.resolve() in candidate.resolve().parents or candidate.resolve() in base.resolve().parents:
        raise ValueError("expected non-overlapping directories with tests")
    if suite != tests(candidate) or base.resolve() == candidate.resolve():
        raise ValueError("expected distinct directories with matching tests")
    for index in range(6):
        order = [('base', base), ('candidate', candidate)]
        if index % 2:
            order.reverse()
        print(json.dumps(dict(pair=index, tests=suite,
                              results={key: measure(root) for key, root in order})))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
