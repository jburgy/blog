# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "ortools>=9.11.0,<9.15; python_version < '3.14'",
#     "ortools>=9.15.0; python_version >= '3.14'",
# ]
# ///
from pathlib import Path

from ortools.sat.python import cp_model

DIRS = {"N": (-1, 0), "S": (1, 0), "W": (0, -1), "E": (0, 1)}
SHAPES = {
    "|": {"N", "S"},
    "-": {"W", "E"},
    "L": {"N", "E"},
    "J": {"N", "W"},
    "7": {"S", "W"},
    "F": {"S", "E"},
}


def prepare(s: str) -> dict[tuple[int, int], str]:
    return {
        (i, j): cell
        for i, line in enumerate(s.splitlines())
        for j, cell in enumerate(line.rstrip())
    }


def duration(board: dict[tuple[int, int], str]) -> int:
    return sum(
        {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}.get(cell, 0)
        * (1 + i + 1000 * j)
        for (i, j), cell in board.items()
    )


def decode(board: dict[tuple[int, int], str]) -> dict[tuple[int, int], str]:
    found = True
    while found:
        found = False
        for (i, j), cell in board.items():
            if cell != ".":
                continue
            possible = set(SHAPES)
            if (temp := board.get((i - 1, j), "#")) in "F|7":
                possible -= set("F-7")
            elif temp in "L-J#":
                possible -= set("L|J")
            if (temp := board.get((i + 1, j), "#")) in "L|J":
                possible -= set("L-J")
            elif temp in "F-7#":
                possible -= set("F|7")
            if (temp := board.get((i, j - 1), "#")) in "F-L":
                possible -= set("F|L")
            elif temp in "7|J#":
                possible -= set("7-J")
            if (temp := board.get((i, j + 1), "#")) in "7-J":
                possible -= set("7|J")
            elif temp in "F|L#":
                possible -= set("F-L")

            if len(possible) == 1:
                board[i, j] = possible.pop()
                found = True

    return board


def solve_single_loop(cells: dict[tuple[int, int], str]) -> dict[tuple[int, int], str]:
    trace = {cell for cell, value in cells.items() if value != "#"}
    assert trace

    model = cp_model.CpModel()
    nodes = {cell: node for node, cell in enumerate(sorted(trace))}
    reverse = {"N": "S", "S": "N", "W": "E", "E": "W"}
    arcs = []
    incident: dict[tuple[int, int], dict[str, cp_model.IntVar]] = {
        cell: {} for cell in trace
    }
    for cell, node in nodes.items():
        for direction, (dr, dc) in DIRS.items():
            neighbor = (cell[0] + dr, cell[1] + dc)
            if neighbor not in trace:
                continue
            if (
                cells[cell] in SHAPES
                and direction not in SHAPES[cells[cell]]
                or cells[neighbor] in SHAPES
                and reverse[direction] not in SHAPES[cells[neighbor]]
            ):
                continue
            selected = model.new_bool_var("")
            arcs.append((node, nodes[neighbor], selected))
            incident[cell][direction] = selected

    for cell, directions in incident.items():
        for direction in "SE":
            selected = directions.get(direction)
            if selected is None:
                continue
            dr, dc = DIRS[direction]
            opposite = incident[cell[0] + dr, cell[1] + dc].get(reverse[direction])
            if opposite is not None:
                model.add(selected + opposite <= 1)

    model.add_circuit(arcs)
    solver = cp_model.CpSolver()
    assert solver.solve(model) in (cp_model.OPTIMAL, cp_model.FEASIBLE)

    solved = dict(cells)
    shapes = {frozenset(dirs): shape for shape, dirs in SHAPES.items()}
    connected = {cell: set() for cell in trace}
    for cell, directions in incident.items():
        for direction, selected in directions.items():
            if not solver.boolean_value(selected):
                continue
            dr, dc = DIRS[direction]
            neighbor = cell[0] + dr, cell[1] + dc
            connected[cell].add(direction)
            connected[neighbor].add(reverse[direction])
    for cell, directions in connected.items():
        solved[cell] = shapes[frozenset(directions)]
    return solved


grid = prepare(Path("aoc2026/day9input.txt").read_text())
print(duration(decode(grid)))
solved = solve_single_loop(grid)
print(duration(solved))

m = max(i for i, _ in solved)
n = max(j for _, j in solved)
print(
    "\n".join(
        "".join(solved.get((i, j), "#") for j in range(n + 1))
        for i in range(m + 1)
    ).translate(str.maketrans("F7#LJ-|", "┌┐ └┘─│"))
)
