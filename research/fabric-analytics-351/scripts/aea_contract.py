"""Local contract helpers for the Agent Engineering Analytics plan (#351, PR-A).

Standard library only, plus PyYAML already pinned in requirements-ci.txt. Read-only: nothing here writes
under experiments/. This is a design-time prototype used by tests; PR-B owns the real extractor.
"""
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
import hashlib
import json
import math
import re
import subprocess

PLAN_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PLAN_ROOT.parents[1]
PINNED_COMMIT = "d7586e399583fa822c7ba061731bc7715f0ef4b7"
REL_TOL = 1e-9
ABS_TOL = 1e-9
ALLOWLIST_PATH = PLAN_ROOT / "contracts" / "public-field-allowlist.json"


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- paths


def path_matches(glob, path):
    """Segment-wise glob: `*` never crosses `/`."""
    g, p = glob.split("/"), path.split("/")
    return len(g) == len(p) and all(fnmatchcase(b, a) for a, b in zip(g, p))


def classify_path(path, allowlist):
    """Return (class, detail). Fail-closed: anything not explicitly allowed is denied."""
    if not isinstance(path, str) or not path:
        return "DENY_INVALID_PATH", "empty"
    pure = PurePosixPath(path)
    if path.startswith("/") or "\\" in path or ".." in pure.parts or "." in pure.parts or path != str(pure):
        return "DENY_INVALID_PATH", "absolute, parent, backslash or non-normalized path"
    deny = allowlist["denyAlways"]
    base = pure.name
    for pattern in deny["basenameGlobs"]:
        if fnmatchcase(base, pattern):
            return "DENY_ALWAYS", f"basename {pattern}"
    for segment in pure.parts[:-1]:
        for pattern in deny["pathSegmentGlobs"]:
            if fnmatchcase(segment, pattern):
                return "DENY_ALWAYS", f"segment {pattern}"
    matches = [s for s in allowlist["sources"] if path_matches(s["pathGlob"], path)]
    if len(matches) > 1:
        return "DENY_AMBIGUOUS", ",".join(s["id"] for s in matches)
    if matches:
        source = matches[0]
        return ("CURATED_REF" if source["mode"] == "reference-only" else "ALLOW_FIELDS"), source["id"]
    if path in allowlist["curatedOnlyReferences"]:
        return "CURATED_REF", "curatedOnlyReferences"
    return "DENY_UNCLASSIFIED", "no allowlist entry"


# ---------------------------------------------------------------- records


def flatten(obj, prefix=""):
    """Yield (dotted_path, leaf). List items use `[]`. Empty containers are leaves (and fail type checks)."""
    if isinstance(obj, dict) and obj:
        for key, value in obj.items():
            yield from flatten(value, f"{prefix}.{key}" if prefix else str(key))
    elif isinstance(obj, list) and obj:
        for item in obj:
            yield from flatten(item, f"{prefix}[]")
    else:
        yield prefix, obj


def _type_ok(spec_type, value):
    if spec_type == "string":
        return isinstance(value, str)
    if spec_type == "boolean":
        return isinstance(value, bool)
    if spec_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if spec_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    return False


def check_record(source_id, record, allowlist):
    """Return a list of (code, field) violations. Empty list means the record may be extracted."""
    return check_leaves(source_id, list(flatten(record)), allowlist)


def check_leaves(source_id, leaves, allowlist):
    """Same as check_record for an already flattened [(dotted_path, value)] list."""
    source = next(s for s in allowlist["sources"] if s["id"] == source_id)
    fields = source["fields"]
    denied = source.get("explicitlyDeniedFields", {})
    value_patterns = [re.compile(p) for key, p in allowlist["denyAlways"]["valuePatterns"].items() if key != "comment"]
    violations, seen = [], set()
    for path, value in leaves:
        seen.add(path)
        spec = fields.get(path)
        if path in denied or any(path == d or path.startswith(d + ".") or path.startswith(d + "[") for d in denied):
            violations.append(("DENIED_FIELD", path))
            continue
        if spec is None:
            violations.append(("UNKNOWN_FIELD", path))
            continue
        if value is None:
            if not spec.get("nullable"):
                violations.append(("NULL_NOT_ALLOWED", path))
            continue
        if not _type_ok(spec["type"], value):
            violations.append(("TYPE", path))
            continue
        if "const" in spec and value != spec["const"]:
            violations.append(("CONST", path))
        if "enum" in spec and value not in spec["enum"]:
            violations.append(("ENUM", path))
        if "minimum" in spec and value < spec["minimum"]:
            violations.append(("RANGE", path))
        if "maximum" in spec and value > spec["maximum"]:
            violations.append(("RANGE", path))
        if isinstance(value, str):
            if "pattern" in spec and not re.search(spec["pattern"], value):
                violations.append(("PATTERN", path))
            if any(p.search(value) for p in value_patterns):
                violations.append(("DENY_VALUE_PATTERN", path))
    for path, spec in fields.items():
        if path not in seen and not spec.get("optional"):
            violations.append(("MISSING_REQUIRED", path))
    return violations


