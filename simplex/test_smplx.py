import os
import sys

import numpy as np
import pytest
from simplex import Status, crout1, smplx, smplx_py  # ty: ignore[missing-module-member]

SOLVERS = [smplx_py] + ([smplx] if smplx is not smplx_py else [])
slow = pytest.mark.skipif(
    not os.environ.get("SIMPLEX_SLOW"), reason="set SIMPLEX_SLOW=1 to run"
)

# Nutrient minimums.
nutrients = {
    "Calories (kcal)": 3,
    "Protein (g)": 70,
    "Calcium (g)": 0.8,
    "Iron (mg)": 12,
    "Vitamin A (KIU)": 5,
    "Vitamin B1 (mg)": 1.8,
    "Vitamin B2 (mg)": 2.7,
    "Niacin (mg)": 18,
    "Vitamin C (mg)": 75,
}

# Commodity, Unit, 1939 price (cents), Calories (kcal), Protein (g),
# Calcium (g), Iron (mg), Vitamin A (KIU), Vitamin B1 (mg), Vitamin B2 (mg),
# Niacin (mg), Vitamin C (mg)
data = {
    "Wheat Flour (Enriched)": [44.7, 1411, 2, 365, 0, 55.4, 33.3, 441, 0],
    "Macaroni": [11.6, 418, 0.7, 54, 0, 3.2, 1.9, 68, 0],
    "Wheat Cereal (Enriched)": [11.8, 377, 14.4, 175, 0, 14.4, 8.8, 114, 0],
    "Corn Flakes": [11.4, 252, 0.1, 56, 0, 13.5, 2.3, 68, 0],
    "Corn Meal": [36.0, 897, 1.7, 99, 30.9, 17.4, 7.9, 106, 0],
    "Hominy Grits": [28.6, 680, 0.8, 80, 0, 10.6, 1.6, 110, 0],
    "Rice": [21.2, 460, 0.6, 41, 0, 2, 4.8, 60, 0],
    "Rolled Oats": [25.3, 907, 5.1, 341, 0, 37.1, 8.9, 64, 0],
    "White Bread (Enriched)": [15.0, 488, 2.5, 115, 0, 13.8, 8.5, 126, 0],
    "Whole Wheat Bread": [12.2, 484, 2.7, 125, 0, 13.9, 6.4, 160, 0],
    "Rye Bread": [12.4, 439, 1.1, 82, 0, 9.9, 3, 66, 0],
    "Pound Cake": [8.0, 130, 0.4, 31, 18.9, 2.8, 3, 17, 0],
    "Soda Crackers": [12.5, 288, 0.5, 50, 0, 0, 0, 0, 0],
    "Milk": [6.1, 310, 10.5, 18, 16.8, 4, 16, 7, 177],
    "Evaporated Milk (can)": [8.4, 422, 15.1, 9, 26, 3, 23.5, 11, 60],
    "Butter": [10.8, 9, 0.2, 3, 44.2, 0, 0.2, 2, 0],
    "Oleomargarine": [20.6, 17, 0.6, 6, 55.8, 0.2, 0, 0, 0],
    "Eggs": [2.9, 238, 1.0, 52, 18.6, 2.8, 6.5, 1, 0],
    "Cheese (Cheddar)": [7.4, 448, 16.4, 19, 28.1, 0.8, 10.3, 4, 0],
    "Cream": [3.5, 49, 1.7, 3, 16.9, 0.6, 2.5, 0, 17],
    "Peanut Butter": [15.7, 661, 1.0, 48, 0, 9.6, 8.1, 471, 0],
    "Mayonnaise": [8.6, 18, 0.2, 8, 2.7, 0.4, 0.5, 0, 0],
    "Crisco": [20.1, 0, 0, 0, 0, 0, 0, 0, 0],
    "Lard": [41.7, 0, 0, 0, 0.2, 0, 0.5, 5, 0],
    "Sirloin Steak": [2.9, 166, 0.1, 34, 0.2, 2.1, 2.9, 69, 0],
    "Round Steak": [2.2, 214, 0.1, 32, 0.4, 2.5, 2.4, 87, 0],
    "Rib Roast": [3.4, 213, 0.1, 33, 0, 0, 2, 0, 0],
    "Chuck Roast": [3.6, 309, 0.2, 46, 0.4, 1, 4, 120, 0],
    "Plate": [8.5, 404, 0.2, 62, 0, 0.9, 0, 0, 0],
    "Liver (Beef)": [2.2, 333, 0.2, 139, 169.2, 6.4, 50.8, 316, 525],
    "Leg of Lamb": [3.1, 245, 0.1, 20, 0, 2.8, 3.9, 86, 0],
    "Lamb Chops (Rib)": [3.3, 140, 0.1, 15, 0, 1.7, 2.7, 54, 0],
    "Pork Chops": [3.5, 196, 0.2, 30, 0, 17.4, 2.7, 60, 0],
    "Pork Loin Roast": [4.4, 249, 0.3, 37, 0, 18.2, 3.6, 79, 0],
    "Bacon": [10.4, 152, 0.2, 23, 0, 1.8, 1.8, 71, 0],
    "Ham, smoked": [6.7, 212, 0.2, 31, 0, 9.9, 3.3, 50, 0],
    "Salt Pork": [18.8, 164, 0.1, 26, 0, 1.4, 1.8, 0, 0],
    "Roasting Chicken": [1.8, 184, 0.1, 30, 0.1, 0.9, 1.8, 68, 46],
    "Veal Cutlets": [1.7, 156, 0.1, 24, 0, 1.4, 2.4, 57, 0],
    "Salmon, Pink (can)": [5.8, 705, 6.8, 45, 3.5, 1, 4.9, 209, 0],
    "Apples": [5.8, 27, 0.5, 36, 7.3, 3.6, 2.7, 5, 544],
    "Bananas": [4.9, 60, 0.4, 30, 17.4, 2.5, 3.5, 28, 498],
    "Lemons": [1.0, 21, 0.5, 14, 0, 0.5, 0, 4, 952],
    "Oranges": [2.2, 40, 1.1, 18, 11.1, 3.6, 1.3, 10, 1998],
    "Green Beans": [2.4, 138, 3.7, 80, 69, 4.3, 5.8, 37, 862],
    "Cabbage": [2.6, 125, 4.0, 36, 7.2, 9, 4.5, 26, 5369],
    "Carrots": [2.7, 73, 2.8, 43, 188.5, 6.1, 4.3, 89, 608],
    "Celery": [0.9, 51, 3.0, 23, 0.9, 1.4, 1.4, 9, 313],
    "Lettuce": [0.4, 27, 1.1, 22, 112.4, 1.8, 3.4, 11, 449],
    "Onions": [5.8, 166, 3.8, 59, 16.6, 4.7, 5.9, 21, 1184],
    "Potatoes": [14.3, 336, 1.8, 118, 6.7, 29.4, 7.1, 198, 2522],
    "Spinach": [1.1, 106, 0, 138, 918.4, 5.7, 13.8, 33, 2755],
    "Sweet Potatoes": [9.6, 138, 2.7, 54, 290.7, 8.4, 5.4, 83, 1912],
    "Peaches (can)": [3.7, 20, 0.4, 10, 21.5, 0.5, 1, 31, 196],
    "Pears (can)": [3.0, 8, 0.3, 8, 0.8, 0.8, 0.8, 5, 81],
    "Pineapple (can)": [2.4, 16, 0.4, 8, 2, 2.8, 0.8, 7, 399],
    "Asparagus (can)": [0.4, 33, 0.3, 12, 16.3, 1.4, 2.1, 17, 272],
    "Green Beans (can)": [1.0, 54, 2, 65, 53.9, 1.6, 4.3, 32, 431],
    "Pork and Beans (can)": [7.5, 364, 4, 134, 3.5, 8.3, 7.7, 56, 0],
    "Corn (can)": [5.2, 136, 0.2, 16, 12, 1.6, 2.7, 42, 218],
    "Peas (can)": [2.3, 136, 0.6, 45, 34.9, 4.9, 2.5, 37, 370],
    "Tomatoes (can)": [1.3, 63, 0.7, 38, 53.2, 3.4, 2.5, 36, 1253],
    "Tomato Soup (can)": [1.6, 71, 0.6, 43, 57.9, 3.5, 2.4, 67, 862],
    "Peaches, Dried": [8.5, 87, 1.7, 173, 86.8, 1.2, 4.3, 55, 57],
    "Prunes, Dried": [12.8, 99, 2.5, 154, 85.7, 3.9, 4.3, 65, 257],
    "Raisins, Dried": [13.5, 104, 2.5, 136, 4.5, 6.3, 1.4, 24, 136],
    "Peas, Dried": [20.0, 1367, 4.2, 345, 2.9, 28.7, 18.4, 162, 0],
    "Lima Beans, Dried": [17.4, 1055, 3.7, 459, 5.1, 26.9, 38.2, 93, 0],
    "Navy Beans, Dried": [26.9, 1691, 11.4, 792, 0, 38.4, 24.6, 217, 0],
    "Coffee": [0, 0, 0, 0, 0, 4, 5.1, 50, 0],
    "Tea": [0, 0, 0, 0, 0, 0, 2.3, 42, 0],
    "Cocoa": [8.7, 237, 3, 72, 0, 2, 11.9, 40, 0],
    "Chocolate": [8.0, 77, 1.3, 39, 0, 0.9, 3.4, 14, 0],
    "Sugar": [34.9, 0, 0, 0, 0, 0, 0, 0, 0],
    "Corn Syrup": [14.7, 0, 0.5, 74, 0, 0, 0, 5, 0],
    "Molasses": [9.0, 0, 10.3, 244, 0, 1.9, 7.5, 146, 0],
    "Strawberry Preserves": [6.4, 11, 0.4, 7, 0.2, 0.2, 0.4, 3, 0],
}


