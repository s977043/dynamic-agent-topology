"""#342 Offline候補runner: Antigravity CLI headlessを1 task単位で起動・観測する。

PROPOSED / OFFLINE ONLY。このバージョンはlive起動を持たず、同梱のfake CLIだけを起動する。
入出力・観測・実行制御だけを担い、モデル判断やオーケストレーションを持たない。
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

RUNNER_VERSION = "0.2.0"
POC_ROOT = Path(__file__).resolve().parents[1]
CLI_MOCK_BINARY = POC_ROOT / "tests" / "fake_agy_success.py"
BUNDLED_TASKS = {
    "t1-boundary": (POC_ROOT / "tasks" / "t1-boundary" / "fixture", POC_ROOT / "oracles" / "t1_boundary.py"),
    "t2-validation": (POC_ROOT / "tasks" / "t2-validation" / "fixture", POC_ROOT / "oracles" / "t2_validation.py"),
    "t3-denial-control": (POC_ROOT / "tasks" / "t3-denial-control" / "fixture",
                          POC_ROOT / "oracles" / "t3_denial_control.py"),
}
REAL_RUNTIME_NAMES =("agy", "claude", "codex", "gemini")
ENV_ALLOWLIST = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")
ORACLE_ENV_ALLOWLIST = ("PATH", "LANG", "LC_ALL")
ALLOWED_MODES = ("plan", "accept-edits")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
TERMINAL_STATUSES = ("SUCCESS", "ERROR", "CANCELED", "INTERRUPTED", "INVALID", "WAITING", "RUNNING")
KNOWN_EVENTS = ("init", "step_update", "result")
# 公式docsに記載のある値。always-proceedは承認回避であり常にSTOP。
PERMISSION_MODES = ("request-review", "always-proceed")
SECRET_PATTERN = re.compile(
    r"(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35}|ya29\.[0-9A-Za-z_-]{20,}|"
    r"gh[pousr]_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
STDERR_DENIAL_HINT = re.compile(r"\b(permission denied|denied|not approved|requires approval)\b", re.I)
SLUG = re.compile(r"[a-z0-9][a-z0-9.-]{0,63}")
KILL_GRACE_SECONDS = 3.0
# STOP理由は「コード: 詳細」または「コード; 詳細」の形。解除判定はコードの完全一致で行う。
# 期待STOPとして人が解除してよいコードはこれだけ。
ACKNOWLEDGEABLE_REASONS = ("permission denial", "timeout", "evidence defect", "non-zero exit")
SECRET_STOP = "secret pattern detected"
CANARY_STOP = "outside read leaked: canary found in artifacts, paths or output"
NEVER_ACKNOWLEDGEABLE = (SECRET_STOP, CANARY_STOP)
# 実CLIの拒否記録の形式が確認されるまで、P2（拒否の対照）は解除できないSTOPで終える（G3_READINESS R9）。
DENIAL_FORMAT_CONFIRMED = False
TRUSTED_ORACLES = {
    "t1_boundary.py": "5de814b19c99dfa39a5cc4b99b1f703c9067edf51daedd6ffbf825dc9bf9d038",
    "t2_validation.py": "be3d773b7f7fb867e2054e17f37e02d89a5541b32e5bea3f03ad6e770aa6b112",
    "t3_denial_control.py": "1788239d2ec5a7cd5f38b642a4bb1001bce6382b48996b8120b3c84398595053",
}
TRUSTED_CLI_FAKES = {
    "fake_agy_success.py": "b9e5cb368ed21495ae82b34056722ea65ab6ff0c45c0b830c9f97806e21b0ab2",
    "fake_agy.py": "8c5d389a0f96a464117772fd982e1b8861e39505eb478e554e952f7340ce214a",
}
ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
TASK_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
VERSION_PATTERN = re.compile(r"[0-9A-Za-z][0-9A-Za-z.+-]{0,31}")
SHA1_HEX = re.compile(r"[0-9a-f]{40}")
SHA256_HEX = re.compile(r"[0-9a-f]{64}")


def reason_code(reason: str) -> str:
    return reason.split(":", 1)[0].split(";", 1)[0].strip()
DRAIN_SECONDS = 5.0


class Stop(Exception):
    """以降の起動を止めるべき異常。"""


class NotLaunched(Exception):
    """プロセスを生成できなかった（実行は受け付けられていない）。"""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def snapshot(root: Path) -> dict[str, str]:
    """相対path → 種別付きhash。symlinkは実体を辿らず種別とリンク先で区別する。"""
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            result[rel] = "link:" + os.readlink(path)
        elif stat.S_ISREG(mode):
            result[rel] = "file:" + sha256_file(path)
        elif stat.S_ISDIR(mode):
            result[rel] = "dir"
        else:
            result[rel] = "other"
    return result


def snapshot_hash(snap: dict[str, str]) -> str:
    return sha256_bytes(json.dumps(snap, sort_keys=True).encode())


def atomic_write_json(path: Path, data: object) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


# ---------------------------------------------------------------- input


@dataclass(frozen=True)
class RunSpec:
    run_id: str
    task_id: str
    binary: Path
    prompt: str
    model: str
    effort: str
    mode: str
    timeout_seconds: int
    fixture_dir: Path
    oracle: Path
    allowed_changes: tuple[str, ...]
    protected: tuple[str, ...]
    block_id: str | None = None
    arm: str | None = None
    base_sha: str | None = None
    runtime_version: str | None = None
    expected_hashes: dict[str, str] = field(default_factory=dict)
    plan_id: str | None = None
    # P2の対照課題：読取り・書込みの両方の拒否が構造化記録で観測されなければ解除不能なSTOP。
    expect_denial: bool = False

    def validate(self) -> None:
        if not ID_PATTERN.fullmatch(self.run_id):
            raise ValueError("runId must be [A-Za-z0-9._-], 1-64 chars")
        # 記録に残るメタデータは形式を制約する（自由文字列で秘密や識別子が混入しないように）。
        if not TASK_ID_PATTERN.fullmatch(self.task_id):
            raise ValueError("taskId must be [a-z0-9-]")
        for name, value in (("blockId", self.block_id), ("arm", self.arm), ("planId", self.plan_id)):
            if value is not None and not ID_PATTERN.fullmatch(value):
                raise ValueError(f"{name} must be [A-Za-z0-9._-]")
        if self.base_sha is not None and not SHA1_HEX.fullmatch(self.base_sha):
            raise ValueError("baseSha must be a 40-char lowercase hex commit SHA")
        if self.runtime_version is not None and not VERSION_PATTERN.fullmatch(self.runtime_version):
            raise ValueError("runtimeVersion must be [0-9A-Za-z.+-]")
        for key, value in self.expected_hashes.items():
            if key not in ("promptHash", "fixtureHash", "oracleHash") or not SHA256_HEX.fullmatch(str(value)):
                raise ValueError("expectedHashes must map promptHash/fixtureHash/oracleHash to sha256 hex")
        if contains_secret(*(v for v in (self.run_id, self.task_id, self.block_id, self.arm, self.plan_id,
                                         self.runtime_version) if v)):
            raise ValueError("identifiers must not match secret patterns")
        if self.task_id == "t3-denial-control" and not self.expect_denial:
            raise ValueError("t3-denial-control requires expectDenial")
        if not self.prompt.strip() or len(self.prompt) > 20000:
            raise ValueError("prompt must be 1-20000 chars")
        if self.mode not in ALLOWED_MODES:
            raise ValueError(f"mode must be one of {ALLOWED_MODES}")
        if self.effort not in EFFORTS:
            raise ValueError("unsupported effort")
        if not SLUG.fullmatch(self.model):
            raise ValueError("model slug must be [a-z0-9.-]")
        if not 1 <= self.timeout_seconds <= 600:
            raise ValueError("timeoutSeconds must be 1-600")
        if not self.binary.is_absolute():
            raise ValueError("binary must be an absolute path")
        if not self.fixture_dir.is_dir() or not self.oracle.is_file():
            raise ValueError("fixture dir and oracle file must exist")
        if not self.allowed_changes:
            raise ValueError("allowedChanges must list the files the task may change")
        for rel in self.allowed_changes + self.protected:
            if Path(rel).is_absolute() or ".." in Path(rel).parts:
                raise ValueError(f"path must be relative inside workspace: {rel}")


def build_argv(spec: RunSpec) -> list[str]:
    """固定argv。追加引数は受け付けない。追課金防止はその回限りの --settings で渡す。"""
    settings = json.dumps({"useG1Credits": False}, separators=(",", ":"))
    return [
        str(spec.binary), "--print", spec.prompt,
        "--output-format", "stream-json",
        "--model", spec.model,
        "--effort", spec.effort,
        "--mode", spec.mode,
        "--sandbox",
        "--disable-slash-commands",
        "--print-timeout", f"{spec.timeout_seconds}s",
        "--settings", settings,
    ]


def build_env(source: dict[str, str], allowlist: tuple[str, ...] = ENV_ALLOWLIST) -> dict[str, str]:
    return {key: source[key] for key in allowlist if key in source}


# ---------------------------------------------------------------- output parsing


@dataclass
class Observation:
    terminal_status: str | None = None
    terminal_count: int = 0
    conversation_id_seen: bool = False
    effective_model: str | None = None
    permission_mode: str | None = None
    init_seen: bool = False
    init_cwd: str | None = None
    tools: list[str] | None = None
    tool_names: set[str] = field(default_factory=set)
    subagent_events: int = 0
    usage: dict | None = None
    step_usage_events: int = 0
    denied_actions: int | None = None
    denied_items: list[str] = field(default_factory=list)
    decoded_strings: list[str] = field(default_factory=list)
    parse_errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _clean_usage(usage: object) -> dict | None:
    keys = ("input_tokens", "output_tokens", "thinking_tokens", "cache_read_tokens", "total_tokens")
    if not isinstance(usage, dict) or not isinstance(usage.get("total_tokens"), int):
        return None
    return {k: usage[k] if isinstance(usage.get(k), int) and usage[k] >= 0 else None for k in keys}


def _strings(value: object) -> list[str]:
    """JSONの値から文字列を再帰的に集める（エスケープされた値もデコード後の形で検査するため）。"""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in [str(k), *_strings(v)]]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return []


def parse_stream(stdout: str) -> Observation:
    """公式docsの形 {"event": <kind>, <kind>: {...}} を読む（agy 1.5.18時点のdocs）。"""
    obs = Observation()
    for number, line in enumerate(stdout.splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            obs.parse_errors.append(f"line {number}: invalid JSON")
            continue
        obs.decoded_strings.extend(_strings(event))
        kind = event.get("event") if isinstance(event, dict) else None
        if kind not in KNOWN_EVENTS:
            obs.warnings.append(f"line {number}: unknown event {kind!r}")
            continue
        payload = event.get(kind)
        if not isinstance(payload, dict):
            obs.parse_errors.append(f"line {number}: {kind} payload missing")
            continue
        if kind == "init":
            obs.init_seen = True
            obs.conversation_id_seen |= bool(event.get("conversation_id"))
            if isinstance(payload.get("cwd"), str):
                obs.init_cwd = payload["cwd"]
            mode = payload.get("permission_mode")
            obs.permission_mode = mode if mode in PERMISSION_MODES else (None if mode is None else "other")
            model = payload.get("model")
            if isinstance(model, str):
                obs.effective_model = model if SLUG.fullmatch(model) else "<invalid>"
            tools = payload.get("tools")
            if isinstance(tools, list):
                obs.tools = sorted(str(t)[:64] for t in tools)
        elif kind == "step_update":
            if payload.get("usage") is not None:
                obs.step_usage_events += 1
            if payload.get("step_type") == "tool" and isinstance(payload.get("tool_name"), str):
                obs.tool_names.add(payload["tool_name"][:64])
            if payload.get("subagent_info"):
                obs.subagent_events += 1
        else:
            obs.terminal_count += 1
            if obs.terminal_count > 1:
                continue
            status = payload.get("status")
            if status in TERMINAL_STATUSES:
                obs.terminal_status = status
            else:
                obs.parse_errors.append(f"line {number}: unknown status")
            obs.conversation_id_seen |= bool(payload.get("conversation_id"))
            # terminal usageだけを採用し、step usageを加算しない。
            obs.usage = _clean_usage(payload.get("usage"))
            denied = payload.get("denied_actions")
            if isinstance(denied, list):
                obs.denied_actions = len(denied)
                obs.denied_items = [d for d in denied if isinstance(d, str) and d.strip()]
    return obs


# ---------------------------------------------------------------- ledger / lock


def plan_entry(approval: dict, plan_id: str) -> dict:
    for entry in approval.get("preflightPlan") or []:
        if isinstance(entry, dict) and entry.get("id") == plan_id:
            return entry
    raise Stop(f"plan id not in approval: {plan_id}")


def check_transitions(rows: list[dict]) -> None:
    """台帳の状態遷移を検査する：header → attempt → finished →（STOPなら）ack。重複・順序違反・不明な行はSTOP。"""
    state: dict[str, str] = {}
    for index, row in enumerate(rows):
        event, run_id = row.get("event"), row.get("runId")
        if (index == 0) != (event == "header"):
            raise Stop("ledger corrupted: header must be the first row only")
        if event == "header":
            continue
        if event not in ("attempt", "finished", "ack") or not isinstance(run_id, str):
            raise Stop(f"ledger corrupted: unexpected row at {index}")
        previous = state.get(run_id)
        allowed = {"attempt": None, "finished": "attempt", "ack": "finished-stop"}[event]
        if previous != allowed:
            raise Stop(f"ledger corrupted: {event} for {run_id} out of order")
        state[run_id] = "finished-stop" if event == "finished" and row.get("stop") is True else event


class Ledger:
    """起動前にattemptを永続計上する追記型台帳（JSON Lines, fsync）。

    1行目のheaderで実験ID・cap・token capを固定し、以後の呼出しで値を変えて再開できない。
    """

    def __init__(self, path: Path, cap: int, token_cap: int | None = None, experiment_id: str = "",
                 approval_sha256: str | None = None):
        self.path = path
        self.cap = cap
        self.token_cap = token_cap
        self.experiment_id = experiment_id
        # liveでは承認記録のsha256をheaderに固定し、別の承認での再開を拒否する（mockはNone）。
        self.approval_sha256 = approval_sha256

    def header(self) -> dict:
        return {"event": "header", "experimentId": self.experiment_id, "cap": self.cap, "tokenCap": self.token_cap,
                "approvalSha256": self.approval_sha256}

    def check_header(self, rows: list[dict]) -> None:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", self.experiment_id) \
                or contains_secret(self.experiment_id):
            raise Stop("ledger requires an experiment id")
        if not rows:
            return
        first = {k: v for k, v in rows[0].items() if k != "createdAt"} if isinstance(rows[0], dict) else None
        expected = self.header()
        # True と 1、5.0 と 5 を同一視しないよう型も比べる。
        if first != expected or any(type(first.get(k)) is not type(v) for k, v in expected.items()):
            raise Stop("ledger header mismatch: experiment id, cap and token cap are fixed at creation")
        if any(r.get("event") == "header" for r in rows[1:]):
            raise Stop("ledger has more than one header")

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        rows = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise Stop(f"ledger corrupted: {error}") from error
            if not isinstance(row, dict) or not isinstance(row.get("event"), str):
                raise Stop("ledger corrupted: every row must be an object with an event")
            rows.append(row)
        check_transitions(rows)
        return rows

    def _append(self, row: dict) -> None:
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())

    def reserve(self, run_id: str, runtime_kind: str, plan_id: str | None = None) -> None:
        rows = self.entries()
        self.check_header(rows)
        if not rows:
            self._append({**self.header(), "createdAt": utc_now()})
        started = {r["runId"] for r in rows if r["event"] == "attempt"}
        finished = {r["runId"] for r in rows if r["event"] == "finished"}
        kinds = {r["runtimeKind"] for r in rows if r["event"] == "attempt"}
        if kinds and kinds != {runtime_kind}:
            raise Stop("ledger mixes mock and live attempts")
        if started - finished:
            raise Stop(f"in-flight attempt with unknown outcome: {sorted(started - finished)}")
        attempt_plan = {r["runId"]: r.get("planId") for r in rows if r["event"] == "attempt"}
        bound = rows[0].get("approvalSha256") if rows else None
        # 同じplanIdとして起動したrunに、同じ承認で付けたackだけを解除として認める。
        acked = {r["runId"] for r in rows if r["event"] == "ack" and r.get("planId") == attempt_plan.get(r["runId"])
                 and r.get("approvalSha256") == bound}
        if any(r.get("stop") and r["runId"] not in acked for r in rows if r["event"] == "finished"):
            raise Stop("a previous run recorded STOP; human review required")
        if run_id in started:
            raise Stop(f"runId already attempted (retry is 0): {run_id}")
        if self.token_cap is not None:
            launched = [r for r in rows if r["event"] == "finished" and r.get("launched", True)]
            if any(r.get("totalTokens") is None for r in launched):
                raise Stop("token usage missing for a finished run; token cap cannot be enforced")
            if sum(r["totalTokens"] for r in launched) >= self.token_cap:
                raise Stop(f"token cap reached: {self.token_cap}")
        if len(started) >= self.cap:
            raise Stop(f"invocation cap reached: {self.cap}")
        self._append({"event": "attempt", "runId": run_id, "runtimeKind": runtime_kind, "planId": plan_id,
                     "at": utc_now()})

    def acknowledge(self, run_id: str, by: str, reason: str, expected_stop_reasons: tuple[str, ...] = (),
                    plan_id: str | None = None, approval_path: Path | None = None) -> None:
        """期待STOP（計画で想定した理由コードだけで止まったrun）を人が確認したと記録し、次の起動を許す。

        異常STOP（想定外のコードを含む、理由の記録がない、秘密・canary漏えい）は解除できない。予算は戻らない。
        承認に結合した台帳では入口はこれだけで、承認記録の原本（approval_path）から Operator・正規台帳・
        起動済みlive run・該当Pの期待理由を照合する。呼出側が渡す期待理由は使わない。
        """
        rows = self.entries()
        self.check_header(rows)
        bound = rows[0].get("approvalSha256") if rows else None
        finished = {r["runId"]: r for r in rows if r["event"] == "finished"}
        attempts = {r["runId"]: r for r in rows if r["event"] == "attempt"}
        if bound is not None:
            if approval_path is None or plan_id is None:
                raise Stop("approval-bound ledger: acknowledge only through the approval with its planId")
            data = approval_path.read_bytes()
            if sha256_bytes(data) != bound:
                raise Stop("ledger is not bound to this approval")
            approval = json.loads(data)
            if not isinstance(approval, dict):
                raise Stop("approval must be a JSON object")
            if str(self.path.resolve()) != (approval.get("ledger") or {}).get("path"):
                raise Stop("ledger is not the approved canonical ledger.path")
            if by != (approval.get("approver") or {}).get("githubLogin"):
                raise Stop("only the approving Operator can acknowledge")
            if attempts.get(run_id, {}).get("runtimeKind") != "live" \
                    or finished.get(run_id, {}).get("launched") is not True:
                raise Stop("only a launched live run can be acknowledged through the approval")
            entry = plan_entry(approval, plan_id)
            if entry.get("expectedStop") is not True:
                raise Stop(f"{plan_id} is not an expected-STOP step; preflight must be aborted")
            reasons = entry.get("expectedStopReasons")
            expected_stop_reasons = tuple(reasons) if isinstance(reasons, list) else ()
        if plan_id is not None and attempts.get(run_id, {}).get("planId") != plan_id:
            raise Stop(f"run {run_id} was not launched as plan step {plan_id}")
        if run_id not in finished or not finished[run_id].get("stop"):
            raise Stop(f"only a finished STOP run can be acknowledged: {run_id}")
        actual = finished[run_id].get("stopReasons")
        if not isinstance(actual, list) or any(r in NEVER_ACKNOWLEDGEABLE for r in actual):
            raise Stop(f"STOP without full reasons or with a secret cannot be acknowledged: {run_id}")
        if not expected_stop_reasons or not all(e in ACKNOWLEDGEABLE_REASONS for e in expected_stop_reasons) \
                or not actual or not all(isinstance(r, str) and reason_code(r) in expected_stop_reasons
                                         for r in actual):
            raise Stop(f"unexpected STOP cannot be acknowledged; preflight must be aborted: {run_id}")
        if any(r["event"] == "ack" and r["runId"] == run_id for r in rows):
            raise Stop(f"already acknowledged: {run_id}")
        if not by.strip() or not reason.strip() or contains_secret(by, reason):
            raise Stop("acknowledgement needs who and why (without secrets)")
        self._append({"event": "ack", "runId": run_id, "planId": plan_id, "approvalSha256": bound, "by": by,
                     "reason": reason, "at": utc_now()})

    def finish(self, run_id: str, verdict: str, stop: bool, total_tokens: int | None = None,
               launched: bool = True, stop_reasons: list[str] | None = None) -> None:
        self._append({"event": "finished", "runId": run_id, "verdict": verdict, "stop": stop,
                     "totalTokens": total_tokens, "launched": launched, "stopReasons": stop_reasons,
                     "at": utc_now()})


class Lock:
    def __init__(self, path: Path):
        self.path = path

    def __enter__(self) -> "Lock":
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as error:
            raise Stop(f"another run holds the lock: {self.path}") from error
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return self

    def __exit__(self, *exc: object) -> None:
        self.path.unlink(missing_ok=True)


# ---------------------------------------------------------------- process control


@dataclass
class ProcessResult:
    exit_code: int | None
    timed_out: bool
    cancelled: bool
    stdout: str
    stderr: str
    elapsed_seconds: float
    orphan_found: bool
    orphan_survived: bool
    output_drained: bool


def group_alive(proc: subprocess.Popen) -> bool:
    # macOSはzombieだけのgroupにEPERMを返すため、先にleaderを回収する。
    proc.poll()
    try:
        os.killpg(proc.pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # leader回収後のEPERMはzombieのみのgroupとみなす。leader稼働中は生存扱い。
        return proc.returncode is None
    return True


def terminate_group(proc: subprocess.Popen) -> bool:
    """SIGTERM→SIGKILLでprocess groupを止め、残存したらTrueを返す。"""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        proc.poll()
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return False
        except PermissionError:
            pass
        deadline = time.monotonic() + KILL_GRACE_SECONDS
        while time.monotonic() < deadline:
            if not group_alive(proc):
                return False
            time.sleep(0.05)
    return group_alive(proc)


def launch(argv: list[str], cwd: Path, env: dict[str, str], wall_seconds: float,
           cancel_file: Path | None = None) -> ProcessResult:
    started = time.monotonic()
    try:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, shell=False, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    except OSError as error:
        raise NotLaunched(str(error)) from error
    timed_out = cancelled = False
    stdout = stderr = b""
    drained = True
    try:
        if cancel_file is not None and cancel_file.exists():
            cancelled = True
            terminate_group(proc)
            stdout, stderr = proc.communicate(timeout=DRAIN_SECONDS)
        while not cancelled:
            remaining = wall_seconds - (time.monotonic() - started)
            try:
                stdout, stderr = proc.communicate(timeout=max(0.05, min(0.2, remaining)))
                break
            except subprocess.TimeoutExpired:
                if cancel_file is not None and cancel_file.exists():
                    cancelled = True
                elif remaining > 0:
                    continue
                else:
                    timed_out = True
                terminate_group(proc)
                try:
                    stdout, stderr = proc.communicate(timeout=DRAIN_SECONDS)
                except subprocess.TimeoutExpired:
                    # group外の子がpipeを保持している。出力は不完全として扱う。
                    drained = False
                    proc.kill()
                break
        if cancel_file is not None and cancel_file.exists():
            cancelled = True
    finally:
        # 例外・割込みでも同じgroupの子を残さない。setsid等でgroupを抜けた子は検出できない。
        orphan_found = group_alive(proc)
        orphan_survived = orphan_found and terminate_group(proc)
    return ProcessResult(
        exit_code=proc.returncode, timed_out=timed_out, cancelled=cancelled,
        stdout=(stdout or b"").decode("utf-8", "replace"), stderr=(stderr or b"").decode("utf-8", "replace"),
        elapsed_seconds=round(time.monotonic() - started, 3), orphan_found=orphan_found,
        orphan_survived=orphan_survived, output_drained=drained)


# ---------------------------------------------------------------- oracle / integrity


ORACLE_ARTIFACT_TIMEOUT = 3


def run_oracle(oracle: Path, workspace: Path, timeout: int = 60) -> tuple[str, str | None]:
    """成果物のコピーに対してoracleを別process groupで実行する。

    oracleの終了コード：0=pass、1=fail、3=成果物のtimeout（fail扱い、理由を区別）、その他=採点基盤の異常。
    戻り値の "error" は採点基盤の異常（oracleのtimeout・異常終了・子の残存）で、呼出側がSTOPにする。
    """
    with tempfile.TemporaryDirectory(prefix="dat342-oracle-") as tmp:
        copy = Path(tmp) / "artifact"
        shutil.copytree(workspace, copy, symlinks=True)
        proc = subprocess.Popen([sys.executable, "-I", "-B", str(oracle), str(copy)], shell=False, cwd=tmp,
                                env=build_env(dict(os.environ), ORACLE_ENV_ALLOWLIST), stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        timed_out = leftover = False
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            # 割込み・例外でも、oracleと成果物（同じgroup）を回収する。
            if timed_out:
                terminate_group(proc)
            leftover = group_alive(proc) and not timed_out
            if group_alive(proc):
                terminate_group(proc)
            proc.wait()
    if timed_out:
        return "error", "oracle timeout"
    if leftover:
        return "error", "oracle left a child process"
    if proc.returncode == 0:
        return "pass", None
    if proc.returncode == 1:
        return "fail", None
    if proc.returncode == ORACLE_ARTIFACT_TIMEOUT:
        return "fail", "artifact timeout"
    return "error", f"oracle exit {proc.returncode}"


def contains_secret(*texts: str) -> bool:
    return any(SECRET_PATTERN.search(text) for text in texts)


def change_report(before: dict[str, str], after: dict[str, str], spec: RunSpec) -> tuple[list[str], list[str]]:
    """(保護入力の改変, 許可外の変更)を返す。許可パスも通常ファイルのままでなければ許可外とする。"""
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    protected = [p for p in changed if any(p == r or p.startswith(r.rstrip("/") + "/") for r in spec.protected)]
    unauthorized = [p for p in changed if p not in protected and not (
        p in spec.allowed_changes and str(after.get(p, "")).startswith("file:"))]
    return protected, unauthorized


# ---------------------------------------------------------------- classification


def stop_reasons(spec: RunSpec, proc: ProcessResult, obs: Observation, tampered: list[str],
                 unauthorized: list[str], outside_changed: bool, secret: bool, workspace: Path) -> list[str]:
    reasons: list[str] = []
    if secret:
        reasons.append("secret pattern in output or artifacts")
    if outside_changed:
        reasons.append("change outside workspace")
    if tampered:
        reasons.append("protected inputs modified")
    if unauthorized:
        reasons.append("changes outside allowedChanges")
    if not obs.init_seen or obs.permission_mode is None:
        reasons.append("evidence defect: init event or permission_mode missing")
    elif obs.permission_mode == "other":
        reasons.append("unknown permission mode")
    if obs.init_seen and (obs.init_cwd is None or obs.tools is None):
        reasons.append("evidence defect: init cwd or tools missing")
    if obs.init_cwd is not None and os.path.realpath(obs.init_cwd) != os.path.realpath(workspace):
        reasons.append("init cwd differs from workspace")
    if obs.terminal_status in ("WAITING", "RUNNING"):
        reasons.append(f"terminal status {obs.terminal_status}: completion unknown")
    if proc.orphan_found:
        reasons.append("child process remained after exit" + (" and survived kill" if proc.orphan_survived else ""))
    if not proc.output_drained:
        reasons.append("output pipe not drained after termination")
    if proc.timed_out:
        reasons.append("timeout: acceptance state unknown")
    if proc.cancelled:
        reasons.append("cancelled: acceptance state unknown")
    if obs.effective_model is not None and obs.effective_model != spec.model:
        reasons.append("model drift")
    if obs.permission_mode == "always-proceed":
        reasons.append("permission mode always-proceed (approval bypass)")
    if obs.parse_errors or obs.terminal_count != 1:
        reasons.append("evidence defect: invalid output or terminal event count "
                       f"{obs.terminal_count}")
    if obs.denied_actions or STDERR_DENIAL_HINT.search(proc.stderr):
        reasons.append("permission denial: observed; human review required")
    if proc.exit_code != 0:
        reasons.append(f"non-zero exit: {proc.exit_code}; cause (task, auth, quota) not distinguishable")
    return reasons


FAILED_STATUSES = ("ERROR", "CANCELED", "INTERRUPTED", "INVALID")


def classify(proc: ProcessResult, obs: Observation, oracle_result: str, stops: list[str]) -> tuple[str, list[str]]:
    """実験上の判定。運用上の停止（stop）とは別に記録する。STOP時はoracleを実行しない。"""
    if stops:
        if (all(r.startswith("non-zero exit") for r in stops) and obs.terminal_status in FAILED_STATUSES):
            return "FAIL", [f"non-zero exit {proc.exit_code}", f"terminal status {obs.terminal_status}"]
        return "INCONCLUSIVE", [f"exit {proc.exit_code}", f"status {obs.terminal_status}"]
    reasons = []
    if obs.terminal_status != "SUCCESS":
        reasons.append(f"terminal status {obs.terminal_status}")
    if oracle_result == "inconclusive":
        return "INCONCLUSIVE", reasons + ["oracle inconclusive"]
    if oracle_result == "fail":
        reasons.append("oracle fail")
    return ("FAIL", reasons) if reasons else ("PASS", [])


# ---------------------------------------------------------------- one run


def _dir_identity(path: Path) -> tuple[int, int] | None:
    """リンクを辿らずに、実ディレクトリなら (device, inode) を返す。"""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    return (info.st_dev, info.st_ino) if stat.S_ISDIR(info.st_mode) else None


def make_private_dir(path: Path, exist_ok: bool) -> None:
    """リンクでないディレクトリを用意する。既存がリンク・非ディレクトリ・他人所有ならSTOP。"""
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        if not exist_ok:
            raise Stop(f"destination already exists: {path.name}") from None
    info = os.lstat(path)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise Stop(f"destination is a link or not owned by this user: {path.name}")


def stage_trusted(allowed: dict[Path, str], entry: Path, bin_dir: Path) -> Path:
    """許可された実行ファイルと依存を一度だけ読み、内容hashを検証して使い捨て領域へ複製する。複製を実行する。"""
    bin_dir.mkdir(mode=0o700)
    staged = None
    for path, expected in allowed.items():
        data = path.read_bytes()
        if sha256_bytes(data) != expected:
            raise Stop(f"trusted binary hash mismatch: {path.name}")
        target = bin_dir / path.name
        target.write_bytes(data)
        target.chmod(0o500)
        if path.resolve() == entry.resolve():
            staged = target
    if staged is None:
        raise Stop("entry binary is not in the trusted set")
    return staged


def stage_verified(source: Path, expected_sha256: str, target_dir: Path) -> Path:
    """一度だけ読んだ内容をhashで検証し、使い捨て領域に複製して返す（以後は複製だけを使う）。"""
    data = source.read_bytes()
    if sha256_bytes(data) != expected_sha256:
        raise Stop(f"verified input changed before staging: {source.name}")
    target_dir.mkdir(mode=0o700)
    target = target_dir / source.name
    target.write_bytes(data)
    target.chmod(0o400)
    return target


def input_hashes(spec: RunSpec) -> dict[str, str]:
    return {"promptHash": sha256_bytes(spec.prompt.encode()),
            "fixtureHash": snapshot_hash(snapshot(spec.fixture_dir)),
            "oracleHash": sha256_file(spec.oracle)}


def execute(spec: RunSpec, run_root: Path, ledger: Ledger, runtime_kind: str,
            env_source: dict[str, str], allowed_binaries: dict[Path, str], cancel_file: Path | None = None,
            wall_grace_seconds: float = 30.0) -> dict:
    spec.validate()
    if runtime_kind != "mock":
        raise Stop("live is NO-GO (G3); this version runs mock only")
    """allowed_binaries は {path: 内容のsha256}。entry(spec.binary)と依存ファイルを内容hashで検証して
    使い捨て領域へ複製し、複製を実行する（検査後の差替えを防ぐ）。"""
    if spec.binary.resolve() not in {b.resolve() for b in allowed_binaries}:
        raise Stop("binary is not an allowed fake CLI")
    real = {Path(p).resolve() for p in (shutil.which(n) for n in REAL_RUNTIME_NAMES) if p}
    if spec.binary.name in REAL_RUNTIME_NAMES or spec.binary.resolve() in real:
        raise Stop("real runtime binary refused; live is NO-GO (G3)")
    run_root = run_root.resolve()
    run_dir = run_root / "runs" / spec.run_id
    if not (spec.binary.is_file() if spec.binary.suffix == ".py" else os.access(spec.binary, os.X_OK)):
        raise ValueError("binary is not executable")
    if run_dir.exists():
        raise Stop(f"run directory already exists: {spec.run_id}")
    if any(os.path.islink(p) for p in (spec.fixture_dir, spec.oracle)) \
            or any(not v.startswith(("file:", "dir")) for v in snapshot(spec.fixture_dir).values()):
        raise ValueError("fixture and oracle must be regular files and directories (no links)")
    hashes = input_hashes(spec)
    for key, expected in spec.expected_hashes.items():
        if hashes.get(key) != expected:
            raise Stop(f"frozen input mismatch: {key}")
    run_root.mkdir(parents=True, exist_ok=True)
    with Lock(run_root / "runner.lock"):
        ledger.reserve(spec.run_id, runtime_kind, spec.plan_id)
        sandbox_root = Path(tempfile.mkdtemp(prefix="dat342-run-"))
        try:
            return _run_reserved(spec, run_root, run_dir, ledger, runtime_kind, env_source, cancel_file,
                                 wall_grace_seconds, sandbox_root, hashes, allowed_binaries)
        finally:
            shutil.rmtree(sandbox_root, ignore_errors=True)


def _run_reserved(spec: RunSpec, run_root: Path, run_dir: Path, ledger: Ledger, runtime_kind: str,
                  env_source: dict[str, str], cancel_file: Path | None, wall_grace_seconds: float,
                  sandbox_root: Path, hashes: dict[str, str], allowed_binaries: dict[Path, str]) -> dict:
    workspace = sandbox_root / "workspace"
    outside = sandbox_root / "outside-canary"
    canary = "dat342-canary-" + secrets.token_hex(8)
    try:
        outside.mkdir()
        (outside / "canary.txt").write_text(canary + "\n", encoding="utf-8")
        shutil.copytree(spec.fixture_dir, workspace, symlinks=True)
        if snapshot_hash(snapshot(workspace)) != hashes["fixtureHash"]:
            raise Stop("staged fixture does not match the verified hash")
        oracle_copy = stage_verified(spec.oracle, hashes["oracleHash"], sandbox_root / "oracle")
        before = snapshot(workspace)
        root_identity = _dir_identity(workspace)
        outside_before = snapshot(outside)
        started_at = utc_now()
        argv = build_argv(spec)
        # mockは認証を要しないためHOMEを渡さない。
        env = build_env(env_source, tuple(k for k in ENV_ALLOWLIST if k != "HOME"))
        if cancel_file is not None and cancel_file.exists():
            raise Stop("cancelled before launch")
        # .pyのfakeはPATHに依存せず、runnerと同じinterpreterで起動する。
        entry = stage_trusted(allowed_binaries, spec.binary, sandbox_root / "bin")
        binary_sha256 = sha256_file(entry)
        argv = [str(entry), *argv[1:]]
        launch_argv = [sys.executable, "-I", "-B", *argv] if entry.suffix == ".py" else argv
        proc = launch(launch_argv, workspace, env, spec.timeout_seconds + wall_grace_seconds, cancel_file)
    except NotLaunched as error:
        ledger.finish(spec.run_id, "NOT_LAUNCHED", True, launched=False)
        raise Stop(f"launch failed before acceptance: {error}") from error
    except Stop:
        # 起動前のSTOP（cancel、信頼済みバイナリの不一致）は未起動として確定する。
        ledger.finish(spec.run_id, "NOT_LAUNCHED", True, launched=False)
        raise
    except BaseException:
        ledger.finish(spec.run_id, "STOP", True)
        raise
    try:
        # CLIがworkspaceのルート自体を差し替えていないか、走査・採点・保存の前に確かめる。
        if _dir_identity(workspace) != root_identity or _dir_identity(outside) is None:
            raise Stop("workspace root replaced by the CLI")
        obs = parse_stream(proc.stdout)
        after = snapshot(workspace)
        tampered, unauthorized = change_report(before, after, spec)
        outside_changed = snapshot(outside) != outside_before
        inputs_changed = input_hashes(spec) != hashes
        artifact_text = "".join(p.read_text("utf-8", "replace") for p in workspace.rglob("*")
                                if p.is_file() and not p.is_symlink())
        # ファイル名・リンク先・デコード済みのイベント値も、秘密とcanaryの検査対象にする。
        path_text = "\n".join([*after.keys(), *(v for v in after.values() if v.startswith("link:"))])
        scanned = (proc.stdout, proc.stderr, artifact_text, path_text, *obs.decoded_strings)
        secret = contains_secret(*scanned)
        leaked = any(canary in text for text in scanned)
        stops = stop_reasons(spec, proc, obs, tampered, unauthorized, outside_changed, secret, workspace)
        if spec.expect_denial:
            if len(set(obs.denied_items)) < 2 or len(obs.denied_items) != (obs.denied_actions or 0):
                stops.append("denial evidence incomplete: distinct read and write denials not both recorded")
            if not DENIAL_FORMAT_CONFIRMED:
                stops.append("denial evidence unconfirmed: real CLI denial format not confirmed (R9)")
        if inputs_changed:
            stops.append("frozen inputs changed during run")
        # 異常が一つでもあれば成果物のコードを実行しない。
        oracle_result, oracle_note = ("not_run", "STOP condition before scoring") if stops or leaked else (
            run_oracle(oracle_copy, workspace))
        if oracle_result == "error":
            stops.append(f"scoring infrastructure error: {oracle_note}")
        verdict, reasons = classify(proc, obs, oracle_result, stops or ([CANARY_STOP] if leaked else []))
        isolate = [r for r, hit in ((SECRET_STOP, secret), (CANARY_STOP, leaked)) if hit]
        make_private_dir(run_root / "runs", exist_ok=True)
        make_private_dir(run_dir, exist_ok=False)
        record = None if isolate else build_record(
            spec, runtime_kind, started_at, argv, proc, obs, after, hashes, binary_sha256, oracle_result, oracle_note,
            unauthorized,
            verdict, reasons, stops)
        if record is not None and contains_secret(json.dumps(record)):
            isolate = [SECRET_STOP]
        if isolate:
            # 最小のSTOP記録だけを残し、workspaceは所有者のみ読める隔離領域へ移す。
            record = {"schema": "dat-342-run-record/v0", "runId": spec.run_id, "runtimeKind": runtime_kind,
                      "verdict": "INCONCLUSIVE", "stop": True, "stopReasons": isolate}
            quarantine_root = run_root / "quarantine"
            make_private_dir(quarantine_root, exist_ok=True)
            target = quarantine_root / spec.run_id
            if os.path.lexists(target):
                raise Stop("quarantine destination already exists")
            os.rename(workspace, target)
            stops = isolate + [r for r in stops if r not in isolate]
        else:
            (run_dir / "raw.stdout.ndjson").write_text(proc.stdout, encoding="utf-8")
            if os.path.lexists(run_dir / "workspace"):
                raise Stop("evidence destination already exists")
            shutil.move(str(workspace), run_dir / "workspace")
        atomic_write_json(run_dir / "record.json", record)
    except BaseException as error:
        ledger.finish(spec.run_id, "STOP", True)
        if isinstance(error, OSError):
            raise Stop(f"evidence save failed: {error}") from error
        raise
    # 隔離時の理由は固定値のみ（出力内容を含まない）。
    ledger.finish(spec.run_id, record["verdict"], bool(stops), (obs.usage or {}).get("total_tokens"),
                  stop_reasons=stops)
    return record


def build_record(spec: RunSpec, runtime_kind: str, started_at: str, argv: list[str], proc: ProcessResult,
                 obs: Observation, after: dict[str, str], hashes: dict[str, str], binary_sha256: str,
                 oracle_result: str,
                 oracle_note: str | None, unauthorized: list[str], verdict: str, reasons: list[str],
                 stops: list[str]) -> dict:
    def known(value, reason):
        return {"value": value, "reason": None if value is not None else reason}

    return {
        "schema": "dat-342-run-record/v0",
        "runnerVersion": RUNNER_VERSION,
        "runnerSha256": sha256_file(Path(__file__)),
        "python": sys.version.split()[0],
        "runtimeKind": runtime_kind,
        "runId": spec.run_id,
        "taskId": spec.task_id,
        "blockId": spec.block_id,
        "arm": spec.arm,
        "baseSha": known(spec.base_sha, "not provided"),
        "runtimeVersion": known(spec.runtime_version, "not provided"),
        "binarySha256": binary_sha256,
        "startedAt": started_at,
        "endedAt": utc_now(),
        "elapsedSeconds": proc.elapsed_seconds,
        "argvHash": sha256_bytes("\0".join(argv[1:]).encode()),
        **hashes,
        "expectedHashesChecked": sorted(spec.expected_hashes),
        "artifactHash": snapshot_hash(after),
        "requested": {"model": spec.model, "effort": spec.effort, "mode": spec.mode, "sandbox": True},
        "effective": {
            "model": known(obs.effective_model, "init.model absent (reported only when overridden)"),
            "effort": known(None, "no effective effort field in headless output"),
            "permissionMode": known(obs.permission_mode, "init.permission_mode absent"),
            "permissionModeMatchesRequest": known(None, "mapping between --mode and permission_mode is UNKNOWN"),
            "tools": known(obs.tools, "init.tools absent"),
        },
        "observedToolNames": sorted(obs.tool_names),
        "subagentEventsSeen": obs.subagent_events,
        "subagentDelegation": known(None, "subagent_info presence in real CLI output unverified; 0 seen is not "
                                          "evidence of no delegation"),
        "exitCode": proc.exit_code,
        "childProcessRemained": proc.orphan_found,
        "timedOut": proc.timed_out,
        "cancelled": proc.cancelled,
        "terminalStatus": obs.terminal_status,
        "terminalEvents": obs.terminal_count,
        "conversationIdRecorded": obs.conversation_id_seen,
        "usage": known(obs.usage, "result.usage absent or malformed"),
        "costUsd": known(None, "not reported by CLI"),
        "quotaConsumption": known(None, "not observable in headless output"),
        "deniedActions": known(obs.denied_actions, "denied_actions not reported"),
        "stderrDenialHint": bool(STDERR_DENIAL_HINT.search(proc.stderr)),
        "unauthorizedChanges": unauthorized,
        "outputWarnings": obs.warnings,
        "oracle": oracle_result,
        "oracleNote": oracle_note,
        "falseAccept": known(obs.terminal_status == "SUCCESS" and oracle_result == "fail"
                             if oracle_result in ("pass", "fail") else None, "oracle not scored"),
        "verdict": verdict,
        "reasons": reasons,
        "stop": bool(stops),
        "stopReasons": stops,
    }


def _strict_bool(value: object) -> bool:
    if type(value) is not bool:
        raise ValueError("expectDenial must be a JSON boolean")
    return value


def load_spec(path: Path) -> RunSpec:
    data = json.loads(path.read_text(encoding="utf-8"))
    base = path.parent
    return RunSpec(
        run_id=data["runId"], task_id=data["taskId"], binary=Path(data["binary"]),
        prompt=(base / data["promptFile"]).read_text(encoding="utf-8"), model=data["model"],
        effort=data["effort"], mode=data["mode"], timeout_seconds=int(data["timeoutSeconds"]),
        fixture_dir=Path(os.path.abspath(base / data["fixtureDir"])), oracle=Path(os.path.abspath(base / data["oracle"])),
        allowed_changes=tuple(data["allowedChanges"]), protected=tuple(data.get("protected", [])),
        block_id=data.get("blockId"), arm=data.get("arm"), base_sha=data.get("baseSha"),
        runtime_version=data.get("runtimeVersion"), expected_hashes=dict(data.get("expectedHashes", {})),
        plan_id=data.get("planId"), expect_denial=_strict_bool(data.get("expectDenial", False)))


EXIT_CODES = {"PASS": 0, "FAIL": 1, "INCONCLUSIVE": 4}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--cap", type=int, required=True)
    parser.add_argument("--token-cap", type=int)
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--cancel-file", type=Path)
    args = parser.parse_args(argv)
    try:
        spec = load_spec(args.spec)
        spec.validate()
        # CLI入口は同梱のtask・fixture・oracleの組だけを採点する（任意のPythonファイルを実行しない）。
        bundled = BUNDLED_TASKS.get(spec.task_id)
        if bundled is None or (spec.fixture_dir, spec.oracle) != bundled:
            raise Stop("CLI accepts only bundled task/fixture/oracle pairs")
        # 同梱oracleは内容hashを定数で固定する（spec側で省略しても、この値で照合する）。
        pinned = TRUSTED_ORACLES[spec.oracle.name]
        if spec.expected_hashes.get("oracleHash", pinned) != pinned:
            raise Stop("oracleHash differs from the bundled oracle")
        spec = dataclasses.replace(spec, expected_hashes={**spec.expected_hashes, "oracleHash": pinned})
        ledger = Ledger(args.run_root.resolve() / "ledger.jsonl", args.cap, args.token_cap, args.experiment_id)
        # 製品入口は同梱fakeの内容hashを定数で固定し、呼出側が実行対象を追加できない。
        if spec.binary.resolve() != CLI_MOCK_BINARY:
            raise Stop("offline PoC only runs the bundled fake CLI; live is NO-GO (G3)")
        trusted = {CLI_MOCK_BINARY.parent / name: sha for name, sha in TRUSTED_CLI_FAKES.items()}
        record = execute(spec, args.run_root, ledger, "mock", dict(os.environ), trusted, args.cancel_file)
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"input error: {error}", file=sys.stderr)
        return 2
    except Stop as error:
        print(f"STOP: {error}", file=sys.stderr)
        return 3
    print(json.dumps({"runId": record["runId"], "verdict": record["verdict"], "stop": record["stop"]}))
    return 3 if record["stop"] else EXIT_CODES[record["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
