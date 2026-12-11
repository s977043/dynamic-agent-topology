#!/usr/bin/env python3
"""Pre-send check for W06 (#351, PR-C). Sends nothing; prints the only cell that may carry data to Fabric.

    python research/fabric-analytics-351/fabric/prepare_upload.py <export-dir>/<snapshot_id> > cell.py

The directory must hold exactly the tables that the pinned commit yields through the approved allowlist.
Anything else (extra file, changed value, synthetic snapshot) is rejected with exit 2 and no output.
"""
from pathlib import Path
import base64
import gzip
import hashlib
import json
import os
import re
import stat
import sys

PLAN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN_ROOT / "scripts"))
import aea_contract as c  # noqa: E402
import aea_extract as e  # noqa: E402

# The form aea_extract.py writes: datetime.now(timezone.utc).isoformat()
INGESTED_AT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{6})?\+00:00", re.ASCII)


def read_regular(name, folder):
    """Bytes of a regular file inside the opened directory. A symlink fails to open."""
    with open(os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError(f"{name}: not a regular file")
        return f.read()


def read_tables(directory):
    """{file name: bytes}, read once. Everything after this works on these bytes only."""
    expected = {f"{name}.jsonl" for name in e.TABLES}
    folder = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if set(os.listdir(folder)) != expected:
            raise ValueError(f"files must be exactly {sorted(expected)}")
        return {name: read_regular(name, folder) for name in sorted(expected)}
    finally:
        os.close(folder)


def checked_files(directory):
    """{file name: bytes} of a directory that matches a fresh extraction. Raises ValueError otherwise."""
    directory = Path(directory)
    files = read_tables(directory)
    allowlist = c.load_json(c.ALLOWLIST_PATH)
    tables = e.build_real(allowlist, c.load_json(PLAN_ROOT / "contracts" / "curated-seed.json"))
    e.check_tables(tables, allowlist)
    if directory.name != tables["snapshot"][0]["snapshot_id"]:
        raise ValueError("directory name is not the snapshot id")
    ingested_at = json.loads(files["snapshot.jsonl"])["ingested_at"]
    if not INGESTED_AT.fullmatch(ingested_at):
        raise ValueError("ingested_at: not the UTC form written by aea_extract.py")
    e.datetime.fromisoformat(ingested_at)
    tables["snapshot"] = [row | {"ingested_at": ingested_at} for row in tables["snapshot"]]
    for name in e.TABLES:
        if files[f"{name}.jsonl"] != e.serialize(tables[name]).encode("utf-8"):
            raise ValueError(f"{name}: differs from a fresh extraction")
    return files


def payload_cell(snapshot_id, files):
    lines = [f'SNAPSHOT_ID = "{snapshot_id}"', "PAYLOAD = {}"]
    for name, data in files.items():
        packed = base64.b64encode(gzip.compress(data, 9, mtime=0)).decode("ascii")
        lines.append(f'PAYLOAD["{name}"] = ("{hashlib.sha256(data).hexdigest()}", "{packed}")')
    return "\n".join(lines) + "\n"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        files = checked_files(sys.argv[1])
    except (ValueError, OSError, KeyError, IndexError, TypeError) as error:
        print(f"rejected: {error}", file=sys.stderr)
        return 2
    files["aea_analyze.py"] = (PLAN_ROOT / "scripts" / "aea_analyze.py").read_bytes()
    print(payload_cell(Path(sys.argv[1]).name, files), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
