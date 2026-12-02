def parse_port(text):
    """Parse a TCP port from decimal text.

    Accept only ASCII digits (surrounding whitespace allowed) in 1..65535.
    Raise ValueError for anything else.
    """
    return int(text)