# ---------------------------------------------------------------- value states


def value_state(record, path, condition=None):
    """observed | not_applicable | not_measured | missing. Never maps missing or null to 0."""
    node, parts = record, path.split(".")
    for part in parts[:-1]:
        node = node.get(part) if isinstance(node, dict) else None
        if node is None:
            return "missing"
    if not isinstance(node, dict) or parts[-1] not in node:
        return "missing"
    value = node[parts[-1]]
    if value is not None:
        return "observed"
    if path == "evidence.verifierFalseAccept" and condition == "T0":
        return "not_applicable"
    return "not_measured"


# ---------------------------------------------------------------- numeric comparison


def values_match(a, b, rel_tol=REL_TOL, abs_tol=ABS_TOL):
    """Return (ok, reason). Types are strict; integers exact; floats with isclose; NaN/inf never match."""
    if a is None or b is None:
        return (a is None and b is None), "null mismatch" if (a is None) != (b is None) else ""
    if isinstance(a, bool) or isinstance(b, bool):
        return (type(a) is type(b) and a == b), "bool mismatch"
    if isinstance(a, int) and isinstance(b, int):
        return a == b, "integer mismatch (exact)"
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if isinstance(a, int) != isinstance(b, int):
            return False, "int/float type mismatch (exact-integer field compared with float)"
        if not (math.isfinite(a) and math.isfinite(b)):
            return False, "non-finite float"
        ok = math.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)
        return ok, "" if ok else f"float outside tolerance: {a!r} vs {b!r}"
    if isinstance(a, str) and isinstance(b, str):
        return a == b, "string mismatch"
    return False, f"type mismatch {type(a).__name__} vs {type(b).__name__}"


def diff_trees(canonical, derived, path=""):
    """Structural diff with the tolerance rules above. Key sets must be identical."""
    out = []
    if isinstance(canonical, dict) and isinstance(derived, dict):
        for key in sorted(set(canonical) | set(derived)):
            sub = f"{path}.{key}" if path else key
            if key not in canonical:
                out.append(f"{sub}: only in derived")
            elif key not in derived:
                out.append(f"{sub}: only in canonical")
            else:
                out.extend(diff_trees(canonical[key], derived[key], sub))
    elif isinstance(canonical, list) and isinstance(derived, list):
        if len(canonical) != len(derived):
            out.append(f"{path}: length {len(canonical)} vs {len(derived)}")
        else:
            for i, (x, y) in enumerate(zip(canonical, derived)):
                out.extend(diff_trees(x, y, f"{path}[{i}]"))
    else:
        ok, reason = values_match(canonical, derived)
        if not ok:
            out.append(f"{path}: {reason}")
    return out


# ---------------------------------------------------------------- reference aggregation (test harness only)


def aggregate_by_condition(evaluations):
    """Independent re-implementation of scripts/summarize_experiment.py semantics (sum/len, not fmean)."""
    def mean(values):
        return sum(values) / len(values) if values else None

    out = {}
    for condition in sorted({e["metadata"]["condition"] for e in evaluations}):
        runs = [e for e in evaluations if e["metadata"]["condition"] == condition]
        tokens = [r["efficiency"]["inputTokens"] + r["efficiency"]["outputTokens"]
                  for r in runs if "inputTokens" in r["efficiency"] and "outputTokens" in r["efficiency"]]
        accept = [r["evidence"].get("verifierFalseAccept") for r in runs if r["evidence"].get("verifierFalseAccept") is not None]
        adherence = [r["collaboration"]["topologyAdherence"] for r in runs if r["collaboration"]["topologyAdherence"] is not None]
        out[condition] = {
            "runs": len(runs),
            "taskSuccessRate": mean([1 if r["outcome"]["taskSuccess"] else 0 for r in runs]),
            "regressionRate": mean([1 if r["outcome"]["regressionDetected"] else 0 for r in runs]),
            "meanHumanInterventions": mean([r["collaboration"]["humanInterventions"] for r in runs]),
            "meanTopologyAdherence": mean(adherence),
            "meanEvidenceCompleteness": mean([r["evidence"]["completeness"] for r in runs]),
            "meanTotalTokens": mean(tokens),
            "meanWallClockMs": mean([r["efficiency"]["wallClockMs"] for r in runs]),
            "verifierFalseAcceptRate": mean([1 if v else 0 for v in accept]) if accept else None,
        }
    return out


