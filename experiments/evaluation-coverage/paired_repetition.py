"""Compare k=3 trial success rates by resampling complete case pairs."""

import argparse
import json
from pathlib import Path
import random
from statistics import mean, quantiles

RESAMPLES = 10_000
SEED = 481


def compare(cases):
    differences = {}
    excluded = {}
    seen = set()
    for row in cases:
        case = row["case"]
        if not isinstance(case, str) or not case or case in seen:
            raise ValueError(f"invalid or duplicate case ID: {case!r}")
        seen.add(case)
        missing = []
        for arm in ("baseline", "candidate"):
            outcomes = row.get(arm)
            if outcomes is None:
                missing.append(arm)
                continue
            if not isinstance(outcomes, list) or len(outcomes) != 3 or any(
                value is not None and type(value) is not bool for value in outcomes
            ):
                raise ValueError(f"{case}/{arm}: expected three boolean or null outcomes")
            if None in outcomes:
                missing.append(arm)
        if missing:
            excluded[case] = missing
        else:
            differences[case] = (sum(row["candidate"]) - sum(row["baseline"])) / 3

    values = [differences[case] for case in sorted(differences)]
    interval = None
    reason = None
    if len(values) < 2:
        reason = "fewer than two complete case pairs"
    else:
        rng = random.Random(SEED)
        draws = [mean(rng.choices(values, k=len(values))) for _ in range(RESAMPLES)]
        percentiles = quantiles(draws, n=40, method="inclusive")
        interval = [percentiles[0], percentiles[-1]]

    return {
        "planned_cases": len(seen),
        "complete_pairs": len(values),
        "excluded_missing_arms": dict(sorted(excluded.items())),
        "case_differences": dict(sorted(differences.items())),
        "mean_difference": mean(values) if values else None,
        "bootstrap_95_percent_interval": interval,
        "interval_unavailable_reason": reason,
        "seed": SEED,
        "resamples": RESAMPLES,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        cases = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(cases, list):
            raise ValueError("expected a JSON array of case pairs")
        print(json.dumps(compare(cases), indent=2))
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        parser.exit(2, f"Paired repetition error: {exc}\n")
