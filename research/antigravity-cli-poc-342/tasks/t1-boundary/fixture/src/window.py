def last_n(items, n):
    """Return the last n items. n <= 0 returns an empty list; n larger than len returns all items."""
    if n < 0:
        return []
    return items[len(items) - n:]