# ---------------------------------------------------------------- AEA-level screening of paired blocks

REASON_CODES = [
    ("duplicate conditions", "DUPLICATE_CONDITION"),
    ("expected", "MISSING_OR_UNEXPECTED_CONDITION"),
    ("mixes runtimes", "CONTROL_MISMATCH_RUNTIME"),
    ("mixes models", "CONTROL_MISMATCH_MODEL"),
    ("mixes effort levels", "CONTROL_MISMATCH_EFFORT"),
    ("requires effort values", "CONTROL_MISSING_EFFORT"),
]


def map_problem(message):
    """Map a canonical block problem to a stable reason code. Unmapped text is rejected, not ignored."""
    for needle, code in REASON_CODES:
        if needle in message:
            return code
    return "UNMAPPED_PROBLEM"


def screen_blocks(canonical_result, evaluations, environment_registry):
    """Per block comparability. The canonical script cannot know which environments are legitimate; AEA adds that."""
    registry = {tuple(item) for item in environment_registry}
    by_block = {}
    for e in evaluations:
        by_block.setdefault(e["metadata"]["blockId"], []).append(e)
    verdicts = {}
    for block in canonical_result["pairedBlocks"]:
        verdicts[block["blockId"]] = {"comparable": True, "reasons": []}
    for block in canonical_result["invalidBlocks"]:
        verdicts[block["blockId"]] = {"comparable": False, "reasons": sorted({map_problem(r) for r in block["reasons"]})}
    for block in canonical_result["excludedBlocks"]:
        verdicts[block["blockId"]] = {"comparable": False, "reasons": ["EXCLUDED_BY_SCOPE"]}
    for block_id, runs in by_block.items():
        for run in runs:
            ctx = run["executionContext"]
            if (ctx["runtime"], ctx["model"], ctx.get("effort")) not in registry:
                verdicts[block_id]["comparable"] = False
                if "UNKNOWN_ENVIRONMENT" not in verdicts[block_id]["reasons"]:
                    verdicts[block_id]["reasons"].append("UNKNOWN_ENVIRONMENT")
    for verdict in verdicts.values():
        verdict["reasons"] = sorted(verdict["reasons"])
    return verdicts


# ---------------------------------------------------------------- git helpers and digest


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def git(*args):
    return subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True, text=True, check=True).stdout


def commit_available(commit=PINNED_COMMIT):
    return subprocess.run(["git", "-C", str(REPO_ROOT), "cat-file", "-e", f"{commit}^{{commit}}"],
                          capture_output=True).returncode == 0


def tree_files(commit=PINNED_COMMIT, prefix="experiments/EXP-001-t0-vs-t1"):
    """[(path, blob_sha, size)] at a commit, read-only."""
    rows = []
    for line in git("ls-tree", "-r", "-l", commit, "--", prefix).splitlines():
        meta, path = line.split("\t", 1)
        _mode, kind, sha, size = meta.split()
        if kind == "blob":
            rows.append((path, sha, int(size)))
    return rows


def stable_digest(entries, allowlist_version, transform_version):
    """entries: iterable of (path, blob_sha). Excludes time, host and order. Same inputs, same digest."""
    h = hashlib.sha256()
    h.update(f"allowlist={allowlist_version}\ntransform={transform_version}\n".encode())
    for path, sha in sorted(set(entries)):
        h.update(f"{path}\0{sha}\n".encode())
    return h.hexdigest()


def inventory_tsv(allowlist, rows):
    """Deterministic classification table. Header + one line per tracked file."""
    lines = ["path\tblob_sha\tsize\tclass\tdetail"]
    uuid = re.compile(allowlist["denyAlways"]["valuePatterns"]["uuid"])
    for path, sha, size in sorted(rows):
        cls, detail = classify_path(path, allowlist)
        shown = uuid.sub("<session-dir>", path)  # session ids stay out of committed text; blob SHA still identifies the file
        lines.append(f"{shown}\t{sha}\t{size}\t{cls}\t{detail}")
    return "\n".join(lines) + "\n"
