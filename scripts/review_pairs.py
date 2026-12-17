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


def _ids(values):
    if not isinstance(values, list) or any(
        not isinstance(item, str) or not item.strip() for item in values
    ):
        raise ValueError("expected list of IDs")
    return set(values)


def _summary(rows, retained):
    if any(row["status"] != "ok" for row in rows):
        return None
    matches = [item for row in rows for item in row["matches"]]
    found = set(matches)
    kept = None if retained is None else _ids(retained)
    if kept is not None and not kept <= found:
        raise ValueError("aggregate contains unobserved IDs")
    return {
        "falsePositives": len(set().union(*(_ids(r["falsePositives"]) for r in rows))),
        "duplicateRate": (len(matches) - len(found)) / len(matches) if matches else None,
        "aggregationLoss": sorted(found - kept) if kept is not None else None,
    }


def measure(rows, oracle, critical, retained):
    """Measure a single aligned block. A1 never adds a physical execution."""
    from compare_paired_blocks import EVALUATION_SCHEMA, schema_validator, total_tokens

    validator = schema_validator(EVALUATION_SCHEMA)
    if set(rows) != {"A3", "B3"} or any(len(group) != 3 for group in rows.values()):
        raise ValueError("expected A3 and B3 with three slots each")
    refs, runs = set(), set()
    controls = None
    costs, tokens, attempts = [], [], []
    matches = {"A3": [], "B3": []}
    for condition, group in rows.items():
        for index, row in enumerate(group, 1):
            status = row["status"]
            ref = row.get("executionRef")
            if status not in {"ok", "timeout", "failed", "missing", "uncertain"}:
                raise ValueError("unknown status")
            if status != "missing" or ref is not None:
                if not isinstance(ref, str) or not ref.strip() or ref in refs:
                    raise ValueError("invalid or reused executionRef")
                refs.add(ref)
            elif row.get("costMicros") is not None or row.get("evaluation") is not None:
                raise ValueError("unattributed execution data")
            attempts.append((condition, index, ref, status))
            cost = row.get("costMicros")
            if cost is not None and (type(cost) is not int or cost < 0):
                raise ValueError("invalid costMicros")
            costs.append(cost)
            evaluation = row.get("evaluation")
            if evaluation is not None:
                if not validator.is_valid(evaluation):
                    raise ValueError("invalid RunEvaluation")
                meta = evaluation["metadata"]
                if (meta["condition"] != condition or meta["runId"] in runs
                        or not all(value.strip() for value in meta.values())):
                    raise ValueError("invalid run identity")
                runs.add(meta["runId"])
                key = (meta["experiment"], meta["scenario"], meta["blockId"],
                       evaluation["executionContext"])
                if controls is not None and controls != key:
                    raise ValueError("block or execution context mismatch")
                controls = key
            tokens.append(total_tokens(evaluation) if evaluation is not None else None)
            if status == "ok" and (evaluation is None or evaluation["verdict"] == "inconclusive"
                                   or row.get("matches") is None):
                raise ValueError("missing or inconclusive evaluation")
            matches[condition].append(row["matches"] if status == "ok" else None)

    pairs = compare_reviews(matches["A3"], matches["B3"], oracle, critical)
    groups = dict(rows, A1=rows["A3"][:1])
    return {
        "pairs": pairs, "attempts": attempts,
        "tokens": sum(tokens) if None not in tokens else None,
        "costMicros": sum(costs) if None not in costs else None,
        **{key: _summary(group, retained.get(key)) for key, group in groups.items()},
    }
