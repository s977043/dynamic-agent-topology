"""Offline Shadow only. python factory_shadow.py < snapshots.json

Input: list of {pr: GitHub PR REST object, runs: workflow runs for this
HEAD, observations: optional list}. Only supply sanitized observations
from the same change. Use public opaque labels for repo, cohort and cause. Links are consistency
checks, never proof of authenticity. A run list can be incomplete.

Observation fields: repo, head, pr (number), attempt (unique string per
stage), source (reference), stage, ready/start/end (integer seconds on
one clock). Guardrails also accepts cause, level (1..4), reproduced and
counterexample. Observe accepts cohort (task/risk/version/window),
followed and attributable_incident booleans. One outcome per change.
"""
import json
import re
import sys
from collections import defaultdict

STAGES = "Ledger Plan Build Review Guardrails Pipeline Release Observe Control".split()


def identifier(value):
    return isinstance(value, str) and bool(value.strip())


def positive(value):
    return type(value) is int and value > 0


def report(snapshots):
    changes = {}
    revisions = set()
    causes = defaultdict(set)
    veto = set()
    cohorts = defaultdict(lambda: [0, 0, 0])
    for snapshot in snapshots:
        if not isinstance(snapshot["runs"], list) or not isinstance(snapshot.get("observations", []), list):
            raise ValueError("expected lists")
        pr = snapshot["pr"]
        repo = pr["base"]["repo"]["full_name"]
        number = pr["number"]
        head = pr["head"]["sha"]
        key = f"{repo}#{number}"
        if (not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not positive(number) or key in changes
                or not re.fullmatch("[a-f0-9]{40}", head) or head == "0" * 40):
            raise ValueError("invalid or duplicate change")
        if (repo, head) in revisions:
            raise ValueError("ambiguous revision")
        revisions.add((repo, head))
        runs = {}
        for run in snapshot["runs"]:
            rid = run["id"]
            if (not positive(rid) or rid in runs or run["head_sha"] != head
                    or run["repository"]["full_name"] != repo):
                raise ValueError("unrelated or duplicate workflow run")
            conclusion = run.get("conclusion")
            if conclusion not in (None, "success", "failure", "neutral", "cancelled",
                                  "skipped", "timed_out", "action_required",
                                  "stale", "startup_failure"):
                raise ValueError("invalid conclusion")
            runs[rid] = conclusion
        stats = {name: dict(rows=0, valid=0, wait=None, active=None)
                 for name in STAGES}
        changes[key] = dict(head=head, runs=runs, stages=stats)
        seen = set()
        for row in snapshot.get("observations", []):
            stage = row["stage"]
            token = stage, row["attempt"]
            if (stage not in stats or token in seen or not identifier(token[1])
                    or not identifier(row["source"]) or row["head"] != head
                    or row["repo"] != repo or not positive(row["pr"])
                    or row["pr"] != number):
                raise ValueError("bad observation binding")
            seen.add(token)
            s = stats[stage]
            s["rows"] += 1
            times = [row.get(k) for k in ("ready", "start", "end")]
            a, b, c = times
            if all(type(t) is int for t in times) and 0 <= a <= b <= c:
                s["valid"] += 1
                s["wait"] = (s["wait"] or 0) + b - a
                s["active"] = (s["active"] or 0) + c - b
            if stage == "Guardrails":
                level = row.get("level")
                if identifier(row.get("cause")) and (row.get("counterexample") is not False
                                                     or row.get("reproduced") is not True):
                    veto.add((repo, row["cause"]))
                if (identifier(row.get("cause")) and positive(level) and level < 4
                        and row.get("reproduced") is True
                        and row.get("counterexample") is False):
                    causes[repo, row["cause"], level].add(head)
            if stage == "Observe":
                if s["rows"] > 1 or not identifier(row.get("cohort")):
                    raise ValueError("ambiguous outcome")
                counts = cohorts[repo, row["cohort"]]
                incident = row.get("attributable_incident")
                if row.get("followed") is True and type(incident) is bool:
                    counts[0] += 1
                    counts[1] += int(incident)
                else:
                    counts[2] += 1
    return dict(mode="shadow", changes=changes,
                unobserved=sum(not x["stages"]["Observe"]["rows"] for x in changes.values()),
                candidates=[dict(repo=r, cause=c, compare_level=l + 1)
                            for (r, c, l), heads in causes.items() if len(heads) >= 2 and (r, c) not in veto],
                outcomes=[dict(repo=r, cohort=k, followed=n, incidents=i,
                               unknown=u, review_suggested=bool(i))
                          for (r, k), (n, i, u) in cohorts.items()])


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin, object_pairs_hook=unique)
        if not isinstance(data, list):
            raise ValueError
        print(json.dumps(report(data)))
    except (KeyError, TypeError, ValueError, RecursionError):
        sys.exit("invalid shadow snapshot")