@pytest.mark.parametrize("solve", SOLVERS)
def test_smplx(solve):
    ind, x, z, iter = solve(
        a=np.column_stack([*data.values()]),
        b0=np.r_[*nutrients.values()],
        c=-np.ones(len(data)),
        numge=len(nutrients),
    )
    assert ind == 0
    assert x.size == len(nutrients) + len(data)
    assert np.count_nonzero(x) == len(nutrients)
    assert [a for a, b in zip(nutrients, x[len(data) :]) if not b] == [
        "Calories (kcal)",
        "Calcium (g)",
        "Vitamin A (KIU)",
        "Vitamin B2 (mg)",
        "Vitamin C (mg)",
    ]
    assert z == pytest.approx(-0.10866227746009827)
    assert iter == 8


@pytest.mark.parametrize("solve", SOLVERS)
@pytest.mark.parametrize(
    "a, b0, c, numle, numge, expected",
    [
        ([[1, 1], [1, 3], [2, 1]], [4, 6, 6], [3, 2], 3, 0, (Status.OPTIMAL, 9.6, 2)),
        ([[1, 1, 1], [1, -1, 0]], [4, 1], [1, 2, 3], 0, 0, (Status.OPTIMAL, 10.0, 3)),
        (
            [[1, 1, 0], [0, 1, 1], [1, 0, 1]],
            [4, 3, 5],
            [1, 1, 1],
            2,
            0,
            (Status.OPTIMAL, 6.0, 3),
        ),
        (
            [[1, 1, 0], [1, 0, 1], [0, 1, 1]],
            [2, 3, 4],
            [-1, -1, -1],
            0,
            2,
            (Status.OPTIMAL, -4.5, 3),
        ),
        ([[1, 1], [1, 1]], [1, 3], [1, 1], 1, 1, (Status.INFEASIBLE, 0.0, 1)),
        ([[1, -1], [-1, 1]], [1, 1], [1, 1], 2, 0, (Status.UNBOUNDED, 0.0, 2)),
        ([[1, 0], [1, 0]], [1, 1], [0, 1], 2, 0, (Status.UNBOUNDED, 0.0, 1)),
    ],
    ids=["le", "eq", "le+eq", "ge+eq", "infeasible", "unbounded", "zero-column"],
)
def test_small(solve, a, b0, c, numle, numge, expected):
    ind, _, z, iter = solve(np.array(a, float), b0, c, numle=numle, numge=numge)
    assert (ind, iter) == (expected[0], expected[2])
    assert z == pytest.approx(expected[1])


