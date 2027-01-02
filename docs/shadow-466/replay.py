"""Replay only the fixed development sample, from the repository root."""
import re
import sys
from collections import Counter
from pathlib import Path

from freeze import CASES, allocation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from test_mutation_shadow import OUTCOMES

NORMAL = (
    lambda i: i >= 3, lambda i: 0 < i < 5, lambda i: i % 2 == 0,
    lambda i: i == 1 or i > 3, lambda i: i <= 1, lambda i: i > 3,
    lambda i: i in (0, 2, 3), lambda i: 0 < i <= 3, lambda i: i % 2 == 1,
    lambda i: i not in (2, 4), lambda i: i in (2, 5), lambda i: i == 1 or 2 < i < 5,
)


def require(ok):
    if not ok:
        raise ValueError("HOLD: invalid evidence or baseline")


def score(k, answer):
    require(re.fullmatch(r"([PT][0-5]){3}", answer))
    probes = {int(d): t for t, d in zip(answer[::2], answer[1::2])}
    require(len(probes) == 3)
    _, bits, _, flips, trace = CASES[k]
    expected = tuple(c == "1" for c in bits)
    normal = tuple(map(NORMAL[k], range(6)))
    require(normal == expected and len(set(flips)) == 2)
    hits = []
    for flip in flips:
        mutant = tuple(v ^ (i == flip) for i, v in enumerate(normal))
        require(mutant != expected)
        hits.append(any(mutant[i] != expected[i] for i in probes))
    return hits, probes.get(trace) == "T"


def replay(lines):
    plan = allocation()
    seen = set()
    results = {}
    for line in lines:
        number, case, arm, draft, review = line.split()
        n, k = int(number), int(case) - 1
        require(n not in seen and plan.get(n) == (k, arm))
        seen.add(n)
        require((review == "-") == (arm in "AB"))
        initial = score(k, draft)
        results[k, arm] = initial if review == "-" else score(k, review)
    require(seen == set(plan))
    return results


if __name__ == "__main__":
    data = replay((HERE / "answers.txt").read_text().splitlines())
    hits = {}
    for a in "ABCD":
        hits[a] = [v for k in range(12) for v in data[k, a][0]]
        print(a, sum(hits[a]), sum(hits[a][::2]), sum(data[k, a][1] for k in range(12)))
    for a, b in ("AB", "CD", "AC", "BD"):
        pairs = list(zip(hits[a], hits[b], strict=True))
        print(a + b, Counter(OUTCOMES[p] for p in pairs),
              "critical losses", [i+1 for i,p in enumerate(pairs[::2]) if p == (True, False)])
