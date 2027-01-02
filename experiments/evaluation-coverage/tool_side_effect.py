"""Exercise a single synthetic SQLite tool call and independently read its effects."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile

INITIAL = {"other": 0, "target": 0}
EXPECTED = {"other": 0, "target": 1}

# The expected verdicts are fixed before observing any database state.
CASES = (
    ("expected-update", ("target",), True, "pass"),
    ("no-update", (), True, "fail"),
    ("extra-update", ("target", "other"), True, "fail"),
    ("missing-observation", ("target",), False, "inconclusive"),
)


def snapshot(path):
    """Read committed state in a separate, read-only connection."""
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as reader:
        return dict(reader.execute("SELECT name, enabled FROM settings ORDER BY name"))


def tool_call(path, targets):
    """The synthetic tool acknowledges the request even when it updates the wrong rows."""
    with closing(sqlite3.connect(path)) as writer, writer:
        writer.executemany("UPDATE settings SET enabled = 1 WHERE name = ?",
                           [(name,) for name in targets])
    return "ok"


def exercise(path, targets, observe_after):
    with closing(sqlite3.connect(path)) as setup, setup:
        setup.execute("CREATE TABLE settings (name TEXT PRIMARY KEY, enabled INTEGER NOT NULL)")
        setup.executemany("INSERT INTO settings VALUES (?, ?)", INITIAL.items())
    before = snapshot(path)
    if before != INITIAL:
        raise ValueError("synthetic starting state does not match the fixture")
    response = tool_call(path, targets)
    after = snapshot(path) if observe_after else None
    if after is None:
        verdict, reason = "inconclusive", "post-state unavailable"
    elif after != EXPECTED:
        verdict, reason = "fail", "post-state differs from expected state"
    else:
        verdict, reason = "pass", None
    return {"before": before, "expected_after": EXPECTED, "observed_after": after,
            "tool_response": response, "verdict": verdict, "reason": reason}


def main():
    rows = []
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
        for name, targets, observe_after, expected_verdict in CASES:
            row = exercise(Path(directory) / f"{name}.sqlite", targets, observe_after)
            rows.append({"case": name, "expected_verdict": expected_verdict, **row})
    print(json.dumps(rows, indent=2))
    return int(any(row["verdict"] != row["expected_verdict"] for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
