#!/usr/bin/env python3
"""Read-only projection of one ExecutionTrace into a state view (#357 O1).

Input is a saved trace (replay), never a live feed. The output is a
deterministic view model: the same input, topology, and --as-of give the same
bytes. Anything the trace cannot support is `unknown`; free-form fields
(`details`, `artifact`) and unvetted strings are never printed.

Exit codes: 0 view produced (possibly with diagnostics), 2 usage or I/O error.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
TRACE_SCHEMA = ROOT / "schemas" / "execution-trace.schema.json"
SCHEMA_VERSION = "dat.agent-observability.view/candidate-1"
UNKNOWN = "unknown"
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$")


class _Loader(yaml.SafeLoader):
    """SafeLoader that keeps timestamps as strings, like the schema validators."""


_Loader.yaml_implicit_resolvers = {
    key: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def parse_time(value):
    """Return an aware UTC datetime, or None when the value is not an aware ISO time."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def fmt_time(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def unknown_view(as_of, source, diagnostics):
    return {
        "schemaVersion": SCHEMA_VERSION,
        "mode": "replay",
        "asOf": fmt_time(as_of),
        "source": {"name": source},
        "run": {"runRef": UNKNOWN, "blockRef": UNKNOWN},
        "subject": {"kind": UNKNOWN, "name": UNKNOWN},
        "runtime": {"name": UNKNOWN, "version": UNKNOWN},
        "attemptRef": UNKNOWN,
        "execution": {"status": UNKNOWN},
        "verification": {"status": UNKNOWN, "observedEvents": UNKNOWN},
        "authorization": {"status": UNKNOWN},
        "freshness": {"status": UNKNOWN, "lastObservedAt": UNKNOWN, "ageSeconds": UNKNOWN},
        "actors": UNKNOWN,
        "edges": {"declared": UNKNOWN, "observed": UNKNOWN},
        "diagnostics": sorted(diagnostics),
    }


