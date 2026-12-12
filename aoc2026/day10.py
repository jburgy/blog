from collections import deque
from heapq import heappop, heappush


def instruct(region: list[str]) -> int:
    robots = [(1, j) for j, c in enumerate(region[1]) if c == "@"]
    shelters = [(len(region) - 2, j) for j, c in enumerate(region[-2]) if c == "S"]

    n = 0
    for robot, shelter in zip(robots, shelters):
        q = deque([robot])
        d = {robot: 0}
        while q:
            i, j = q.popleft()
            for k, l in [(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)]:  # noqa: E741
                if region[k][l] != "#" and (k, l) not in d:
                    d[k, l] = d[i, j] + 1
                    q.append((k, l))
        n += d[shelter]
    return n


def broadcast(region: list[str]) -> int:
    robots = tuple((1, j) for j, c in enumerate(region[1]) if c == "@")
    shelters = tuple((len(region) - 2, j) for j, c in enumerate(region[-2]) if c == "S")
    moves = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    cells = tuple(
        (i, j)
        for i, row in enumerate(region)
        for j, c in enumerate(row)
        if c != "#"
    )

    transitions = {
        (i, j): tuple(
            (
                i if region[i + k][j] == "#" else i + k,
                j if region[i][j + l] == "#" else j + l,
            )
            for k, l in moves  # noqa: E741
        )
        for i, j in cells
    }
    predecessors = {cell: [] for cell in cells}
    for cell, destinations in transitions.items():
        for destination in destinations:
            predecessors[destination].append(cell)

    distances = []
    for shelter in shelters:
        distance = {shelter: 0}
        q = deque([shelter])
        while q:
            cell = q.popleft()
            for predecessor in predecessors[cell]:
                if predecessor not in distance:
                    distance[predecessor] = distance[cell] + 1
                    q.append(predecessor)
        distances.append(distance)

    def heuristic(state: tuple[tuple[int, int], ...]) -> int:
        return max(distance[position] for distance, position in zip(distances, state))

    h = heuristic(robots)
    q = [(h, h, 0, robots)]
    distance = {robots: 0}
    while q:
        _, _, n, robots = heappop(q)
        if n != distance[robots]:
            continue
        if robots == shelters:
            return n
        for direction in range(len(moves)):
            new = tuple(transitions[robot][direction] for robot in robots)
            new_n = n + 1
            if new_n >= distance.get(new, float("inf")):
                continue
            distance[new] = new_n
            h = heuristic(new)
            heappush(q, (new_n + h, h, new_n, new))
    raise ValueError("shelters are unreachable")


regions = []
with open("aoc2026/day10input.txt") as lines:
    region = []
    for line in lines:
        line = line.strip()
        if line:
            region.append(line)
        else:
            regions.append(region)
            region = []
    else:
        regions.append(region)

n = 1
for region in regions:
    n *= instruct(region)
print(n)

m = 1
for region in regions:
    m *= broadcast(region)
print(m)
