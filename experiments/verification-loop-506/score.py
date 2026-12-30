"""Offline, post-adjudication, shadow-only scoring. Input order is frozen by host."""
from math import comb, isfinite, fsum

ARMS = 'ABCD'


def mcnemar(gain, loss):
    """Exact conditional two-sided binomial test on discordant pairs."""
    n = gain + loss
    return min(1., 2 * sum(comb(n, j) for j in range(min(gain, loss)+1)) / 2**n)


def _lower(k, n):
    if not k:
        return 0.
    lo, hi = 0., 1.
    for _ in range(60):
        p = (lo + hi) / 2
        tail = sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1))
        if tail < .025:
            lo = p
        else:
            hi = p
    return hi


def interval(k, n):
    return [_lower(k,n), 1-_lower(n-k,n)] if n else None


def _amount(x):
    return type(x) in (int,float) and 0 <= x <= 1e30


def score(schedule, rows, budget):
    """flagged denotes a verified detection on defects or false alarm on controls."""
    if not isinstance(budget,dict) or set(budget) != {'tokens','seconds','cost','cpu_seconds','rss_bytes'} or not all(
        isinstance(k,str) and k.strip() and _amount(v) and v > 0 for k,v in budget.items()
    ):
        raise ValueError('unfrozen or invalid budget')
    truth, outcomes = {}, {}
    for c,a,d in schedule:
        if (not isinstance(c,str) or not c.strip() or a not in tuple(ARMS)
                or type(d) is not bool or truth.setdefault(c,d) != d or (c,a) in outcomes):
            raise ValueError('invalid plan')
        outcomes[c,a] = None
    if len(truth)!=12 or sum(truth.values())!=8 or len(outcomes)!=48:
        raise ValueError('expected 8 defects and 4 controls across four arms')
    actual = {}
    for row in rows:
        key = row.get('case'),row.get('arm')
        if key not in outcomes or key in actual:
            raise ValueError('unexpected or duplicate trial')
        status, flag, usage = row.get('status'),row.get('flagged'),row.get('usage')
        if status not in ('ok','timeout','missing','failed'):
            raise ValueError('invalid status')
        if (type(flag) is not bool if status=='ok' else flag is not None):
            raise ValueError('invalid verdict')
        if not (usage is None and status!='ok'):
            if not isinstance(usage,dict) or usage.keys()!=budget.keys() or any(
                not _amount(usage[k]) or (status=='ok' and k!='cost' and not usage[k]) or usage[k]>cap for k,cap in budget.items()
            ):
                raise ValueError('usage missing, invalid or over budget')
        outcomes[key], actual[key] = flag,row

    defects = [c for c in truth if truth[c]]
    arms = {}
    for a in ARMS:
        misses = sum(outcomes[c,a] is not True for c in defects)
        controls = [outcomes[c,a] for c in truth if not truth[c]]
        fp, unknown = controls.count(True),controls.count(None)
        used = [r['usage'] for (c,arm),r in actual.items() if arm==a and r.get('usage')]
        arms[a] = dict(miss_upper=misses, miss_rate=misses/8, ci95=interval(misses,8),
                       false_positive=fp, unknown_controls=unknown, fp_upper=fp+unknown,
                       fp_ci95=interval(fp,4-unknown), measured=len(used),
                       measured_sums=None if not used else {k:fsum(u[k] for u in used) for k in budget})

    def paired(cases):
        gain = [c for c in cases if not outcomes[c,'A'] and outcomes[c,'D']]
        loss = [c for c in cases if outcomes[c,'A'] and not outcomes[c,'D']]
        return dict(n=len(cases), gain=gain, loss=loss,
                    delta=(len(loss)-len(gain))/len(cases) if cases else None,
                    p_exact=mcnemar(len(gain),len(loss)) if cases else None)

    missing = [(c,a,actual.get((c,a),{}).get('status','absent'))
               for (c,a),v in outcomes.items() if v is None]
    both = [c for c in defects if None not in (outcomes[c,'A'],outcomes[c,'D'])]
    return dict(complete=not missing, missing=missing, arms=arms,
                sensitivity=paired(both), **paired(defects))
