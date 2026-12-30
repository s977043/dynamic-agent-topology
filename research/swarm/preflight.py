"""Public synthetic schedule only. Never use these IDs for blinded trials."""
from collections import Counter
from itertools import pairwise

from shadow import Event, Replay


def preflight():
    orders = ("ABCD", "BDAC", "CADB", "DCBA")
    if any(len(set(column)) != 4 for column in zip(*orders)):
        raise ValueError("position imbalance")
    if len(Counter(pair for row in orders for pair in pairwise(row))) != 12:
        raise ValueError("carryover imbalance")
    runs = set()
    cuts = 0
    for task in range(1, 13):
        for pos, arm in enumerate(orders[(task - 1) % 4]):
            run = 4 * (task - 1) + pos + 1
            runs.add((task, arm))
            scope = (run, 1, task, arm)
            s = Replay(*scope)

            def emit(kind, actor, parent=0):
                seq = len(s.log) + 1
                if not s.append(Event(run, 1, task, seq, actor, kind, parent=parent)):
                    raise ValueError("unexpected rejection")
                return seq

            if arm in "CD":
                emit("claim", 1)
                emit("claim", 2)
                emit("release", 2)
            origin = emit("report", 1)
            forwarded = emit("forward", 2, origin)
            emit("midpoint", 0)
            emit("adopt", 3, forwarded)
            emit("correct", 1, origin)
            if task % 2:
                emit("adopt", 4, forwarded)
            for i in range(len(s.log) + 1):
                prefix = Replay(*scope)
                for e in s.log[:i]:
                    if not prefix.append(e):
                        raise ValueError("invalid prefix")
                saved = prefix.checkpoint()
                other = "C" if arm == "D" else "D"
                try:
                    Replay(run, 1, task, other, saved)
                except ValueError:
                    pass
                else:
                    raise ValueError("cross-arm resume")
                restored = Replay(*scope, saved)
                for e in s.log[i:]:
                    if not restored.append(e):
                        raise ValueError("resume failed")
                expected = ({origin}, {origin} if task % 2 else set())
                if (restored.log != s.log or restored.owners != s.owners
                        or restored.notice != s.notice or restored.audit({origin}) != expected):
                    raise ValueError("replay divergence")
                cuts += 1
    if len(runs) != 48:
        raise ValueError("missing arm")
    print(f"synthetic slots={len(runs)} replay cuts={cuts}")


if __name__ == "__main__":
    preflight()
