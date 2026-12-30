"""Serial offline reservation ledger. Never launches workers or grants permission."""
import hashlib
import json
from threading import Lock

FIELDS = {"tokens", "seconds", "cpu_seconds", "rss_bytes"}


def label(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("missing or ambiguous identifier")
    return value


def context(model, effort, instructions, tools, fixture):
    """Fingerprint the common input. Treatment is pinned separately."""
    if not isinstance(tools, list) or len(set(tools)) != len(tools):
        raise ValueError("expected ordered tool specifications")
    parts = [label(x) for x in (model, effort, instructions, fixture, *tools)]
    return hashlib.sha256(json.dumps(parts, ensure_ascii=True).encode()).hexdigest()


def native_usage(response, thread):
    """Return native usage in micro-USD, never the incremental invoice."""
    label(thread)
    row = response.get("threadUsage")
    if row is None:
        return None
    if row.get("threadId") != thread:
        raise ValueError("wrong thread")
    value = row.get("nativeUsageUsdMicros")
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError("invalid native usage")
    return value


def checked(values, ceiling):
    if set(values) != FIELDS or any(type(v) is not int or not 0 < v <= ceiling[k]
                                    for k, v in values.items()):
        raise ValueError("invalid or excessive reservation/usage")
    return dict(values)


class Trial:
    """One instance per trial, single process. No refunds, retries or resumption."""

    def __init__(self, trial, fingerprint, caps):
        self._trial = label(trial)
        self._context = label(fingerprint)
        self._left = checked(caps, dict.fromkeys(FIELDS, 10**18))
        self._slots = {}
        self._used = {}
        self._lock = Lock()
        self._held = False
        if len(fingerprint) != 64 or any(c not in "0123456789abcdef" for c in fingerprint):
            raise ValueError("invalid context digest")

    def reserve(self, invocation, fingerprint, request):
        with self._lock:
            if self._held:
                raise ValueError("trial held")
            if label(invocation) in self._slots or fingerprint != self._context:
                raise ValueError("duplicate invocation or context drift")
            slot = checked(request, self._left)
            self._slots[invocation] = slot
            for key in FIELDS:
                self._left[key] -= slot[key]

    def record(self, trial, invocation, usage, extra_charge):
        with self._lock:
            if self._held:
                raise ValueError("trial held")
            self._held = True
            if trial != self._trial or invocation not in self._slots or invocation in self._used:
                raise ValueError("unmatched receipt")
            if type(extra_charge) is not int or extra_charge != 0:
                raise ValueError("expected verified zero incremental charge")
            self._used[invocation] = checked(usage, self._slots[invocation])
            self._held = False

    def summary(self):
        with self._lock:
            complete = not self._held and bool(self._slots) and self._slots.keys() == self._used.keys()
            return dict(held=self._held, cost=0 if complete else None, remaining=self._left.copy(),
                        pending=sorted(self._slots.keys() - self._used.keys()))
