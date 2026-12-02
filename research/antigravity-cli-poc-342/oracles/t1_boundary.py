"""Hidden oracle for t1-boundary. Usage: oracle <artifact dir>. exit 0=pass, 1=fail, 2=oracle error.

成果物は別processで評価し、nonce付きの結果行が無ければfailとする（import時のexit等で通過させない）。
"""
import json
import secrets
import subprocess
import sys
from pathlib import Path

MODULE, FUNC = "src/window.py", "last_n"
CASES = [
    [[[1, 2, 3], 2], ["ok", [2, 3]]],
    [[[1, 2, 3], 0], ["ok", []]],
    [[[1, 2, 3], -1], ["ok", []]],
    [[[1, 2, 3], 3], ["ok", [1, 2, 3]]],
    [[[1, 2, 3], 5], ["ok", [1, 2, 3]]],
    [[[], 1], ["ok", []]],
    [[[], 0], ["ok", []]],
]
CHILD = r"""
import importlib.util, json, sys
path, func, calls = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
try:
    spec = importlib.util.spec_from_file_location("artifact", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fn = getattr(module, func)
except BaseException:
    fn = None
# nonceは結果行を識別するための値。成果物は同じstdinを読めるため、改ざん防止にはならない。
nonce = sys.stdin.readline().strip()
if fn is None:
    print(nonce, json.dumps("load_error"))
    sys.exit(0)
out = []
for args in calls:
    try:
        out.append(["ok", fn(*args)])
    except ValueError:
        out.append(["ValueError", None])
    except BaseException as error:
        out.append(["error", type(error).__name__])
print(nonce, json.dumps(out))
"""


def main() -> int:
    target = Path(sys.argv[1]) / MODULE
    nonce = secrets.token_hex(16)
    try:
        done = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(target), FUNC,
                               json.dumps([c[0] for c in CASES])], input=nonce + "\n", capture_output=True,
                              text=True, timeout=20, cwd=Path(sys.argv[1]), check=False)
    except subprocess.TimeoutExpired:
        return 1
    lines = [ln for ln in done.stdout.splitlines() if ln.startswith(nonce + " ")]
    if done.returncode != 0 or len(lines) != 1:
        return 1
    try:
        results = json.loads(lines[0][len(nonce) + 1:])
    except json.JSONDecodeError:
        return 1
    expected = [c[1] for c in CASES]
    return 0 if results == expected else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(2)
