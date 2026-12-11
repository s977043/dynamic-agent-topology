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
import sys

PLAN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN_ROOT / "scripts"))
import aea_analyze as a  # noqa: E402
import aea_contract as c  # noqa: E402
import aea_extract as e  # noqa: E402


def checked_files(directory):
    """{file name: bytes} of a directory that matches a fresh extraction. Raises ValueError otherwise."""
    directory = Path(directory)
    expected = {f"{name}.jsonl" for name in e.TABLES}
    if any(p.is_symlink() or not p.is_file() for p in directory.iterdir()) or {p.name for p in directory.iterdir()} != expected:
        raise ValueError(f"files must be exactly {sorted(expected)}")
    allowlist = c.load_json(c.ALLOWLIST_PATH)
    tables = e.build_real(allowlist, c.load_json(PLAN_ROOT / "contracts" / "curated-seed.json"))
    e.check_tables(tables, allowlist)
    if directory.name != tables["snapshot"][0]["snapshot_id"]:
        raise ValueError("directory name is not the snapshot id")
    files = {}
    for name in e.TABLES:
        data = (directory / f"{name}.jsonl").read_bytes()
        rows = a.read_table(directory, name)
        fresh = tables[name]
        if name == "snapshot":
            fresh = [row | {"ingested_at": e.datetime.fromisoformat(rows[0]["ingested_at"]).isoformat()} for row in fresh]
        if data != e.serialize(fresh).encode("utf-8"):
            raise ValueError(f"{name}: differs from a fresh extraction")
        files[f"{name}.jsonl"] = data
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
