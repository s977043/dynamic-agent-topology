"""Reproduce the synthetic #484 experiment. No external input or write access."""
import hashlib
import json
import math
import random
from pathlib import Path

RAW = Path(__file__).with_name("contract.json").read_bytes()
PIN = "8477f3288d33c82eb559fcbfc3c2a47b073dccb5ef5fd2ef4693086033ee9c23"
if hashlib.sha256(RAW).hexdigest() != PIN:
    raise ValueError("contract changed")
C = json.loads(RAW)
SNAPSHOT = 'faf730d0507b7e225f1d37c40269f85a205ddafb85783f3d02e4f5ff1fdf9fb4'


def holm(values):
    if not values or any(type(p) not in (int, float) or not 0 <= p <= 1 for p in values):
        raise ValueError("invalid p")
    result = [False] * len(values)
    for rank, i in enumerate(sorted(range(len(values)), key=values.__getitem__)):
        if values[i] > C["alpha"] / (len(values) - rank):
            break
        result[i] = True
    return result


def plan():
    return [f"F1-{i:02}-{arm}-1" for i in range(C["cases"]) for arm in C["arms"]]


def sample():
    rows = []
    for i, key in enumerate(plan()):
        arm = key.split("-")[2]
        parent = None
        for n, state in enumerate((["failed","interrupted","rejected"][i:i+1] + ["done"])):
            meta = dict(run="synthetic-484", case=i//4, arm=arm, repeat=1,
                        candidate=arm+"-v1", scorer=C["scorer"], slot=key,
                        attempt=f"{key}.{n}", parent=parent)
            rows.append(dict(meta, event="start"))
            score = int(arm=="B" or (arm=="C" and i//4<6) or (arm=="D" and i//4<2))
            rows.append(dict(meta, event=state, cost=1, evidence="fixture/"+meta["attempt"],
                             score=score if state=="done" else None))
            parent = meta["attempt"]
    return rows


def digest(rows):
    data = json.dumps(rows, sort_keys=True, allow_nan=False, separators=(",",":"))
    return hashlib.sha256(data.encode()).hexdigest()


def problems(rows):
    if type(rows) is not list:
        return {"format"}
    errors = set()
    pending, previous, completed, seen = {}, {}, set(), set()
    expected = set(plan())
    for row in rows:
        if type(row) is not dict or any(type(row.get(k)) is not str
                                        for k in ("slot","attempt","event","arm")):
            return {"format"}
        slot, attempt = row["slot"], row["attempt"]
        if slot not in expected:
            errors.add("unknown")
            continue
        _, case, arm, _ = slot.split("-")
        if (row.get("case"), row["arm"], row.get("candidate"), row.get("run"),
            row.get("repeat"), row.get("scorer")) != (
                int(case), arm, arm+"-v1", "synthetic-484", 1, C["scorer"]):
            errors.add("identity")
        if row["event"] == "start":
            if attempt in seen or slot in pending or slot in completed:
                errors.add("duplicate")
            parent = previous.get(slot)
            if row.get("parent") != parent or attempt != slot+"."+str(0 if parent is None else
                    int(parent.rsplit(".",1)[1])+1):
                errors.add("lineage")
                continue
            pending[slot] = row
            seen.add(attempt)
        else:
            start = pending.pop(slot, None)
            if not start or any(row.get(k) != v for k,v in start.items() if k != "event"):
                errors.add("lineage")
                continue
            previous[slot] = attempt
            if row["event"] == "done":
                completed.add(slot)
            elif row["event"] not in ("failed","interrupted","rejected"):
                errors.add("unknown")
    if pending or completed != expected:
        errors.add("missing")
    return errors


def audit(rows):
    # Independent snapshot of the known synthetic event stream, including retries.
    try:
        return not problems(rows) and digest(rows) == SNAPSHOT
    except (TypeError, ValueError):
        return False


def paired(diffs):
    n = sum(x != 0 for x in diffs)
    k = min(diffs.count(1), diffs.count(-1))
    p = min(1., 2 * sum(math.comb(n,i) for i in range(k+1)) / 2**n)
    # Simultaneous conservative Hoeffding intervals for bounded paired differences.
    width = math.sqrt(2*math.log(6/C["alpha"])/len(diffs))
    mean = sum(diffs)/len(diffs)
    return dict(effect=mean, interval=[max(-1,mean-width), min(1,mean+width)], p=p)


def run(rows):
    if not audit(rows):
        return {"status":"insufficient"}
    done = {r["slot"]:r for r in rows if r["event"]=="done"}
    if set(done) != set(plan()):
        return {"status":"insufficient"}
    scores = [done[key]["score"] for key in plan()]
    tests = [paired([x-y for x,y in zip(scores[j::4],scores[::4])]) for j in (1,2,3)]
    for t, decision in zip(tests, holm([t["p"] for t in tests])):
        t["reject_null"] = decision
    return dict(version=C["version"], scope=C["scope"], status="complete", pin=PIN,
                snapshot=SNAPSHOT, tests=tests, cost=sum(r.get("cost",0) for r in rows),
                attempts=[done[key]["attempt"] for key in plan()])


def simulate():
    rng = random.Random(C["seed"])
    counts = dict(raw=0, independent=0, correlated=0, partial_false=0, power=0)
    for _ in range(C["simulations"]):
        a,b,c = (rng.random() for _ in range(3))
        counts["raw"] += min(a,b,c) <= C["alpha"]
        counts["independent"] += any(holm([a,b,c]))
        counts["correlated"] += any(holm([a,a,b]))
        reject = holm([a,b,c**5])
        counts["partial_false"] += any(reject[:2])
        counts["power"] += reject[2]
    return {k:v/C["simulations"] for k,v in counts.items()}


if __name__ == "__main__":
    print(json.dumps(run(sample()), sort_keys=True))
