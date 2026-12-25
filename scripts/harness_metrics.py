#!/usr/bin/env python3
"""Read-only harness metrics: CI first-pass rate, review loops, learning ledger summary."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterator
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from learning_ledger import legacy_rows, load as load_learning_ledger

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPO = "s977043/dynamic-agent-topology"
DEFAULT_LEDGER = ROOT / "knowledge" / "learning-ledger.json"
API_ROOT = "https://api.github.com"
API_HOST = "api.github.com"
REPO_PATTERN = re.compile(r"[\w.-]+/[\w.-]+", re.ASCII)
API_VERSION = "2022-11-28"
CHECK_NAME = "validate"
# spec-lint uses cancel-in-progress, so a cancelled run says nothing about the commit.
NON_VERDICT = {"cancelled", "skipped", "neutral", "stale"}
LEDGER_STATES = ("candidate", "promoted", "rejected")
REVIEW_LOOP_NOTE = "GitHub に review / review comment として残っていないレビュー（口頭・チャット・ローカル指摘）は数えられない。"

Fetcher = Callable[[str], tuple[Any, str | None]]


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def next_link(link_header: str | None) -> str | None:
    for part in (link_header or "").split(","):
        match = re.search(r'<([^>]+)>;\s*rel="next"', part)
        if match:
            return match.group(1)
    return None


def require_api_url(url: str) -> str:
    """Refuse any URL outside the GitHub API so the token is never sent elsewhere (e.g. via Link: next)."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc != API_HOST:
        raise RuntimeError(f"refusing non-GitHub API URL: {url}")
    return url


