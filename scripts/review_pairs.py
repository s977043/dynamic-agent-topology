"""ID deltas for one prevalidated case/snapshot/repeat block (DAT #370).

Only independently matched oracle IDs enter this calculation. The caller
checks provenance and budgets, and maps unavailable passes to None.
Empty lists mean completed passes with no matches, not zero false positives.
"""


def _union(passes, oracle):
    if passes is None:
        return None
    if not isinstance(passes, list) or len(passes) != 3:
        raise ValueError("expected three pass slots")
    found = set()
    for matches in passes:
        if matches is None:
            continue
        if not isinstance(matches, list) or any(
            not isinstance(item, str) or item not in oracle for item in matches
        ):
            raise ValueError("expected a list of matched oracle IDs")
        found.update(matches)
    return None if None in passes else found


def compare_reviews(a3_passes, b3_passes, oracle, critical):
    """Return A3 minus A1 and B3 minus A3, in that order."""
    if not critical <= oracle or any(
        not isinstance(item, str) or not item.strip() for item in oracle
    ):
        raise ValueError("invalid oracle or critical IDs")
    a3 = _union(a3_passes, oracle)
    b3 = _union(b3_passes, oracle)
    a1 = set(a3_passes[0]) if a3 is not None else None

    def delta(label, before, after):
        if before is None or after is None:
            return {"pair": label, "status": "INCONCLUSIVE", "reason": "missing pass"}
        return {
            "pair": label,
            "status": "COMPLETE",
            "gained": sorted(after - before),
            "lost": sorted(before - after),
            "lost_critical": sorted((before - after) & critical),
            "missed_critical": sorted(critical - after),
            "recall_delta": (len(after) - len(before)) / len(oracle) if oracle else None,
        }

    return delta("A3-A1", a1, a3), delta("B3-A3", a3, b3)