@pytest.mark.parametrize(
    "a, b0, c, numle, numge",
    [
        ([[1, 1]], [1], [1, 1], 0, 0),  # m < 2
        ([[1], [1]], [1, 1], [1], 0, 0),  # n0 < 2
        ([[1, 1], [1, 1]], [1, 1], [1, 1], 2, 1),  # numle + numge > m
        ([[1, 1], [1, 1]], [-1, 1], [1, 1], 0, 0),  # negative b0
    ],
    ids=["m<2", "n0<2", "ms>m", "b0<0"],
)
def test_input_error(a, b0, c, numle, numge):
    """Line 71: malformed input is rejected before any work is done."""
    ind, x, z, iter = smplx_py(np.array(a, float), b0, c, numle=numle, numge=numge)
    assert ind == Status.INPUT_ERROR
    assert x.size == 0
    assert iter == 0


@pytest.mark.parametrize(
    "a, b0, c, numle, numge, mxiter, status",
    [
        ([[1, 1], [1, 1]], [4, 6], [3, 2], 0, 0, 0, Status.MAX_ITER),
        (
            # a singular reinverted basis is undone and retried (220-224, 345)
            [
                [-1, 3, 3, -3, -3, 1, -1],
                [-1, 2, 2, 2, -3, 1, -1],
                [-1, 2, 2, 1, -2, 3, -1],
                [-1, 2, 2, 1, -2, 3, -1],
            ],
            [5, 1, 4, 4],
            [0, 3, -1, 1, 2, 3, -3],
            2,
            1,
            None,
            Status.UNBOUNDED,
        ),
        (
            # unbounded once entering_column also chops negligible slack
            # columns, removing a BLAS-order-dependent false pivot candidate
            [
                [2, -3, -2, -2, 0, 1],
                [2, -2, -1, -1, 3, 2],
                [1, -3, 3, 3, 3, -2],
                [1, -3, 3, 3, 3, -2],
                [3, 3, 2, 2, -1, -3],
            ],
            [0, 1, 5, 5, 3],
            [0, -3, -1, 2, 1, 3],
            3,
            2,
            None,
            Status.UNBOUNDED,
        ),
        (
            # a deliberately near-singular basis (det ~= 1e-4 after the first
            # pivot, giving a basis inverse with ~1e4-scale entries) chops a
            # third variable's column to zero (327-331), permanently zeroing
            # its reduced cost (252) instead of retrying it once the basis is
            # better conditioned. This is a known, ~50-year-old limitation of
            # chop-and-forget repricing: Harris's two-pass ratio test (Math.
            # Programming 5(1):1-28, 1973) exists precisely to avoid it. The
            # true optimum uses this variable heavily (scipy/HiGHS: z ~=
            # 16_666_666.67 at x = [0, 0, 333333.33]), not the 10.0 below.
            [
                [1e-4, 1.0, 1e-9],
                [1.0, 3.0, 3e-5],
            ],
            [1e-5, 10.0],
            [100.0, 1.0, 50.0],
            2,
            0,
            None,
            Status.OPTIMAL,
        ),
        (
            # a near-singular basis triggers reinversion (350), which fails
            # and is undone and retried (224-228) before succeeding
            [
                [1, 1, -2, 2, 1],
                [3, 0, -1, -2, -2],
                [
                    3.9997160359244193,
                    9.000040699293043,
                    1.000345272243278,
                    -8.999466827536974,
                    3.9999359412640363,
                ],
                [-2, -3, -1, 3, 2],
                [-1, -3, 0, 3, -3],
            ],
            [5, 6, 0, 7, 4],
            [-2, 3, 0, -3, 1],
            2,
            0,
            None,
            Status.OPTIMAL,
        ),
        (
            # a reinverted basis is still inaccurate (218, 219, 240, 241)
            [
                [4.496144, -1.376633],
                [-1.019595, 0.138141],
                [3.283271, 3.488998],
                [1.971289, 3.267647],
                [3.413679, 4.35834],
                [3.393604, 3.652275],
                [7.133898, 4.513934],
                [3.524697, 0.001854],
            ],
            [
                1.727011,
                2.113286,
                1.339765,
                2.371946,
                7.33293,
                6.641006,
                7.19713,
                8.684866,
            ],
            [0.89933, 4.719698],
            1,
            7,
            None,
            Status.INACCURATE,
        ),
        (
            # phase ONE completes without needing refine() (279-280)
            [[-2, 4], [-3, 2], [-2, 5], [2, 5], [-1, 0]],
            [4, 7, 7, 5, 0],
            [2, -3],
            4,
            0,
            None,
            Status.OPTIMAL,
        ),
        (
            # phase NEGATIVE completes once refine() rounds tiny
            # negatives to 0 (290-292)
            [
                [4.035756889597703e-07, 1.5845018386330012e-06, 1.0564148275466847e-06],
                [
                    -6.296907098534084e-07,
                    -2.407119482461017e-07,
                    -6.171321068159333e-07,
                ],
                [
                    -1.8204420685136873e-06,
                    -1.3842673881231862e-06,
                    -1.0084620030730482e-06,
                ],
            ],
            [7.326586631695245e-07, 7.301256851360827e-07, 1.3450444191958612e-06],
            [2.20025760865713e-06, 1.2812056306626758e-06, 1.3580311596911918e-06],
            2,
            1,
            None,
            Status.OPTIMAL,
        ),
    ],
    ids=[
        "max-iter",
        "reinvert-undo",
        "slack-column-chop-unbounded",
        "reprice-permanently-drops-variable",
        "reinvert-retry-succeeds",
        "reinvert-inaccurate",
        "phase-one-clean-exit",
        "phase-negative-refine",
    ],
)
def test_internal_edge_cases(a, b0, c, numle, numge, mxiter, status):
    """Pin down rare branches of smplx_py found by fuzzing random LPs."""
    ind, *_ = smplx_py(
        np.array(a, float), b0, c, numle=numle, numge=numge, mxiter=mxiter
    )
    assert ind == status


