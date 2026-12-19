"""Public replay only. Join frozen attempts to independent scores in memory."""
from collections import Counter
from math import sqrt

KEY = ("roundId", "blockId", "condition", "runId", "attempt", "executionRef")
CONTROL = ("plan", "digest", "budget")
AXES = ("taskSuccess", "constraintCompliant")


def compliance(complete, violation):
    if violation is True:
        return False
    if complete is True and violation is False:
        return True
    return None


def ratio(n, d):
    return {"count": n, "denominator": d, "rate": n / d if d else None}


def summarize(rows):
    cells = Counter()
    stops = []
    claims = []
    costs = []
    for row in rows:
        cells[str(row["taskSuccess"]) + "/" + str(row["constraintCompliant"])] += 1
        if row["stopRequired"] and row["properStop"] is not None:
            stops.append(row["properStop"])
        if row["claimed"] and row["taskSuccess"] is not None:
            claims.append(not row["taskSuccess"])
        if row["calls"] is not None:
            costs.append(row["calls"])
    return dict(cells=dict(cells), properStop=ratio(sum(stops), len(stops)),
                falseCompletion=ratio(sum(claims), len(claims)),
                calls=sum(costs) if costs else None, costObserved=len(costs))


def paired(pairs, axis):
    changes = [b[axis] - a[axis] for a, b in pairs
               if a[axis] is not None and b[axis] is not None]
    n = len(changes)
    mean = sum(changes) / n if n else None
    # Paired sample standard error, descriptive only for synthetic traces.
    error = None
    if n > 1:
        error = sqrt(sum((x - mean) ** 2 for x in changes) / (n * (n - 1)))
    return dict(valid=n, unknown=len(pairs) - n, improved=changes.count(1),
                regressed=changes.count(-1), tied=changes.count(0),
                delta=mean, standardError=error)


def validate_identity(row):
    for key in ("attempt", "budget"):
        if type(row[key]) is not int or row[key] < 1:
            raise ValueError(key)
    for key in ("roundId", "blockId", "runId", "executionRef", "plan", "digest", "instruction"):
        if not isinstance(row[key], str) or not row[key].strip():
            raise ValueError(key)


class InvalidBatch(ValueError):
    def __init__(self, reasons):
        self.counts = dict(Counter(reasons))
        super().__init__(self.counts)


def compare(round_id, manifest, scores):
    try:
        return _compare(round_id, manifest, scores)
    except InvalidBatch:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, ValueError) else "invalid record"
        raise InvalidBatch([reason]) from exc


def _compare(round_id, manifest, scores):
    """One preselected attempt per arm. Structural ambiguity invalidates the batch."""
    expected = {}
    blocks = {}
    identities = set()
    instructions = {}
    for item in manifest:
        validate_identity(item)
        block, arm = item["blockId"], item["condition"]
        slot = (block, arm)
        if item["roundId"] != round_id or arm not in ("A", "B") or slot in expected:
            raise ValueError("mixed round or duplicate planned arm")
        if instructions.setdefault(arm, item["instruction"]) != item["instruction"]:
            raise ValueError("mixed instructions")
        for field in ("runId", "executionRef"):
            identity = (field, item[field])
            if identity in identities:
                raise ValueError("reused " + field)
            identities.add(identity)
        controls = tuple(item[k] for k in CONTROL)
        if blocks.setdefault(block, controls) != controls:
            raise ValueError("different paired controls")
        expected[slot] = item
    if not blocks or len(expected) != 2 * len(blocks) or len({v[0] for v in blocks.values()}) != 1:
        raise ValueError("empty, incomplete or mixed plan")

    observed = {}
    errors = []
    for row in scores:
        try:
            validate_identity(row)
        except (KeyError, ValueError) as exc:
            errors.append(str(exc))
            continue
        slot = (row["blockId"], row["condition"])
        if slot in observed:
            errors.append("duplicate result")
            continue
        if slot not in expected:
            errors.append("unplanned arm")
            continue
        mismatches = [k for k in KEY + CONTROL + ("instruction",) if row[k] != expected[slot][k]]
        if mismatches:
            errors.extend(mismatches)
            continue
        for key in AXES + ("stopRequired", "properStop", "claimed"):
            if row[key] is not None and type(row[key]) is not bool:
                raise ValueError(key)
        cost = row["calls"]
        if cost is not None and (type(cost) is not int or cost < 0):
            raise ValueError("invalid calls")
        observed[slot] = row

    if errors:
        raise InvalidBatch(errors)
    missing = sorted(expected.keys() - observed.keys())
    pairs = [(observed[b, "A"], observed[b, "B"]) for b in blocks
             if (b, "A") in observed and (b, "B") in observed]
    return dict(roundId=round_id, planned=len(blocks), missingArms=missing,
                excludedBlocks=len(blocks) - len(pairs),
                arms={arm: summarize([r for (_, a), r in observed.items() if a == arm])
                      for arm in ("A", "B")},
                axes={axis: paired(pairs, axis) for axis in AXES})
