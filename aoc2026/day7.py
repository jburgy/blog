# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "cvxpy>=1.9.4",
#     "numpy>=2.5.5",
# ]
# ///

import cvxpy as cp
import numpy as np

vars: dict[str, cp.Variable] = {}
constraints: list[cp.Constraint] = []

with open("aoc2026/day7input.txt", "rt") as lines:
    for line in lines:
        head, _, tail = line.strip().partition(" is ")
        var = vars.setdefault(head, cp.Variable(2, name=head, nonneg=True))
        if tail.startswith("at"):
            x, y = tail[3:].split(",")
            constraints.append(var == np.array([int(x), int(y)]))
        elif tail.startswith("between"):
            a, _, b = tail[8:].partition(" and ")
            constraints.append(
                vars.setdefault(a, cp.Variable(2, name=a, nonneg=True))
                + vars.setdefault(b, cp.Variable(2, name=b, nonneg=True))
                == 2 * var
            )
        else:
            disp, _, pred = tail.partition(" from ")
            dx, dy = disp.split(",")
            constraints.append(
                vars.setdefault(pred, cp.Variable(2, name=pred, nonneg=True))
                + np.array([int(dx), int(dy)])
                == var
            )

prob = cp.Problem(cp.Minimize(0), constraints)
prob.solve()
print(vars["SHOVEL"].value, vars["X"].value)
