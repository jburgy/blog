import re

pattern = re.compile(
    r"^acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<cond>[<>] -?\d+))?$"
)


def forward(lines: list[str]) -> int:
    acc = 2026
    for line in lines:
        matches = pattern.match(line.strip())
        assert matches is not None
        cond = matches["cond"]
        if cond:
            limit = int(cond[2:])
            if not (acc < limit if cond[0] == "<" else acc > limit):
                continue
        add = matches["add"]
        if add:
            acc += int(add)
        sub = matches["sub"]
        if sub:
            acc = int(sub) - acc
    return acc


def union(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for lo, hi in sorted(ranges):
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def partition(
    ranges: list[tuple[int, int]], cond: str
) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    pivot = int(cond[2:]) + (cond[0] == ">")
    below = [(lo, min(hi, pivot)) for lo, hi in ranges if lo < pivot]
    above = [(max(lo, pivot), hi) for lo, hi in ranges if hi >= pivot]
    return (below, above) if cond[0] == "<" else (above, below)


def backward(lines: list[str]) -> int:
    ids = [(2026, 2027)]
    for line in reversed(lines):
        matches = pattern.match(line.strip())
        assert matches is not None
        add = matches["add"]
        sub = matches["sub"]
        cond = matches["cond"]
        updated = (
            [(lo - int(add), hi - int(add)) for lo, hi in ids]
            if add
            else [(int(sub) - hi + 1, int(sub) - lo + 1) for lo, hi in ids]
        )
        if cond:
            _, skipped = partition(ids, cond)
            applied, _ = partition(updated, cond)
            ids = union(skipped + applied)
        else:
            ids = updated

    return sum(hi - lo for lo, hi in ids)


with open("aoc2026/day11input.txt", "rt") as stream:
    lines = [line.strip() for line in stream]

print(forward(lines))
print(backward(lines))