def load_trace(path):
    """Return (trace, diagnostic). A trace is returned only when it passes the schema."""
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text) if path.suffix == ".json" else yaml.load(text, Loader=_Loader)
    except (ValueError, yaml.YAMLError):
        return None, "input_unparseable"
    schema = json.loads(TRACE_SCHEMA.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or any(Draft202012Validator(schema).iter_errors(data)):
        return None, "schema_invalid"
    return data, None


def declared_edges(topology_path, subject_name, diagnostics):
    if topology_path is None:
        return UNKNOWN
    try:
        topology = yaml.load(topology_path.read_text(encoding="utf-8"), Loader=_Loader)
    except (ValueError, yaml.YAMLError):
        diagnostics.add("topology_unparseable")
        return UNKNOWN
    metadata = topology.get("metadata") if isinstance(topology, dict) else None
    raw_edges = topology.get("edges") or [] if isinstance(topology, dict) else None
    if not isinstance(metadata, dict) or not isinstance(raw_edges, list) or not all(isinstance(e, dict) for e in raw_edges):
        diagnostics.add("topology_unparseable")
        return UNKNOWN
    if metadata.get("name") != subject_name:
        diagnostics.add("topology_mismatch")
        return UNKNOWN
    edges = []
    for edge in raw_edges:
        edges.append({
            "from": safe_id(edge.get("from"), diagnostics),
            "to": safe_id(edge.get("to"), diagnostics),
            "relation": safe_id(edge.get("relation"), diagnostics),
        })
    return sorted(edges, key=lambda e: (e["from"], e["to"], e["relation"]))


def safe_id(value, diagnostics):
    if isinstance(value, str) and IDENTIFIER.match(value):
        return value
    diagnostics.add("identifier_rejected")
    return "invalid_identifier"


def project(trace, as_of, source, topology_path, stale_after):
    diagnostics = set()
    events = trace["events"]
    if [e["sequence"] for e in events] != sorted(e["sequence"] for e in events):
        diagnostics.add("events_out_of_order")

    by_sequence = {}
    for event in sorted(events, key=lambda e: e["sequence"]):
        kept = by_sequence.setdefault(event["sequence"], event)
        if kept is event:
            continue
        diagnostics.add("duplicate_event_ignored" if kept == event else "sequence_conflict")
    ordered = [by_sequence[s] for s in sorted(by_sequence)]

    finishes = [e["sequence"] for e in ordered if e["type"] == "finish"]
    starts = [e for e in ordered if e["type"] == "start"]
    if not finishes:
        diagnostics.add("no_finish_observed")
    if not starts:
        diagnostics.add("no_start_observed")
    if finishes and any(e["sequence"] > finishes[0] for e in ordered):
        diagnostics.add("event_after_finish")
    if any(e["type"] == "violation" for e in ordered):
        diagnostics.add("violation_observed")

    actor_counts, observed = {}, {}
    for event in ordered:
        actor = safe_id(event["actor"], diagnostics)
        actor_counts[actor] = actor_counts.get(actor, 0) + 1
        if event["type"] == "handoff":
            if "target" not in event:
                diagnostics.add("handoff_without_target")
                continue
            key = (actor, safe_id(event["target"], diagnostics))
            observed[key] = observed.get(key, 0) + 1

    times, regression = [], False
    for event in ordered:
        if "timestamp" not in event:
            continue
        stamp = parse_time(event["timestamp"])
        if stamp is None:
            diagnostics.add("timestamp_invalid")
        elif stamp > as_of:
            diagnostics.add("timestamp_after_as_of")
        else:
            regression = regression or bool(times and stamp < times[-1])
            times.append(stamp)
    if regression:
        diagnostics.add("timestamp_regression")
    last = max(times) if times else None
    age = int((as_of - last).total_seconds()) if last else UNKNOWN
    timestamp_trouble = diagnostics & {"timestamp_invalid", "timestamp_after_as_of", "timestamp_regression"}
    if last is None or stale_after is None or timestamp_trouble:
        freshness = UNKNOWN
    else:
        freshness = "current" if age <= stale_after else "stale"

    completed = bool(finishes) and bool(starts) and not (diagnostics & {"event_after_finish", "sequence_conflict"})
    metadata, subject, runtime = trace["metadata"], trace["executionSubject"], trace["runtime"]
    return {
        "schemaVersion": SCHEMA_VERSION,
        "mode": "replay",
        "asOf": fmt_time(as_of),
        "source": {"name": source},
        "run": {"runRef": safe_id(metadata["runId"], diagnostics), "blockRef": safe_id(metadata["blockId"], diagnostics)},
        "subject": {"kind": subject["kind"], "name": safe_id(subject["name"], diagnostics)},
        "runtime": {
            "name": safe_id(runtime["name"], diagnostics),
            "version": safe_id(runtime["version"], diagnostics) if "version" in runtime else UNKNOWN,
        },
        "attemptRef": UNKNOWN,
        "execution": {"status": "completed" if completed else UNKNOWN},
        "verification": {"status": UNKNOWN, "observedEvents": sum(e["type"] == "verify" for e in ordered)},
        "authorization": {"status": UNKNOWN},
        "freshness": {
            "status": freshness,
            "lastObservedAt": fmt_time(last) if last else UNKNOWN,
            "ageSeconds": age,
        },
        "actors": [{"actorRef": a, "events": n} for a, n in sorted(actor_counts.items())],
        "edges": {
            "declared": declared_edges(topology_path, subject["name"], diagnostics),
            "observed": [{"from": f, "to": t, "count": n} for (f, t), n in sorted(observed.items())],
        },
        "diagnostics": sorted(diagnostics),
    }


def render_table(view):
    def edges(items, observed):
        if items == UNKNOWN:
            return UNKNOWN
        if not items:
            return "none"
        return ", ".join(
            f"{e['from']}->{e['to']}" + (f" x{e['count']}" if observed else f" ({e['relation']})") for e in items
        )

    actors = view["actors"]
    actor_text = UNKNOWN if actors == UNKNOWN else (", ".join(f"{a['actorRef']}({a['events']})" for a in actors) or "none")
    fresh = view["freshness"]
    return "\n".join([
        f"mode: {view['mode']} (saved trace; not a live feed)  as-of: {view['asOf']}  source: {view['source']['name']}",
        f"run: {view['run']['runRef']}  block: {view['run']['blockRef']}  subject: {view['subject']['name']}",
        f"execution: {view['execution']['status']}",
        f"verification: {view['verification']['status']} (verify events: {view['verification']['observedEvents']})",
        f"authorization: {view['authorization']['status']}",
        f"freshness: {fresh['status']} (last observed: {fresh['lastObservedAt']}, age seconds: {fresh['ageSeconds']})",
        f"actors: {actor_text}",
        f"declared edges: {edges(view['edges']['declared'], False)}",
        f"observed edges: {edges(view['edges']['observed'], True)}",
        f"diagnostics: {', '.join(view['diagnostics']) or 'none'}",
    ])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("trace", type=Path)
    parser.add_argument("--as-of", required=True, help="evaluation time, ISO 8601 with timezone")
    parser.add_argument("--topology", type=Path, help="AgentTopology or ExecutionBaseline YAML for declared edges")
    parser.add_argument("--stale-after-seconds", type=int, help="freshness threshold; without it freshness stays unknown")
    parser.add_argument("--format", choices=["json", "table"], default="json")
    args = parser.parse_args(argv)

    as_of = parse_time(args.as_of)
    if as_of is None:
        print("--as-of must be an ISO 8601 time with a timezone", file=sys.stderr)
        return 2
    if args.stale_after_seconds is not None and args.stale_after_seconds < 0:
        print("--stale-after-seconds must not be negative", file=sys.stderr)
        return 2
    for path in (args.trace, args.topology):
        if path is not None and not path.is_file():
            print(f"not a file: {path.name}", file=sys.stderr)
            return 2

    source = args.trace.name if IDENTIFIER.match(args.trace.name) else UNKNOWN
    trace, problem = load_trace(args.trace)
    if trace is None:
        view = unknown_view(as_of, source, {problem})
    else:
        view = project(trace, as_of, source, args.topology, args.stale_after_seconds)
    print(render_table(view) if args.format == "table" else json.dumps(view, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
