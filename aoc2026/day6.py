# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "networkx>=3.7",
#     "numpy>=2.5.5",
#     "scipy>=1.18.1",
# ]
# ///

import math
from collections.abc import Collection

import networkx as nx
import numpy as np
from scipy.optimize import linear_sum_assignment


def grid_bounds(
    points: Collection[tuple[int, int]], coords: np.ndarray, size: int
) -> tuple[tuple[int, int], tuple[int, int]]:
    bounds = []
    minimum = coords.min(axis=0)
    maximum = coords.max(axis=0)
    for axis, values in enumerate(zip(*points)):
        lower, upper = min(values), max(values)
        missing = max(0, size - (upper - lower + 1))
        offset = lower + upper - minimum[axis] - maximum[axis]
        left = min(
            missing, max(0, math.ceil((missing + offset - 1) / 2))
        )
        bounds.append((lower - left, upper + missing - left))
    return bounds[0], bounds[1]


def snap_to_grid(graph: nx.Graph, pins: dict[str, tuple[int, int]]):
    nodes = list(graph)
    indices = {node: index for index, node in enumerate(nodes)}
    layout = nx.kamada_kawai_layout(graph)
    coords = np.array([layout[node] for node in nodes])
    pinned = np.array([coords[indices[node]] for node in pins])
    destinations = np.array(list(pins.values()))

    source_mean = pinned.mean(axis=0)
    destination_mean = destinations.mean(axis=0)
    source = pinned - source_mean
    destination = destinations - destination_mean
    u, _, vt = np.linalg.svd(source.T @ destination)
    rotation = vt.T @ u.T
    scale = np.sum(source * (destination @ rotation)) / np.sum(source**2)
    coords = scale * ((coords - source_mean) @ rotation.T) + destination_mean

    side = math.isqrt(len(nodes))
    (min_x, max_x), (min_y, max_y) = grid_bounds(pins.values(), coords, side)

    free = np.array(
        [
            (x, y)
            for y in range(min_y, max_y + 1)
            for x in range(min_x, max_x + 1)
            if (x, y) not in pins.values()
        ],
        dtype=float,
    )
    unpinned = [node for node in nodes if node not in pins]
    moving = np.array([coords[indices[node]] for node in unpinned])
    rows, columns = linear_sum_assignment(
        np.sum((moving[:, None, :] - free[None, :, :]) ** 2, axis=2)
    )
    return pins | {
        unpinned[row]: tuple(map(int, free[column]))
        for row, column in zip(rows, columns)
    }


with open("aoc2026/day6input.txt") as file:
    edges = (line.rstrip().split("-", 1) for line in file)
    graph = nx.Graph({node: neighbors.split(",") for node, neighbors in edges})

positions = snap_to_grid(
    graph,
    {
        "1": (47, 30),
        "2": (29, 59),
        "3": (56, 35),
    },
)

cc = nx.closeness_centrality(graph)
print(max(cc, key=cc.get))
print(positions["2026"])