def test_import_fallback(monkeypatch):
    """Lines 468-469: smplx falls back to smplx_py when _simplex can't be imported."""
    import importlib

    import simplex

    monkeypatch.setitem(sys.modules, "_simplex", None)
    try:
        importlib.reload(simplex)
        assert simplex.smplx is simplex.smplx_py  # ty: ignore[missing-attribute]
    finally:
        monkeypatch.delitem(sys.modules, "_simplex", raising=False)
        importlib.reload(simplex)


@pytest.mark.parametrize(
    "n, iend", [(1, 0), (2, 0), (4, 0), (5, 0), (5, 2), (3, 1), (6, 5)]
)
def test_crout1(n, iend):
    rng = np.random.default_rng(n + iend)
    a = rng.normal(size=(n, n))
    a[:, :iend] = 0.0
    a[rng.permutation(n)[:iend], np.arange(iend)] = rng.choice([-1.0, 1.0], iend)
    ainv = a.copy()
    assert not crout1(ainv, iend, np.empty(n - 1, np.intp), np.empty((n, n)))
    np.testing.assert_allclose(ainv @ a, np.eye(n), atol=1e-12)


@pytest.mark.parametrize(
    "a, iend",
    [
        ([[0.0]], 0),  # n == 1, zero pivot (378)
        ([[0.0, 1.0], [0.0, 1.0]], 1),  # zero column among the first iend columns (390)
        (
            [[0.0, 0.0, 0.0], [0.0, 1.0, 2.0], [0.0, 2.0, 1.0]],
            0,
        ),  # zero pivot column in the LU loop (410)
        ([[1.0, 2.0], [2.0, 4.0]], 0),  # singular last pivot (430)
    ],
    ids=["n1", "zero-column", "lu-zero-pivot", "singular-last-pivot"],
)
def test_crout1_singular(a, iend):
    a = np.array(a)
    n = a.shape[0]
    assert crout1(a, iend, np.empty(max(n - 1, 0), np.intp), np.empty((n, n)))


