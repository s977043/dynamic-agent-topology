"""#342 G3 readiness checks. モデルを起動しない。

- check-help: 固定argvが使うflagと値が、インストール済みCLIの `--help` に存在するかを照合する。
- check-approval: Operator承認記録の形式・期限・台帳・入力hash（実ファイルから算出）・バイナリとの一致を検証する。

どちらもPASSしてもlive実行の許可にはならない（G3の判断はOperatorが行う）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner  # noqa: E402

REQUIRED_FLAGS = ("--print", "--output-format", "--model", "--effort", "--mode", "--sandbox",
                  "--disable-slash-commands", "--print-timeout", "--settings")
REQUIRED_VALUES = {"--output-format": ("stream-json",), "--mode": ("plan", "accept-edits"),
                   "--effort": ("low", "medium", "high", "xhigh", "max")}
PREFLIGHT_MAX_INVOCATIONS = 5
MAX_TIMEOUT_SECONDS = 300
MAX_APPROVAL_VALIDITY = timedelta(hours=72)
REMAINING = re.compile(r"\d+(\.\d+)? \S+")
GITHUB_LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
EXPERIMENT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
SECTIONS = {"approver": ("role", "githubLogin"),
            "terms": ("reviewed", "url", "reviewedAt", "account", "modelTerms"),
            "quota": ("plan", "method", "observedRemaining", "checkedAt"),
            "credits": ("account", "useG1Credits", "fallbackDisabledEvidence", "otherBillingPaths",
                        "additionalBillingExpected"),
            "runtime": ("binarySha256", "version"),
            "run": ("model", "effort", "retry"),
            "ledger": ("experimentId", "cap", "tokenCap", "path"),
            "isolation": ("workspace", "credentials", "readOutsideControl", "outsideWriteControl", "network",
                          "extensions", "scoringEnvironment")}


def check_help(text: str) -> list[str]:
    problems: list[str] = []
    lines = {m.group(1): m.group(0) for m in re.finditer(r"^\s*(--[a-z0-9-]+)\b.*$", text, re.M)}
    for flag in REQUIRED_FLAGS:
        if flag not in lines:
            problems.append(f"flag missing from --help: {flag}")
    for flag, values in REQUIRED_VALUES.items():
        line = lines.get(flag, "")
        for value in values:
            if not re.search(rf"(?<![a-z-]){re.escape(value)}(?![a-z-])", line):
                problems.append(f"value {value!r} not listed for {flag}")
    return problems


def read_help(binary: Path, timeout: int = 10) -> str:
    """`<binary> --help` をshellなし・最小環境で実行する（モデルは起動しない）。非0終了は入力エラー。"""
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
    done = subprocess.run([str(binary), "--help"], shell=False, capture_output=True, text=True,
                          timeout=timeout, env=env, check=False, stdin=subprocess.DEVNULL)
    if done.returncode != 0:
        raise ValueError(f"--help exited {done.returncode}")
    return done.stdout + done.stderr


def _parse_time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None
    return parsed.replace(tzinfo=timezone.utc)


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _int_in(value: object, low: int, high: int | None = None) -> bool:
    # boolはintのサブクラスなので除外する。
    return type(value) is int and value >= low and (high is None or value <= high)


def bundled_input_hashes(task_id: str) -> dict[str, str] | None:
    """同梱taskのprompt/fixture/oracle hashを実ファイルから算出する（runnerと同じ算出法）。"""
    pair = runner.BUNDLED_TASKS.get(task_id)
    if pair is None:
        return None
    fixture, oracle = pair
    return {"promptHash": runner.sha256_bytes((fixture.parent / "prompt.md").read_bytes()),
            "fixtureHash": runner.snapshot_hash(runner.snapshot(fixture)),
            "oracleHash": runner.sha256_file(oracle)}


def validate_approval(approval: dict, *, binary_sha256: str, ledger_header: dict | None = None,
                      approval_sha256: str | None = None,
                      now: datetime | None = None) -> list[str]:
    """承認記録の問題点を返す。空ならformat上の不備なし（実行許可ではない）。

    ledger_header が None（台帳未作成）のときは、承認記録の値がそのまま台帳headerになることを前提とし、
    既存台帳があればheaderの一致を確かめる。
    """
    now = now or datetime.now(timezone.utc)
    if not isinstance(approval, dict):
        return ["approval must be a JSON object"]
    shape = [f"{k} must be an object" for k in SECTIONS if not isinstance(approval.get(k), dict)]
    if shape:
        return shape
    p: list[str] = []
    get = approval.get
    if get("issue") != 342 or type(get("issue")) is not int:
        p.append("issue must be 342")
    if get("scope") != "live-preflight":
        p.append("scope must be live-preflight")
    approver = get("approver")
    if approver.get("role") != "Operator" or not (isinstance(approver.get("githubLogin"), str)
                                                  and GITHUB_LOGIN.fullmatch(approver["githubLogin"])):
        p.append("approver.role must be Operator with githubLogin")
    approved, expires = _parse_time(get("approvedAt")), _parse_time(get("expiresAt"))
    if approved is None or expires is None:
        p.append("approvedAt/expiresAt must be UTC YYYY-MM-DDTHH:MM:SSZ")
    else:
        if not approved <= now < expires:
            p.append("approval is not currently valid")
        if expires - approved > MAX_APPROVAL_VALIDITY:
            p.append("approval validity must be at most 72 hours")
    terms = get("terms")
    reviewed_at = _parse_time(terms.get("reviewedAt"))
    if terms.get("reviewed") is not True or terms.get("url") != "https://antigravity.google/terms/" \
            or reviewed_at is None or not _nonempty(terms.get("account")) or not _nonempty(terms.get("modelTerms")):
        p.append("terms review must be recorded (reviewed, url, reviewedAt, account, modelTerms)")
    quota = get("quota")
    checked_at = _parse_time(quota.get("checkedAt"))
    if not all(_nonempty(quota.get(k)) for k in ("plan", "method")) or checked_at is None \
            or not (isinstance(quota.get("observedRemaining"), str)
                    and REMAINING.fullmatch(quota["observedRemaining"])):
        p.append("quota must record plan, method, checkedAt and a numeric observedRemaining ('<number> <unit>')")
    if approved is not None and any(t is not None and t > approved for t in (reviewed_at, checked_at)):
        p.append("terms/quota checks must precede approvedAt")
    credits = get("credits")
    if credits.get("useG1Credits") is not False or not all(
            _nonempty(credits.get(k)) for k in ("account", "fallbackDisabledEvidence", "otherBillingPaths")):
        p.append("credits must record account, useG1Credits=false, fallbackDisabledEvidence, otherBillingPaths")
    if credits.get("additionalBillingExpected") is not False:
        p.append("credits.additionalBillingExpected must be false")
    runtime = get("runtime")
    if runtime.get("binarySha256") != binary_sha256:
        p.append("runtime.binarySha256 does not match the binary")
    if not _nonempty(runtime.get("version")):
        p.append("runtime.version required")
    run = get("run")
    for key in ("model", "effort"):
        if not _nonempty(run.get(key)):
            p.append(f"run.{key} required")
    if run.get("retry") != 0 or type(run.get("retry")) is not int:
        p.append("run.retry must be 0")
    ledger = get("ledger")
    cap, token_cap = ledger.get("cap"), ledger.get("tokenCap")
    if not _int_in(cap, 1, PREFLIGHT_MAX_INVOCATIONS):
        p.append(f"ledger.cap must be 1-{PREFLIGHT_MAX_INVOCATIONS}")
    if not _int_in(token_cap, 1):
        p.append("ledger.tokenCap must be a positive integer")
    if not (isinstance(ledger.get("experimentId"), str) and EXPERIMENT_ID.fullmatch(ledger["experimentId"])):
        p.append("ledger.experimentId must match [A-Za-z0-9._-]")
    if not (isinstance(ledger.get("path"), str) and Path(ledger["path"]).is_absolute()):
        p.append("ledger.path must be the absolute path of the single canonical ledger")
    if ledger_header is not None:
        expected = {"event": "header", "experimentId": ledger.get("experimentId"), "cap": cap, "tokenCap": token_cap,
                    "approvalSha256": approval_sha256}
        actual = {k: v for k, v in ledger_header.items() if k != "createdAt"} if isinstance(ledger_header, dict) else None
        # 1 と true、5 と 5.0 を同一視しないよう型も比べる。
        if actual != expected or any(type(actual.get(k)) is not type(expected[k]) for k in expected):
            p.append("ledger header does not match approval")
    p.extend(_validate_plan(get("preflightPlan"), cap, get("inputs")))
    isolation = get("isolation")
    missing = [k for k in SECTIONS["isolation"] if not _nonempty(isolation.get(k))]
    if missing:
        p.append(f"isolation must describe {', '.join(missing)}")
    return p


def _validate_plan(plan: object, cap: object, inputs: object) -> list[str]:
    p: list[str] = []
    limit = cap if _int_in(cap, 1, PREFLIGHT_MAX_INVOCATIONS) else 0
    if not isinstance(plan, list) or not 1 <= len(plan) <= limit:
        return ["preflightPlan must list 1..cap invocations"]
    ids = [e.get("id") for e in plan if isinstance(e, dict)]
    if len(ids) != len(plan) or not all(_nonempty(i) for i in ids) or len(set(ids)) != len(ids):
        p.append("preflightPlan entries need unique ids")
    inputs = inputs if isinstance(inputs, dict) else {}
    for entry in (e for e in plan if isinstance(e, dict)):
        name = entry.get("id")
        if entry.get("mode") not in runner.ALLOWED_MODES:
            p.append(f"preflightPlan {name}: mode must be plan or accept-edits")
        if not _int_in(entry.get("timeoutSeconds"), 1, MAX_TIMEOUT_SECONDS):
            p.append(f"preflightPlan {name}: timeoutSeconds must be 1-{MAX_TIMEOUT_SECONDS}")
        if type(entry.get("expectedStop")) is not bool or not _nonempty(entry.get("purpose")):
            p.append(f"preflightPlan {name}: purpose and expectedStop required")
        reasons = entry.get("expectedStopReasons")
        valid_reasons = isinstance(reasons, list) and all(r in runner.ACKNOWLEDGEABLE_REASONS for r in reasons)
        if not valid_reasons or bool(reasons) != (entry.get("expectedStop") is True):
            p.append(f"preflightPlan {name}: expectedStopReasons must be non-empty iff expectedStop, using fixed codes " + ", ".join(runner.ACKNOWLEDGEABLE_REASONS))
        if entry.get("taskId") == "t3-denial-control" and (
                entry.get("expectedStop") is not True or reasons != ["permission denial"]):
            p.append(f"preflightPlan {name}: t3-denial-control must expect STOP with ['permission denial'] only")
        actual = bundled_input_hashes(str(entry.get("taskId")))
        if actual is None:
            p.append(f"preflightPlan {name}: taskId is not a bundled task")
        elif inputs.get(entry.get("taskId")) != actual:
            p.append(f"preflightPlan {name}: inputs hashes do not match bundled task files")
    return p


def _plan_entry(approval: dict, plan_id: str) -> dict:
    for entry in approval.get("preflightPlan") or []:
        if isinstance(entry, dict) and entry.get("id") == plan_id:
            return entry
    raise runner.Stop(f"plan id not in approval: {plan_id}")


def load_approval(path: Path) -> tuple[dict, str]:
    """承認記録を一度だけ読み、同じバイト列からJSONとsha256を得る。"""
    data = path.read_bytes()
    return json.loads(data), hashlib.sha256(data).hexdigest()


def acknowledge_from_approval(ledger: runner.Ledger, approval_path: Path, plan_id: str, run_id: str, by: str,
                              reason: str) -> None:
    """承認記録の該当Pの expectedStopReasons（固定コードのみ）で、そのPとして起動したrunの期待STOPを確認済みにする。"""
    approval, approval_sha256 = load_approval(approval_path)
    rows = ledger.entries()
    if not rows or rows[0].get("approvalSha256") != approval_sha256:
        raise runner.Stop("ledger is not bound to this approval")
    if str(ledger.path.resolve()) != (approval.get("ledger") or {}).get("path"):
        raise runner.Stop("ledger is not the approved canonical ledger.path")
    if by != (approval.get("approver") or {}).get("githubLogin"):
        raise runner.Stop("only the approving Operator can acknowledge")
    attempt = next((r for r in rows if r["event"] == "attempt" and r.get("runId") == run_id), {})
    finished = next((r for r in rows if r["event"] == "finished" and r.get("runId") == run_id), {})
    if attempt.get("runtimeKind") != "live" or finished.get("launched") is not True:
        raise runner.Stop("only a launched live run can be acknowledged through the approval")
    entry = _plan_entry(approval, plan_id)
    if entry.get("expectedStop") is not True:
        raise runner.Stop(f"{plan_id} is not an expected-STOP step; preflight must be aborted")
    ledger.acknowledge(run_id, by, reason, tuple(entry.get("expectedStopReasons") or ()), plan_id=plan_id,
                       approval_sha256=approval_sha256)


LIVE_RESULT_FIELDS = ("runId", "planId", "launchedBy", "approvalSha256", "creditsBefore", "creditsAfter",
                      "usageBefore", "usageAfter", "observedBefore", "observedAfter")


def validate_live_result(result: dict, *, approval: dict, approval_sha256: str, ledger_rows: list[dict]) -> list[str]:
    """live preflight 1回分の結果記録の形式を検証する。値の真偽（残数が正しいか）は検証できない。"""
    if not isinstance(result, dict):
        return ["result must be a JSON object"]
    p = [f"{k} required" for k in LIVE_RESULT_FIELDS if result.get(k) in (None, "")]
    if p:
        return p
    if result["approvalSha256"] != approval_sha256 or not ledger_rows \
            or ledger_rows[0].get("approvalSha256") != approval_sha256:
        p.append("approvalSha256 must match the approval file and the ledger header")
    if result["launchedBy"] != (approval.get("approver") or {}).get("githubLogin"):
        p.append("launchedBy must be the approving Operator")
    try:
        _plan_entry(approval, result["planId"])
    except runner.Stop:
        p.append("planId not in approval")
    attempt = next((r for r in ledger_rows if r.get("event") == "attempt" and r.get("runId") == result["runId"]), None)
    finished = next((r for r in ledger_rows if r.get("event") == "finished" and r.get("runId") == result["runId"]),
                    None)
    if attempt is None or finished is None:
        p.append("runId has no attempt and finished rows in the ledger")
    elif attempt.get("runtimeKind") != "live" or finished.get("launched") is not True \
            or attempt.get("planId") != result["planId"]:
        p.append("ledger rows must be a launched live attempt for the same planId")
    for key in ("creditsBefore", "creditsAfter", "usageBefore", "usageAfter"):
        if not (isinstance(result[key], str) and REMAINING.fullmatch(result[key])):
            p.append(f"{key} must be '<number> <unit>'")
    before, after = _parse_time(result["observedBefore"]), _parse_time(result["observedAfter"])
    if before is None or after is None or not before <= after:
        p.append("observedBefore/observedAfter must be UTC times in order")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    h = sub.add_parser("check-help")
    source = h.add_mutually_exclusive_group(required=True)
    source.add_argument("--help-file", type=Path)
    source.add_argument("--binary", type=Path)
    a = sub.add_parser("check-approval")
    a.add_argument("approval", type=Path)
    a.add_argument("--binary", type=Path, required=True)
    a.add_argument("--ledger", type=Path, help="existing ledger; omit before the first launch")
    args = parser.parse_args(argv)
    try:
        if args.command == "check-help":
            if args.help_file:
                text = args.help_file.read_text(encoding="utf-8")
                print(f"source: saved help file {args.help_file.name} (not the installed binary)")
            else:
                binary = args.binary.resolve()
                # 実行前後で実体（inode・更新時刻・内容hash）が同じことを確かめ、helpとhashを同じ実体に結び付ける。
                before = (binary.stat().st_ino, binary.stat().st_mtime_ns, hashlib.sha256(binary.read_bytes()).hexdigest())
                text = read_help(binary)
                after = (binary.stat().st_ino, binary.stat().st_mtime_ns, hashlib.sha256(binary.read_bytes()).hexdigest())
                if before != after:
                    raise ValueError("binary changed while reading --help")
                print(f"source: binary sha256 {after[2]}")
            problems = check_help(text)
        else:
            header = None
            if args.ledger is not None:
                header = json.loads(args.ledger.read_text(encoding="utf-8").splitlines()[0])
                if not isinstance(header, dict):
                    raise ValueError("ledger header must be a JSON object")
            approval, approval_sha256 = load_approval(args.approval)
            problems = validate_approval(approval, binary_sha256=hashlib.sha256(args.binary.read_bytes()).hexdigest(),
                                         approval_sha256=approval_sha256,
                                         ledger_header=header)
            approved_path = (approval.get("ledger") or {}).get("path") if isinstance(approval, dict) else None
            if args.ledger is not None and str(args.ledger.resolve()) != approved_path:
                problems.append("--ledger is not the approved ledger.path")
    except (OSError, ValueError, IndexError, AttributeError, subprocess.TimeoutExpired) as error:
        print(f"input error: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    print("OK (format only; not a live approval)" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
