# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "numpy>=2.5.5",
# ]
# ///

import numpy as np


def nsquares(trees: np.ndarray[tuple[int, int], np.dtype[np.bool]]) -> int:
    m, n = trees.shape
    assert m == n

    return sum(
        bool(trees[i, j + k] and trees[i + k, j] and trees[i + k, j + k])
        for i, j in np.argwhere(trees).tolist()
        for k in range(1, n - max(i, j))
    )


def rotsquares(
    trees: np.ndarray[tuple[int, int], np.dtype[np.bool]],
) -> frozenset[frozenset[tuple[int, int]]]:
    m, n = trees.shape
    assert m == n
    return frozenset({
        frozenset(
            {(i, j), (i + di, j + dj), (i + dj, j - di), (i + di + dj, j + dj - di)}
        )
        for i, j in np.argwhere(trees).tolist()
        for di in range(-i, m - i)
        for dj in range(1, n - j)
        if trees[i + di, j + dj]
        and 0 <= i + dj < n
        and 0 <= j - di < n
        and trees[i + dj, j - di]
        and 0 <= i + di + dj < n
        and 0 <= j + dj - di < n
        and trees[i + di + dj, j + dj - di]
    })


with open("aoc2026/day3input.txt", "rt") as lines:
    trees = np.array([[c == "#" for c in line.rstrip()] for line in lines], dtype=bool)

print(nsquares(trees))
print(len(rotsquares(trees)))
