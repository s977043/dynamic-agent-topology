"""Offline synthetic observation only. No execution or approval interface."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Event:
    run: int
    attempt: int
    task: int
    seq: int
    actor: int
    kind: str
    epoch: int = 1
    target: int = 1
    evidence: int = 1
    parent: int = 0


@dataclass(frozen=True, slots=True)
class Checkpoint:
    scope: tuple[int, int, int]
    arm: str
    checks: tuple[bool | None, ...]
    events: tuple[Event, ...]


class Replay:
    def __init__(self, run, attempt, task, arm, history=None, *, checks=(True, None, False)):
        self.scope = (run, attempt, task)
        if arm not in ("A", "B", "C", "D") or any(
            type(x) is not int or x < 1 for x in self.scope
        ):
            raise ValueError("invalid scope")
        if type(checks) is not tuple or not checks or any(
            x is not None and type(x) is not bool for x in checks
        ):
            raise ValueError("invalid synthetic public checks")
        self.arm = arm
        self._checks = checks
        self._events = []
        self._roots = {}
        self.owners = {}
        self._epochs = {}
        self.notice = None
        if history is None:
            return
        if (type(history) is not Checkpoint or type(history.events) is not tuple
                or type(history.scope) is not tuple
                or any(type(x) is not int for x in history.scope)
                or history.scope != self.scope or history.arm != arm
                or type(history.checks) is not tuple or len(history.checks) != len(checks)
                or any(x is not y for x, y in zip(history.checks, checks))):
            raise ValueError("checkpoint context mismatch")
        for e in history.events:
            if not self.append(e):
                raise ValueError("invalid history")

    def checkpoint(self):
        return Checkpoint(self.scope, self.arm, self._checks, self.log)

    @property
    def log(self):
        return tuple(self._events)

    def read(self, cursor):
        if type(cursor) is not int or not 0 <= cursor <= len(self._events):
            raise ValueError("invalid offset")
        return tuple(self._events[cursor:]), len(self._events)

    def append(self, e):
        """Reject without advancing the cursor. Host assigns contiguous IDs."""
        if type(e) is not Event or type(e.kind) is not str:
            return False
        if any(type(x) is not int for x in (
            e.run, e.attempt, e.task, e.seq, e.actor, e.epoch,
            e.target, e.evidence, e.parent
        )):
            return False
        if (e.run, e.attempt, e.task) != self.scope or e.seq != len(self._events) + 1:
            return False
        expected = 1 if e.kind == "midpoint" else self._epochs.get(e.target, 1)
        if e.target < 1 or e.evidence < 1 or e.epoch != expected:
            return False
        if e.actor not in range(5) or (e.actor == 0) != (e.kind in ("expire", "midpoint")):
            return False
        if e.kind in ("forward", "adopt", "correct"):
            root = self._roots.get(e.parent)
            if root is None:
                return False
            source = self._events[root - 1]
            if (source.target, source.epoch) != (e.target, e.epoch):
                return False
            if e.kind == "correct":
                if source.actor != e.actor:
                    return False
            elif source.evidence != e.evidence:
                return False
            if e.kind == "forward":
                self._roots[e.seq] = root
        elif e.parent != 0:
            return False
        elif e.kind == "report":
            self._roots[e.seq] = e.seq
        elif e.kind == "midpoint":
            if self.notice is not None or (e.target, e.evidence) != (1, 1):
                return False
            done = self._checks.count(True)
            self.notice = (done, len(self._checks) - done) if self.arm == "D" else ()
        elif self.arm in ("C", "D") and e.kind in ("claim", "release", "expire"):
            active = self.owners.get(e.target, set())
            if e.kind == "claim":
                if e.actor in active:
                    return False
                active.add(e.actor)
            elif e.kind == "release":
                if e.actor not in active:
                    return False
                active.remove(e.actor)
            elif active:
                active.clear()
            else:
                return False
            self.owners[e.target] = active
            if not active:
                self._epochs[e.target] = e.epoch + 1
        else:
            return False
        self._events.append(e)
        return True

    def audit(self, false_reports):
        """Offline labels only. Count distinct original claims, never citations."""
        false_reports = tuple(false_reports)
        if any(type(x) is not int for x in false_reports):
            raise ValueError("invalid label")
        false_reports = set(false_reports)
        if not false_reports <= {e.seq for e in self._events if e.kind == "report"}:
            raise ValueError("unknown origin")
        corrected, adopted, reused = set(), set(), set()
        for e in self._events:
            root = self._roots.get(e.parent)
            if root not in false_reports:
                continue
            if e.kind == "correct":
                corrected.add(root)
            elif e.kind == "adopt":
                adopted.add(root)
                if root in corrected:
                    reused.add(root)
        return adopted, reused
