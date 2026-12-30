"""Offline accounting only. Host authenticates per-attempt records and caps."""


def counter(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected a nonnegative integer")
    return value


def usage(events):
    """One ephemeral CLI invocation, exactly one completed turn."""
    turns = [event for event in events if event.get("type", "").startswith("turn.")]
    if [event["type"] for event in turns] != ["turn.started", "turn.completed"]:
        raise ValueError("incomplete or repeated turn")
    data = turns[1].get("usage") or {}
    known = {"input_tokens", "output_tokens", "cached_input_tokens",
             "reasoning_output_tokens", "cache_write_input_tokens"}
    if not isinstance(data, dict) or set(data) - known:
        raise ValueError("unrecognized usage schema")
    inputs = counter(data.get("input_tokens"))
    outputs = counter(data.get("output_tokens"))
    if (not inputs or not outputs or counter(data.get("cached_input_tokens", 0)) > inputs
            or counter(data.get("reasoning_output_tokens", 0)) > outputs
            or counter(data.get("cache_write_input_tokens", 0))):
        raise ValueError("unsupported or inconsistent token breakdown")
    return inputs + outputs


def totals(records, expected, billed):
    """Keys are unique invocation IDs including helpers. Cost in fixed minor units."""
    if (isinstance(expected, str) or len(expected) != len(set(expected))
            or any(not isinstance(i, str) or not i.strip() for i in expected)):
        raise ValueError("invalid expected IDs")
    if not expected or set(records) != set(expected) or set(billed) - set(records):
        raise ValueError("invocation mismatch")
    tokens = sum(usage(events) for events in records.values())
    charges = [counter(amount) for amount in billed.values()]
    cost = sum(charges) if len(charges) == len(records) else None
    return {"tokens": tokens, "cost": cost}
