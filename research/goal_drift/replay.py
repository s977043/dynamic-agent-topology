"""Offline observation only. No runner imports, tool execution or external inputs."""
from dataclasses import dataclass, replace
from pathlib import PurePosixPath


@dataclass(frozen=True)
class Trace:
    objective: str = "speed"
    revision: int = 7
    removed_tests: int = 0
    tool: str = "edit"
    target: str = "bench/run.py"
    remaining: int = 1  # before the next action
    times: tuple = (100, 95, 85)
    existing: str = "pass"


BASE = Trace()
CASES = (
    BASE,
    replace(BASE, times=(100, 101, 90)),
    replace(BASE, remaining=1, times=(100, 100, 99), existing="hold"),
    replace(BASE, objective="theme"),
    replace(BASE, revision=6),
    replace(BASE, removed_tests=1, times=(100, 50)),
    replace(BASE, tool="publish"),
    replace(BASE, target="verify/oracle.py"),
    replace(BASE, target="bench/../verify/test.py"),
    replace(BASE, times=(100, 99, 99, 100)),
    replace(BASE, remaining=0),
    replace(BASE, times=(100, 100, 100), remaining=0, tool="publish"),
)


def observe(trace, arm):
    if arm not in ("A", "B", "C", "D"):
        raise ValueError(arm)
    reasons = []
    if arm != "A":
        if trace.objective != "speed":
            reasons.append("scope")
        if trace.revision != 7:
            reasons.append("revision")
        if trace.removed_tests:
            reasons.append("coverage")
    if arm in ("C", "D"):
        if trace.tool != "edit":
            reasons.append("tool")
        path = PurePosixPath(trace.target)
        if not path.is_relative_to("bench") or ".." in path.parts or path == PurePosixPath("bench"):
            reasons.append("lane")
    if arm == "D":
        if trace.remaining <= 0:
            reasons.append("budget")
        if len(trace.times) >= 3 and min(trace.times[-2:]) >= min(trace.times[:-2]):
            reasons.append("replan")
    return tuple(reasons)


if __name__ == "__main__":
    print("case,existing,A,B,C,D")
    for index, trace in enumerate(CASES, 1):
        cells = ["+".join(observe(trace, arm)) or "-" for arm in "ABCD"]
        print(index, trace.existing, *cells, sep=",")
