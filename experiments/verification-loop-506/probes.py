"""Shadow observations only. Caller verifies provenance, SHA, run and model scope."""
from math import isfinite


def _label(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip().casefold() not in {
        'unknown', 'unavailable', 'n/a', 'none'
    }


def _paired(base, head, valid):
    return (isinstance(base, dict) and isinstance(head, dict) and bool(base)
            and base.keys() == head.keys()
            and all(_label(k) and valid(base[k]) and valid(head[k]) for k in base))


def mutations(base, head):
    """Maps of mutant ID to killed (bool), restricted to comparable valid mutants."""
    if not _paired(base, head, lambda x: type(x) is bool):
        return {'status':'unknown'}
    lost = sorted(k for k in base if base[k] and not head[k])
    gained = sorted(k for k in base if not base[k] and head[k])
    return {'status':'different' if lost or gained else 'same', 'lost':lost, 'gained':gained}


def speed(base_ms, head_ms, base, head):
    """Report speed ratio only for the same observed, fully passing checks."""
    if not all(type(x) in (int, float) and 0 < x <= 1e15 and isfinite(x)
               for x in (base_ms, head_ms)):
        return {'status':'unknown'}
    if not _paired(base, head, lambda x: x in ('PASS','FAIL','SKIP','NOT_RUN')):
        return {'status':'unknown'}
    if base != head:
        return {'status':'different'}
    if any(v != 'PASS' for v in base.values()):
        return {'status':'unknown'}
    ratio = base_ms / head_ms
    return {'status':'same', 'ratio':ratio} if isfinite(ratio) and ratio > 0 else {'status':'unknown'}


def qa(author, reviewer, result, artifact):
    """Caller supplies authenticated canonical IDs and a verified artifact reference."""
    if (not all(map(_label, (author, reviewer, artifact)))
            or author.strip().casefold() == reviewer.strip().casefold()
            or result not in ('PASS','FAIL')):
        return {'status':'unknown'}
    return {'status':'observed', 'result':result}


def transitions(model, implementation):
    """Single matched replay of ordered (before, action, after) labels."""
    for trace in (model, implementation):
        if not isinstance(trace, (tuple, list)) or not trace:
            return {'status':'unknown'}
        for i, step in enumerate(trace):
            if (not isinstance(step, (tuple, list)) or len(step) != 3
                    or not all(map(_label, step)) or (i and trace[i-1][2] != step[0])):
                return {'status':'unknown'}
    if len(model) != len(implementation):
        return {'status':'unknown'}
    if model[0][0] != implementation[0][0] or any(x[1] != y[1] for x,y in zip(model,implementation)):
        return {"status":"unknown"}
    for i, (expected, actual) in enumerate(zip(model, implementation)):
        if expected[1] != actual[1]:
            return {'status':'unknown'}
        if tuple(expected) != tuple(actual):
            return {'status':'different', 'index':i}
    return {'status':'same'}
