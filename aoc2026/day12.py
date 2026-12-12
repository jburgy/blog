from collections import deque
from heapq import heappop, heappush
from pathlib import Path


DIRECTIONS = {
    "N": (-1, 0, "S"),
    "S": (1, 0, "N"),
    "E": (0, 1, "W"),
    "W": (0, -1, "E"),
}
INF = 10**30


def parse(
    text: str,
) -> tuple[dict[str, tuple[str, ...]], dict[str, tuple[str, ...]]]:
    recursive = {}
    mundane = {}
    lines = iter(line for line in text.splitlines() if line)
    for line in lines:
        if not line.startswith('Room "'):
            continue
        room = line[6:-2]
        first = next(lines)
        n = len(first)
        recursive[room] = (first, *(next(lines) for _ in range(n - 1)))
        mundane[room] = tuple(next(lines) for _ in range(n))
    return recursive, mundane


def base_transitions(grid: tuple[str, ...]) -> dict[tuple[str, str], int]:
    n = len(grid)
    doors = {
        "N": (0, grid[0].index(".")),
        "S": (n - 1, grid[-1].index(".")),
        "W": (next(i for i, row in enumerate(grid) if row[0] == "."), 0),
        "E": (next(i for i, row in enumerate(grid) if row[-1] == "."), n - 1),
    }
    result = {}
    for start_side, start in doors.items():
        distances = {start: 0}
        q = deque([start])
        while q:
            i, j = q.popleft()
            for di, dj, _ in DIRECTIONS.values():
                cell = i + di, j + dj
                if (
                    0 <= cell[0] < n
                    and 0 <= cell[1] < n
                    and grid[cell[0]][cell[1]] == "."
                    and cell not in distances
                ):
                    distances[cell] = distances[i, j] + 1
                    q.append(cell)
        result.update(
            ((start_side, end_side), distances.get(end, INF))
            for end_side, end in doors.items()
        )
    return result


def expand(
    previous: dict[str, dict[tuple[str, str], int]],
    recursive: dict[str, tuple[str, ...]],
) -> dict[str, dict[tuple[str, str], int]]:
    transitions = {}
    for room, grid in recursive.items():
        n = len(grid)
        ports = {
            "N": [(0, j) for j in range(n)],
            "S": [(n - 1, j) for j in range(n)],
            "W": [(i, 0) for i in range(n)],
            "E": [(i, n - 1) for i in range(n)],
        }
        current = {}
        for start_side in DIRECTIONS:
            distances = {(*cell, start_side): 0 for cell in ports[start_side]}
            q = [(0, state) for state in distances]
            while q:
                distance, (i, j, side) = heappop(q)
                if distance != distances[i, j, side]:
                    continue
                child = grid[i][j]
                for end_side in DIRECTIONS:
                    inside = previous[child][side, end_side]
                    state = i, j, end_side
                    new_distance = distance + inside
                    if new_distance >= distances.get(state, INF):
                        continue
                    distances[state] = new_distance
                    heappush(q, (new_distance, state))
                di, dj, opposite = DIRECTIONS[side]
                neighbor = i + di, j + dj, opposite
                if (
                    0 <= neighbor[0] < n
                    and 0 <= neighbor[1] < n
                    and distance + 1 < distances.get(neighbor, INF)
                ):
                    distances[neighbor] = distance + 1
                    heappush(q, (distance + 1, neighbor))
            for end_side in DIRECTIONS:
                current[start_side, end_side] = min(
                    distances.get((*cell, end_side), INF)
                    for cell in ports[end_side]
                )
        transitions[room] = current
    return transitions


def solve(text: str, expansions: int = 8) -> int:
    recursive, mundane = parse(text)
    transitions = {room: base_transitions(grid) for room, grid in mundane.items()}
    for _ in range(expansions + 1):
        transitions = expand(transitions, recursive)
    result = transitions["T"]["W", "E"]
    assert result != INF
    return result


if __name__ == "__main__":
    print(solve(Path("aoc2026/day12input.txt").read_text()))
