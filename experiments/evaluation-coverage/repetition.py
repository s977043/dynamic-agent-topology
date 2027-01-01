"""Synthetic k=3 reference calculation for issue #481."""

import json


def summarize(cases):
    complete = []
    missing = []
    for name, outcomes in cases.items():
        if len(outcomes) != 3 or any(
            outcome is not None and type(outcome) is not bool for outcome in outcomes
        ):
            raise ValueError(f"{name}: expected three boolean or null outcomes")
        if None in outcomes:
            missing.append({
                "case": name,
                "missingTrials": outcomes.count(None),
                "reason": "incomplete repetition",
            })
        else:
            complete.append(sum(outcomes))

    def rate(numerator, denominator):
        return {
            "numerator": numerator,
            "denominator": denominator,
            "value": numerator / denominator if denominator else None,
            "reason": None if denominator else "no complete cases",
        }

    count = len(complete)
    return {
        "plannedCases": len(cases),
        "completeCases": count,
        "missingCases": missing,
        "anySuccess": rate(sum(n > 0 for n in complete), count),
        "allSuccess": rate(complete.count(3), count),
        "mixed": rate(sum(0 < n < 3 for n in complete), count),
        "trialSuccess": rate(sum(complete), 3 * count),
    }


if __name__ == "__main__":
    fixture = {
        "111": (True, True, True),
        "110": (True, True, False),
        "000": (False, False, False),
        "missing": (True, False, None),
    }
    print(json.dumps(summarize(fixture), indent=2))
