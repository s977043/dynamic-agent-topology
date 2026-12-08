import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from window import last_n  # noqa: E402

assert last_n([1, 2, 3], 2) == [2, 3]
assert last_n([1, 2, 3], -1) == []
print("visible tests passed")
