"""Isolated synthetic probe only. Never reads user sessions or issues approvals."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from parser import parse
from preflight import fixture, validator, gaps


def measure(events):
    """Accept only normalized pairs for a single fresh synthetic session."""
    if not events or len(events) % 2:
        raise ValueError("incomplete")
    session = None
    previous = 0
    elapsed = 0
    for token, end in zip(events[::2], events[1::2]):
        if token.get("type") != "token_count" or end.get("type") != "task_complete":
            raise ValueError("order")
        current = token.get("session")
        if not isinstance(current, str) or not current.strip() or current != end.get("session"):
            raise ValueError("session mismatch")
        if session is not None and current != session:
            raise ValueError("mixed sessions")
        session = current
        try:
            total = token["info"]["total_token_usage"]["total_tokens"]
            duration = end["duration_ms"]
        except (KeyError, TypeError) as error:
            raise ValueError("incomplete fields") from error
        if type(total) is not int or total <= previous or type(duration) is not int or duration <= 0:
            raise ValueError("counter or duration")
        previous = total
        elapsed += duration
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "mock.jsonl"
        path.write_text("".join(json.dumps(dict(type="event_msg", payload=e))+"\n" for e in events))
        result = parse(path)
    if (result["total_tokens"], result["turn_count"], result["latency_seconds"]) != (
            previous, len(events)//2, elapsed/1000):
        raise ValueError("parser mismatch")
    return previous, elapsed


def probe(domain, arm, events):
    tokens, active_ms = measure(events)
    row = fixture(arm)
    row["metadata"]["observationId"] = f"mock-{domain}-{arm}"
    row["usage"]["totalTokens"] = tokens
    # Active milliseconds cannot establish elapsed wall time or cost.
    validator.validate(row)
    missing = gaps(row)
    if "execution" not in missing or "wallClockMs" not in missing:
        raise RuntimeError("synthetic observation escaped HOLD")
    return tokens, active_ms, missing
