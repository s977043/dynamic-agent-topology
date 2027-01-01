"""Count independent observation dimensions on paired rows. No verdict."""
from collections import Counter


def summarize(rows):
    detections, links, verified = Counter(), Counter(), Counter()
    seen = set()
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key or key != key.strip() or key in seen:
            raise ValueError("invalid or duplicate pair")
        seen.add(key)
        causes = row.get("shadow")
        if causes is not None and (
            not isinstance(causes, list)
            or any(not isinstance(c, str) or not c or c != c.strip() for c in causes)
        ):
            raise ValueError("invalid causes")
        detections["missing" if causes is None else "signal" if causes else "clear"] += 1
        link = row.get("link", "unknown")
        if link not in ("linked", "unknown", "ambiguous", "missing", "stale", "mismatch"):
            raise ValueError("invalid link")
        links[link] += 1
        verified["verified" if row["current"].get("verified") is True else "unverified"] += 1
    return dict(total=len(seen), detection=dict(detections), links=dict(links),
                verification=dict(verified), held=len(seen)-links["linked"])
