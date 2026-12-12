from pathlib import Path
from itertools import permutations


def calculate_distance(program):
    order = "roygbv" * 2
    previous = "r"
    distance = 0
    for current in program:
        beg = order.index(previous)
        end = order.index(current, beg + 1)
        distance += end - beg
        previous = current
    return distance


program = Path("aoc2026", "day2input.txt").read_text().strip()

print(calculate_distance(program))
print(
    max(
        calculate_distance(sorted(program, key=perm.index))
        for perm in permutations("roygbv")
    )
)