def random_lp(seed, max_dim, continuous=False):
    """Random LP with a mix of <=, >= and = constraints; integer data has ties."""
    rng = np.random.default_rng(seed)
    m, n0 = rng.integers(2, max_dim, size=2)
    numle = rng.integers(0, m + 1)
    numge = rng.integers(0, m - numle + 1)
    if continuous:  # pragma: no cover -- only test_matches_fortran_many sets this
        a = rng.uniform(-2, 8, (m, n0))
        b0 = rng.uniform(0, 10, m)
        c = rng.uniform(-2, 5, n0)
    else:
        a = rng.integers(-3, 6, size=(m, n0)).astype(float)
        b0 = rng.integers(0, 10, m).astype(float)
        c = rng.integers(-3, 5, n0).astype(float)
    return a, b0, c, int(numle), int(numge)


def highs(a, b0, c, numle, numge):
    """Expected (status, z) from HiGHS, with z = nan unless optimal."""
    linprog = pytest.importorskip("scipy.optimize").linprog
    ms = numle + numge
    eq = len(b0) > ms
    ref = linprog(
        -c,
        A_ub=np.r_[a[:numle], -a[numle:ms]],
        b_ub=np.r_[b0[:numle], -b0[numle:ms]],
        A_eq=a[ms:] if eq else None,
        b_eq=b0[ms:] if eq else None,
    )
    status = {0: Status.OPTIMAL, 2: Status.INFEASIBLE, 3: Status.UNBOUNDED}
    return status[ref.status], -ref.fun if ref.status == 0 else float("nan")


