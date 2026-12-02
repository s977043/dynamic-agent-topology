"""Hidden oracle for t1-boundary. Usage: oracle <artifact dir>. exit 0=pass, 1=fail, 3=artifact timeout, 2=oracle error.

成果物は別processで評価し、nonce付きの結果行が無ければfailとする（import時のexit等で通過させない）。
"""
import json
import os
import secrets
import signal
import subprocess
import sys
from pathlib import Path

ARTIFACT_TIMEOUT = 3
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
        child = subprocess.Popen([sys.executable, "-I", "-B", "-c", CHILD, str(target), FUNC,
                                  json.dumps([c[0] for c in CASES])], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, text=True, cwd=Path(sys.argv[1]), start_new_session=True)
        stdout, _ = child.communicate(nonce + "\n", timeout=20)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.wait()
        return ARTIFACT_TIMEOUT
    finally:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, NameError):
            pass
    done = child
    lines = [ln for ln in stdout.splitlines() if ln.startswith(nonce + " ")]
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
