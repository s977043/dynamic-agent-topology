#!/usr/bin/env python3
"""Detect drift between agent guidance files and the repository."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import sys

import yaml


GUIDANCE_FILES = ("AGENTS.md", "CLAUDE.md")
FREEZE_MANIFEST = "experiments/EXP-001-t0-vs-t1/pilot/freeze.yaml"
EXPERIMENT_DIR = "experiments/EXP-001-t0-vs-t1"
CLAUDE_SETTINGS = ".claude/settings.json"
ANTIGRAVITY_HOOKS = ".agents/hooks.json"
GROUPED_HOOK_EVENTS = ("PreToolUse", "PostToolUse")
FLAT_HOOK_EVENTS = ("SessionStart", "PreInvocation", "PostInvocation", "Stop")
PATH_TOKEN = re.compile(r"`([A-Za-z0-9_.\-/]+)`")
GUARDED_TOOLS = ("Edit",)
SKIPPED_DIRS = {".git", ".venv", "__pycache__"}


def referenced_paths(text):
    for token in PATH_TOKEN.findall(text):
        if "/" in token or re.search(r"\.(md|py|ya?ml|json|toml)$", token):
            yield token


def path_exists(root, token):
    if "/" not in token:
        return any(".git" not in p.parts for p in root.rglob(token))
    return (root / token).exists() or (root / EXPERIMENT_DIR / token).exists()


def guarded_paths(root):
    """Frozen files plus the manifest itself, whose edits are freeze revisions."""
    manifest = yaml.safe_load((root / FREEZE_MANIFEST).read_text(encoding="utf-8"))
    files = manifest["spec"]["files"] if "spec" in manifest else manifest["files"]
    return sorted({FREEZE_MANIFEST, *(f["path"] if isinstance(f, dict) else f for f in files)})


def pattern_regex(pattern):
    """Gitignore-style match: `*` and `?` stay within one segment, `**` crosses directories."""
    out = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def repo_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIPPED_DIRS]
        for name in filenames:
            yield (Path(dirpath) / name).relative_to(root).as_posix()


def ask_patterns(root, tool):
    settings = json.loads((root / CLAUDE_SETTINGS).read_text(encoding="utf-8"))
    prefix = f"{tool}(/"
    return [
        rule[len(prefix):-1]
        for rule in settings.get("permissions", {}).get("ask", [])
        if rule.startswith(prefix) and rule.endswith(")")
    ]


def iter_antigravity_hook_commands(config):
    for hook_name, spec in config.items():
        if not isinstance(spec, dict):
            yield hook_name, None
            continue
        for event in GROUPED_HOOK_EVENTS:
            for group in spec.get(event, []) or []:
                if not isinstance(group, dict):
                    continue
                for handler in group.get("hooks", []) or []:
                    if isinstance(handler, dict) and isinstance(handler.get("command"), str):
                        yield hook_name, handler["command"]
        for event in FLAT_HOOK_EVENTS:
            for handler in spec.get(event, []) or []:
                if isinstance(handler, dict) and isinstance(handler.get("command"), str):
                    yield hook_name, handler["command"]


def validate_antigravity_hooks(root):
    errors = []
    hooks_path = root / ANTIGRAVITY_HOOKS
    if not hooks_path.exists():
        return [f"{ANTIGRAVITY_HOOKS}: missing Antigravity hooks configuration"]
    try:
        config = json.loads(hooks_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{ANTIGRAVITY_HOOKS}: invalid JSON: {exc}"]
    if not isinstance(config, dict):
        return [f"{ANTIGRAVITY_HOOKS}: top-level JSON value must be an object"]
    hooks_dir = hooks_path.parent
    for hook_name, command in iter_antigravity_hook_commands(config):
        if command is None:
            errors.append(f"{ANTIGRAVITY_HOOKS}: hook {hook_name!r} must be an object")
            continue
        try:
            tokens = shlex.split(command)
        except ValueError as exc:
            errors.append(f"{ANTIGRAVITY_HOOKS}: hook {hook_name!r} has unparseable command: {exc}")
            continue
        for token in tokens:
            if token.startswith("-"):
                continue
            if "/" in token or re.search(r"\.(py|sh)$", token):
                target = Path(token) if Path(token).is_absolute() else hooks_dir / token
                if not target.exists():
                    errors.append(f"{ANTIGRAVITY_HOOKS}: hook {hook_name!r} references missing script: {token}")
    return errors


def validate(root):
    errors = []
    for name in GUIDANCE_FILES:
        path = root / name
        if not path.exists():
            continue
        for token in sorted(set(referenced_paths(path.read_text(encoding="utf-8")))):
            if not path_exists(root, token):
                errors.append(f"{name}: referenced path does not exist: {token}")

    frozen = guarded_paths(root)
    files = sorted(repo_files(root))
    for tool in GUARDED_TOOLS:
        patterns = ask_patterns(root, tool)
        regexes = {p: pattern_regex(p) for p in patterns}
        for frozen_path in frozen:
            if not any(r.match(frozen_path) for r in regexes.values()):
                errors.append(f"{CLAUDE_SETTINGS}: frozen file has no {tool} ask rule: {frozen_path}")
        for pattern, regex in regexes.items():
            matched = [p for p in frozen if regex.match(p)]
            if not matched:
                errors.append(f"{CLAUDE_SETTINGS}: {tool} ask rule matches no frozen file: {pattern}")
            unfrozen = [f for f in files if regex.match(f) and f not in frozen]
            for extra in unfrozen:
                errors.append(f"{CLAUDE_SETTINGS}: {tool} ask rule {pattern} also covers non-frozen file: {extra}")
    errors.extend(validate_antigravity_hooks(root))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    args = parser.parse_args()
    errors = validate(Path(args.root).resolve())
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        return 1
    print("Agent guidance is consistent with the repository.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