class ApiOnlyRedirectHandler(HTTPRedirectHandler):
    """urllib copies the Authorization header to redirect targets, so only allow the API host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        require_api_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def rate_limit_hint(error: HTTPError) -> str:
    """Explain 403/429 caused by rate limiting, using only non-secret rate limit headers."""
    headers = error.headers
    if error.code not in (403, 429) or headers is None:
        return ""
    remaining = headers.get("x-ratelimit-remaining")
    retry_after = headers.get("retry-after")
    if remaining != "0" and retry_after is None:
        return ""
    details = []
    reset = headers.get("x-ratelimit-reset")
    if reset and reset.isdigit():
        details.append(f"reset {datetime.fromtimestamp(int(reset), timezone.utc).isoformat(timespec='seconds')}")
    if retry_after:
        details.append(f"retry-after {retry_after}s")
    return f" (GitHub API rate limit exceeded; {', '.join(details) or 'retry later'})"


def github_fetcher(token: str | None) -> Fetcher:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": API_VERSION,
        "User-Agent": "dynamic-agent-topology-harness-metrics",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    opener = build_opener(ApiOnlyRedirectHandler)

    def fetch(url: str) -> tuple[Any, str | None]:
        if not url.startswith("http"):
            url = API_ROOT + url
        require_api_url(url)
        try:
            with opener.open(Request(url, headers=headers, method="GET"), timeout=20) as response:
                return json.load(response), next_link(response.headers.get("Link"))
        except HTTPError as error:
            raise RuntimeError(f"GET {url}: HTTP {error.code}{rate_limit_hint(error)}") from error

    return fetch


def iter_pages(fetch: Fetcher, url: str) -> Iterator[Any]:
    next_url: str | None = url
    while next_url:
        data, next_url = fetch(next_url)
        yield data


def fetch_all(fetch: Fetcher, url: str, item_key: str | None = None) -> list[Any]:
    return [item for data in iter_pages(fetch, url) for item in (data[item_key] if item_key else data)]


def merged_pulls(fetch: Fetcher, repo: str, since: datetime) -> list[dict[str, Any]]:
    pulls: list[dict[str, Any]] = []
    for page in iter_pages(fetch, f"/repos/{repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100"):
        pulls += [pr for pr in page if pr.get("merged_at") and parse_time(pr["merged_at"]) >= since]
        if page and parse_time(page[-1]["updated_at"]) < since:
            break
    return sorted(pulls, key=lambda pr: pr["number"])


def commit_time(commit: dict[str, Any]) -> datetime:
    return parse_time(commit["commit"]["committer"]["date"])


def first_head_sha(pr: dict[str, Any], commits: list[dict[str, Any]]) -> str | None:
    """Head commit at PR creation: the last commit committed at or before created_at.

    Estimated from committer dates, so rebases or force-pushes after opening can pick a different commit.
    """
    if not commits:
        return None
    created = parse_time(pr["created_at"])
    at_open = [c for c in commits if commit_time(c) <= created]
    return (at_open[-1] if at_open else commits[0])["sha"]


def first_validate_conclusion(fetch: Fetcher, repo: str, sha: str) -> str | None:
    runs = fetch_all(fetch, f"/repos/{repo}/commits/{sha}/check-runs?check_name={CHECK_NAME}&filter=all&per_page=100", "check_runs")
    completed = [
        r for r in runs
        if r.get("status") == "completed" and r.get("started_at") and r.get("conclusion") not in NON_VERDICT
    ]
    if not completed:
        return None
    return min(completed, key=lambda r: r["started_at"])["conclusion"]


def review_loops(reviews: list[dict[str, Any]], comments: list[dict[str, Any]], commits: list[dict[str, Any]]) -> int:
    events = [(parse_time(r["submitted_at"]), "feedback") for r in reviews if r.get("submitted_at")]
    events += [(parse_time(c["created_at"]), "feedback") for c in comments]
    events += [(commit_time(c), "commit") for c in commits]
    loops = 0
    pending_feedback = False
    for _, kind in sorted(events, key=lambda e: (e[0], e[1] == "commit")):
        if kind == "feedback":
            pending_feedback = True
        elif pending_feedback:
            loops += 1
            pending_feedback = False
    return loops


def percentile(values: list[int], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(pct * len(ordered)) - 1)
    return float(ordered[index])


def pr_row(fetch: Fetcher, repo: str, pr: dict[str, Any]) -> dict[str, Any]:
    number = pr["number"]
    commits = fetch_all(fetch, f"/repos/{repo}/pulls/{number}/commits?per_page=100")
    reviews = fetch_all(fetch, f"/repos/{repo}/pulls/{number}/reviews?per_page=100")
    comments = fetch_all(fetch, f"/repos/{repo}/pulls/{number}/comments?per_page=100")
    sha = first_head_sha(pr, commits)
    return {
        "number": number,
        "title": pr["title"],
        "first_sha": sha,
        "first_validate": first_validate_conclusion(fetch, repo, sha) if sha else None,
        "review_loops": review_loops(reviews, comments, commits),
    }


def collect_pr_metrics(fetch: Fetcher, repo: str, since: datetime) -> dict[str, Any]:
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda pr: pr_row(fetch, repo, pr), merged_pulls(fetch, repo, since)))
    judged = [r for r in rows if r["first_validate"] is not None]
    passed = [r for r in judged if r["first_validate"] == "success"]
    loops = [r["review_loops"] for r in rows]
    return {
        "pulls": rows,
        "ci_first_pass": {
            "passed": len(passed),
            "judged": len(judged),
            "undeterminable": len(rows) - len(judged),
            "rate": len(passed) / len(judged) if judged else None,
        },
        "review_loops": {
            "median": float(statistics.median(loops)) if loops else None,
            "p90": percentile(loops, 0.9),
            "note": REVIEW_LOOP_NOTE,
        },
    }


def split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse_ledger(text: str) -> list[dict[str, str]]:
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == "## Learning ledger")
    except StopIteration as error:
        raise ValueError("Learning ledger section not found") from error
    table = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if line.strip().startswith("|"):
            table.append(line)
        elif table:
            break
    if len(table) < 2:
        raise ValueError("Learning ledger table not found")
    header = split_row(table[0])
    return [dict(zip(header, split_row(line))) for line in table[2:]]


def summarize_ledger(entries: list[dict[str, str]]) -> dict[str, Any]:
    by_state = {state: 0 for state in LEDGER_STATES}
    repeated_candidates = []
    repeated_promoted = []
    missing_evidence = []
    for entry in entries:
        state = entry.get("状態", "")
        by_state[state] = by_state.get(state, 0) + 1
        count_text = entry.get("回数", "")
        count = int(count_text) if re.fullmatch(r"\s*[+-]?\d+\s*", count_text) else 0
        if state == "candidate" and count >= 2:
            repeated_candidates.append(entry.get("ID", ""))
        if state == "promoted" and count >= 2:
            repeated_promoted.append({"id": entry.get("ID", ""), "count": count})
        if not entry.get("Evidence", "").strip("-— "):
            missing_evidence.append(entry.get("ID", ""))
    return {
        "total": len(entries),
        "by_state": by_state,
        "repeated_candidates": repeated_candidates,
        "repeated_promoted": repeated_promoted,
        "missing_evidence": missing_evidence,
    }


def fmt(value: float | None, pattern: str = "{:.1f}") -> str:
    return "n/a" if value is None else pattern.format(value)


def render_markdown(report: dict[str, Any]) -> str:
    ci = report["ci_first_pass"]
    loops = report["review_loops"]
    ledger = report["ledger"]
    promoted = ", ".join(f"{e['id']}（{e['count']} 回）" for e in ledger["repeated_promoted"])
    out = [
        f"# Harness metrics ({report['repo']})",
        "",
        f"期間: {report['since']} 〜 {report['until']}（merged PR {len(report['pulls'])} 件）",
        "",
        "## CI 初回 pass 率",
        "",
        f"- `{CHECK_NAME}` 初回 success: {ci['passed']} / {ci['judged']}（{fmt(ci['rate'], '{:.0%}')}）",
        f"- 判定不能（最初の head commit の run なし、分母外）: {ci['undeterminable']} 件",
        "",
        "## レビューループ数",
        "",
        f"- 中央値: {fmt(loops['median'])} / p90: {fmt(loops['p90'])}",
        f"- 注記: {loops['note']}",
        "",
        "| PR | 初回 validate | ループ数 |",
        "| -- | ------------- | -------- |",
    ]
    out += [f"| #{p['number']} | {p['first_validate'] or '判定不能'} | {p['review_loops']} |" for p in report["pulls"]]
    out += [
        "",
        "## Learning ledger（再発率の代替）",
        "",
        f"- 総数: {ledger['total']}（" + ", ".join(f"{k}: {v}" for k, v in ledger["by_state"].items()) + "）",
        f"- 回数 2 以上の candidate: {', '.join(ledger['repeated_candidates']) or 'なし'}",
        f"- 回数 2 以上の promoted（採用前の発生も含む累計）: {promoted or 'なし'}",
        f"- Evidence 欠落: {', '.join(ledger['missing_evidence']) or 'なし'}",
    ]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    window = parser.add_mutually_exclusive_group()
    window.add_argument("--days", type=int, default=7)
    window.add_argument("--since", help="ISO date/time (UTC if no offset)")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    output.add_argument("--json-out", type=Path, help="also write JSON to this path while printing Markdown")
    args = parser.parse_args(argv)
    if not REPO_PATTERN.fullmatch(args.repo):
        parser.error("--repo must use the owner/name form")

    until = datetime.now(timezone.utc)
    if args.since:
        since = datetime.fromisoformat(args.since)
        if since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
    else:
        since = until - timedelta(days=args.days)

    ledger_entries = (legacy_rows(load_learning_ledger(args.ledger)) if args.ledger.suffix == ".json"
                      else parse_ledger(args.ledger.read_text(encoding="utf-8")))
    report = {
        "repo": args.repo,
        "since": since.isoformat(timespec="seconds"),
        "until": until.isoformat(timespec="seconds"),
        **collect_pr_metrics(github_fetcher(os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")), args.repo, since),
        "ledger": summarize_ledger(ledger_entries),
    }
    report_json = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json:
        print(report_json)
    else:
        if args.json_out:
            args.json_out.write_text(report_json + "\n", encoding="utf-8")
        print(render_markdown(report), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
