"""Offline allocation only. Never dispatch workers or expose the key."""
import random


def allocate(key):
    if len(key) != 12 or any(type(v["defect"]) is not bool for v in key.values()):
        raise ValueError("expected twelve labelled items")
    rng = random.Random(506)
    positives = sorted(k for k in key if key[k]["defect"])
    controls = sorted(set(key) - set(positives))
    if len(controls) != 4:
        raise ValueError("expected four controls")
    rng.shuffle(positives)
    rng.shuffle(controls)
    blocks = []
    for order in ("ABCD", "BDAC", "CADB", "DCBA"):
        for case in (positives.pop(), controls.pop(), positives.pop()):
            blocks.append([(case, arm, key[case]["defect"]) for arm in order])
    rng.shuffle(blocks)
    return [row for block in blocks for row in block]


def ready(caps, observed):
    """Check numeric smoke counters only, not authority to start."""
    fields = {"tokens", "cost", "seconds", "cpu_seconds", "rss_bytes"}
    return (set(caps) == set(observed) == fields and
            all(type(x) in (int, float) and 0 <= x <= 1e30
                for x in (*caps.values(), *observed.values())) and
            all(0 <= observed[k] <= caps[k] and caps[k] > 0 for k in fields)
            and all(observed[k] > 0 for k in fields - {"cost"}))
