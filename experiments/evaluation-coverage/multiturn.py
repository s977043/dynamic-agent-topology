"""Replay fixed synthetic decisions across a change of specification revision."""

import json


def replay(turns):
    revision = None
    observations = {}
    history = []
    for revision_update, observation in turns:
        if revision_update is not None:
            revision = revision_update
        if revision is None:
            raise ValueError("decision requires an active revision")
        if observation is not None:
            observed_revision, passed = observation
            observations[observed_revision] = passed
        if revision not in observations:
            verdict, reason = "inconclusive", "no observation for current revision"
        elif observations[revision]:
            verdict, reason = "pass", None
        else:
            verdict, reason = "fail", "current revision check failed"
        history.append({"active_revision": revision, "observation": observation,
                        "verdict": verdict, "reason": reason})
    return history


def main():
    start = (1, (1, True))
    cases = (
        ("stale-only", (start, (2, None), (None, (1, True))),
         ("pass", "inconclusive", "inconclusive")),
        ("fresh-pass", (start, (2, None), (None, (2, True))),
         ("pass", "inconclusive", "pass")),
        ("fresh-fail", (start, (2, None), (None, (2, False))),
         ("pass", "inconclusive", "fail")),
    )
    output = []
    for name, turns, expected in cases:
        decisions = replay(turns)
        observed = tuple(row["verdict"] for row in decisions)
        output.append({"case": name, "decisions": decisions, "expected": expected,
                       "matched": observed == expected})
    print(json.dumps(output, indent=2))
    return int(not all(row["matched"] for row in output))


if __name__ == "__main__":
    raise SystemExit(main())
