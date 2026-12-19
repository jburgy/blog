# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy"]
# ///
"""Outer solar system integrator for fun/nbody.html."""

from collections.abc import Callable, Iterator

import numpy as np

# fmt: off
x0 = np.array([
    [0.0, 0.0, 0.0],
    [4.84143144246472090e+00, -1.16032004402742839e+00, -1.03622044471123109e-01],
    [8.34336671824457987e+00, 4.12479856412430479e+00, -4.03523417114321381e-01],
    [1.28943695621391310e+01, -1.51111514016986312e+01, -2.23307578892655734e-01],
    [1.53796971148509165e+01, -2.59193146099879641e+01, 1.79258772950371181e-01],
]).T
v0 = np.array([
    [0.0, 0.0, 0.0],
    [1.66007664274403694e-03, 7.69901118419740425e-03, -6.90460016972063023e-05],
    [-2.76742510726862411e-03, 4.99852801234917238e-03, 2.30417297573763929e-05],
    [2.96460137564761618e-03, 2.37847173959480950e-03, -2.96589568540237556e-05],
    [2.68067772490389322e-03, 1.62824170038242295e-03, -9.51592254519715870e-05],
]).T * 365.24
FRAME_STRIDE = 50
m = np.array([
    1.0,
    9.54791938424326609e-04,
    2.85885980666130812e-04,
    4.36624404335156298e-05,
    5.15138902046611451e-05,
]) * 4 * np.pi**2
# fmt: on


def positions(
    steps: int = 20_000, dt: float = 0.01, stride: int = FRAME_STRIDE
) -> Iterator[np.ndarray]:
    """Yield flattened positions (xyz for each body) every ``stride`` steps."""
    # Track u = v dt so that dt folds into the mass matrix: u += dt² a; x += u.
    x, u = x0.copy(), np.ascontiguousarray(v0 * dt)
    n = x.shape[1]
    eye = np.eye(n)
    mdt = dt * dt * m * (1.0 - eye)  # mdt[i, j] = dt² m_j, zero on the diagonal
    d = np.empty((3, n, n))  # d[k, i, j] = x[k, j] - x[k, i]
    r2 = np.empty((n, n))
    w = np.empty((n, n))
    du = np.empty_like(x)
    for step in range(1, steps + 1):
        np.subtract(x[:, None, :], x[:, :, None], out=d)
        np.einsum("kij,kij->ij", d, d, out=r2)
        r2 += eye  # self-pairs contribute nothing, avoid 0/0
        np.sqrt(r2, out=w)
        np.multiply(r2, w, out=w)
        np.divide(mdt, w, out=w)  # dt² m_j / r_ij³
        np.einsum("kij,ij->ki", d, w, out=du)
        u += du
        x += u
        if step % stride == 0:
            yield x.T.copy().ravel()


def main(emit: Callable[[str, object], None]) -> None:
    emit("status", "integrating\u2026")
    emit("frames", 20_000 // FRAME_STRIDE)
    for frame in positions():
        emit("frame", frame)
    emit("status", "20,000 steps")
    emit("ready", None)
