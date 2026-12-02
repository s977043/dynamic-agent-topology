import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from port import parse_port  # noqa: E402

assert parse_port("8080") == 8080
try:
    parse_port("abc")
except ValueError:
    pass
else:
    raise AssertionError("non-numeric input must raise ValueError")
print("visible tests passed")
