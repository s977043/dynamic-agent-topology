"""Replay the 48 public synthetic development responses, independently of EXP-001."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from compare_paired_blocks import block_problems

DATA = Path(__file__).resolve().parents[1] / "docs/kg-memory-dev-v1"
ARMS = "ABCD"
CONTROLS = {"sameModel": True, "sameRuntime": True, "sameEffort": True}
UNKNOWN = set("1208 1216 1767 3536 4728 5362 5567 5876 7329 7460 7492 9434 9461".split())


def score(manifest, answers, truth):
    pinned = json.loads((DATA / "manifest.json").read_text())
    if manifest != pinned:
        raise ValueError("changed allocation or recorded controls")
    ids = [r["slot"] for r in manifest]
    if len(set(ids)) != 48 or len(ids) != 48 or not set(answers) <= set(ids):
        raise ValueError("slot mismatch")
    summary = {a: Counter() for a in ARMS}
    pairs = {p: Counter() for p in ("BC", "CD", "AB", "AD")}
    incomplete = []
    for n in range(12):
        rows = [r for r in manifest if r["case"] == n]
        if "".join(r["arm"] for r in rows) != ARMS[n%4:] + ARMS[:n%4]:
            raise ValueError("allocation changed")
        # Host defaults are declared settings, not independently metered runtime data.
        controls = [{"metadata": {"condition": r["arm"]},
                     "executionContext": {"model": "inherited", "runtime": "fork-none",
                                          "effort": "default", "freeze": r["freeze"]}}
                    for r in rows]
        if block_problems(controls, set(ARMS), CONTROLS) or any(
                r["freeze"] != "d7489cbf39d6d0add833b56d12cea9d0c99a33d8" for r in rows):
            raise ValueError("control mismatch")
        status = {}
        for row in rows:
            arm = row["arm"]
            ans = answers.get(row["slot"])
            state = ("missing" if ans is None else "success" if ans == truth[str(n)]
                     else "unknown" if ans == "UNKNOWN" else "major")
            summary[arm][state] += 1
            status[arm] = state
        if "missing" in status.values():
            incomplete.append(n)
            continue
        for pair, counts in pairs.items():
            a, b = (status[x] for x in pair)
            counts[("both" if a == "success" else "win") if b == "success"
                   else ("loss" if a == "success" else "neither")] += 1
            if a == b == "major":
                counts["shared_major"] += 1
    return dict(summary=summary, pairs=pairs, incomplete=incomplete, token_reduction=None)


def main():
    if not __debug__:
        raise RuntimeError("assertions required")
    expected = {
        "manifest.json": "b32beef9668864cc0f9256b90857b7fab8c87fa6c553cc33462b4b5cfcaeace4",
        "answers": "9dd8a8a7e4bf3a66a0c30ffe0639bc65f95b0969b640a388515f6d12207f306b",
        "truth.json": "a241a57b5c574afc90545082221e77ea5af427b25efc90330a676b8c2c961408",
    }
    for name, checksum in expected.items():
        if sha256((DATA / name).read_bytes()).hexdigest() != checksum:
            raise ValueError("changed development record: " + name)
    manifest = json.loads((DATA / "manifest.json").read_text())
    truth = json.loads((DATA / "truth.json").read_text())
    lines = (DATA / "answers").read_text().splitlines()
    answers = dict(line.split(" ", 1) for line in lines)
    assert len(answers) == len(lines) == 48
    assert {s for s, a in answers.items() if a == "UNKNOWN"} == UNKNOWN
    if len(sys.argv) == 2:
        for row in manifest:
            entry = Path(sys.argv[1]) / row["slot"]
            if entry.is_symlink() or not entry.is_file():
                raise ValueError("expected a regular prompt file")
            prompt = entry.read_text()
            assert sha256(json.dumps(prompt, sort_keys=True).encode()).hexdigest() == row["digest"]
    report = score(manifest, answers, truth)
    assert sum(v["success"] for v in report["summary"].values()) == 35
    assert score(manifest, dict(list(answers.items())[1:]), truth)["incomplete"] == [0]
    swapped = [r.copy() for r in manifest]
    for k in ("slot", "digest", "retrieval_ns"):
        swapped[32][k], swapped[34][k] = swapped[34][k], swapped[32][k]
    try:
        score(swapped, answers, truth)
    except ValueError:
        pass
    else:
        raise AssertionError("swapped records accepted")
    for patch in ({"freeze": "changed"}, {"arm": "B"}, {"slot": manifest[1]["slot"]}):
        try:
            score([{**manifest[0], **patch}, *manifest[1:]], answers, truth)
        except ValueError:
            continue
        raise AssertionError(patch)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
