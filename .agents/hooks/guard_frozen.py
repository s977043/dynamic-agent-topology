#!/usr/bin/env python3
"""Ask before Antigravity tool calls that may modify EXP-001 frozen files.

Covers file-editing tools by exact path and frozen directory matching and run_command by the same
write-command heuristic used in .claude/hooks/guard_frozen_bash.py.
CI validate_experiment_freeze.py remains the authoritative guard.
Any internal error fails open so the hook never blocks or tracebacks.
Known gap: shell paths relative to a changed directory (`cd dir && ...`) are not resolved.
"""
import json
from pathlib import Path
import re
import shlex
import sys


MANIFEST = "experiments/EXP-001-t0-vs-t1/pilot/freeze.yaml"
# Same directories as the "Edit(/.../**)" ask rules in .claude/settings.json.
FROZEN_DIRS = (
    "experiments/EXP-001-t0-vs-t1/pilot/prompts/",
    "experiments/EXP-001-t0-vs-t1/scenarios/",
    "fixtures/exp-001/",
)
FILE_EDIT_TOOLS = frozenset({
    "edit_file",
    "write_file",
    "replace_file_content",
    "multi_replace_file_content",
    "write_to_file",
})
REDIRECT_TARGET = re.compile(r">>?\s*([^\s;&|]+)")
WRITE_PATTERN = re.compile(
    r"(\btee\b|\bsed\s+-i|\bperl\s+-[a-z]*i|\bmv\b|\bcp\b|\brm\b|\btouch\b|\btruncate\b"
    r"|\bgit\s+(checkout|restore|apply|am|mv|rm)\b|\bpatch\b|\bwrite_text\b|\bopen\(.*['\"][wa])"
)


def resolve_root(event):
    candidates = []
    cwd = event.get("cwd")
    if isinstance(cwd, str) and cwd:
        candidates.append(Path(cwd))
    workspace_paths = event.get("workspacePaths")
    if isinstance(workspace_paths, list):
        for entry in workspace_paths:
            if isinstance(entry, str) and entry:
                candidates.append(Path(entry))
    candidates.append(Path(__file__).resolve().parents[2])
    for candidate in candidates:
        if (candidate / MANIFEST).exists():
            return candidate.resolve()
    return None


def guarded_paths(root):
    manifest = root / MANIFEST
    paths = re.findall(r"^\s*-\s*path:\s*(\S+)\s*$", manifest.read_text(encoding="utf-8"), re.M)
    return [MANIFEST, *paths]


def normalize_path(raw, root):
    if not isinstance(raw, str) or not raw:
        return None
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        return candidate.resolve().relative_to(root).as_posix()
    except ValueError:
        return None


def write_operands(command, root):
    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()
    root_prefix = root.as_posix().rstrip("/") + "/"
    for token in tokens:
        token = token.strip("\"'")
        if not token:
            continue
        if token.startswith(root_prefix):
            token = token[len(root_prefix):]
        while token.startswith("./"):
            token = token[2:]
        yield token.rstrip("/") or "."


def names_guarded(operand, path):
    return operand == "." or path == operand or path.startswith(operand + "/")


def check_file_edit(args, root, guarded):
    raw_path = args.get("Path") or args.get("TargetFile") or ""
    rel = normalize_path(raw_path, root)
    if rel and (rel in guarded or rel.startswith(FROZEN_DIRS)):
        return [rel]
    return []


def check_run_command(args, root, guarded):
    command = args.get("CommandLine") or ""
    if not isinstance(command, str) or not command:
        return []
    targets = [target.strip("\"'") for target in REDIRECT_TARGET.findall(command)]
    hits = [p for p in guarded if any(t.endswith(p) for t in targets)]
    if WRITE_PATTERN.search(command):
        operands = list(write_operands(command, root))
        hits += [
            p for p in guarded
            if p not in hits and (p in command or any(names_guarded(o, p) for o in operands))
        ]
    return hits


def check(event):
    if not isinstance(event, dict):
        return None
    tool_call = event.get("toolCall")
    if not isinstance(tool_call, dict):
        return None
    tool_name = tool_call.get("name")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        return None
    root = resolve_root(event)
    if root is None:
        return None
    guarded = guarded_paths(root)
    if tool_name in FILE_EDIT_TOOLS:
        return check_file_edit(args, root, guarded)
    if tool_name == "run_command":
        return check_run_command(args, root, guarded)
    return None


def main():
    try:
        hits = check(json.load(sys.stdin))
    except Exception:
        return 0
    if not hits:
        return 0
    json.dump(
        {
            "decision": "force_ask",
            "reason": "Tool call may modify EXP-001 frozen files: " + ", ".join(hits),
        },
        sys.stdout,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