def agrees_with_highs(lp):
    a, b0, c, numle, numge = lp
    ind, _, z, _ = smplx_py(a, b0, c, numle=numle, numge=numge)
    status, zref = highs(*lp)
    return ind == status and (ind != Status.OPTIMAL or z == pytest.approx(zref))


def test_agrees_with_highs():
    assert [s for s in range(200) if not agrees_with_highs(random_lp(s, 10))] == []


@slow
def test_agrees_with_highs_many():  # pragma: no cover
    """Near-singular or degenerate bases may make a few problems disagree."""
    seeds = range(1000, 4000)
    disagree = [s for s in seeds if not agrees_with_highs(random_lp(s, 12))]
    assert len(disagree) <= len(seeds) // 200, disagree


@slow
@pytest.mark.skipif(smplx is smplx_py, reason="Fortran extension not built")
def test_matches_fortran_many():  # pragma: no cover
    """Without pivot ties, smplx_py follows exactly the Fortran's path."""
    differ = []
    for seed in range(3000):
        a, b0, c, numle, numge = random_lp(seed, 20, continuous=True)
        if a.shape[1] + numle + numge < len(b0):  # the Fortran writes past X
            continue
        f = smplx(a=a, b0=b0, c=c, numle=numle, numge=numge)
        p = smplx_py(a, b0, c, numle=numle, numge=numge)
        if (p[0], p[3]) != (f[0], f[3]) or p[2] != pytest.approx(f[2], rel=1e-4):
            differ.append(seed)
    assert differ == []
