import runpy
from pathlib import Path

import numpy as np


def test_worker_messages():
    html = Path(__file__).with_name("nbody.html").read_text()
    assert "pyscript" not in html
    assert 'script type="mpy"' not in html
    assert 'src="./nbody.mjs"' in html
    assert 'href="./nbody.css"' in html
    assert "URL.createObjectURL(new Blob([worker" not in html

    app = Path(__file__).with_name("nbody.mjs").read_text()
    assert 'new URL("./nbody_worker.mjs", import.meta.url)' in app
    assert '[data-role="grid"]' in app
    assert 'direction(this.frames[7])' in app
    assert "new IntersectionObserver" in app
    script = Path(__file__).with_name("nbody_worker.mjs").read_text()
    assert 'import { loadPyodide } from ' in script
    assert "main(emit)" in script
    assert "self.postMessage(" in script
    assert 'self.addEventListener("unhandledrejection"' in script
    assert "matplotlib" not in script

    frame = np.arange(15)
    messages = []
    worker = runpy.run_path(str(Path(__file__).with_name("nbody_worker.py")))
    worker["main"].__globals__.update(
        positions=lambda: iter([frame]),
    )
    worker["main"](lambda type, value: messages.append((type, value)))

    assert messages[:2] == [("status", "integrating\u2026"), ("frames", 400)]
    assert messages[-2:] == [("status", "20,000 steps"), ("ready", None)]
    assert messages[2][0] == "frame"
    np.testing.assert_array_equal(messages[2][1], frame)


def test_positions():
    worker = runpy.run_path(str(Path(__file__).with_name("nbody_worker.py")))
    frames = list(worker["positions"](steps=401))
    assert len(frames) == 8
    assert all(frame.shape == (15,) for frame in frames)
    assert not np.shares_memory(frames[0], frames[1])
    assert frames[0][3] != frames[1][3]


def test_positions_match_direct_summation():
    worker = runpy.run_path(str(Path(__file__).with_name("nbody_worker.py")))
    x0, v0, m = worker["x0"], worker["v0"], worker["m"]
    dt, steps = 0.01, 100
    x, v = x0.copy(), v0.copy()
    for _ in range(steps):
        a = np.zeros_like(x)
        for i in range(x.shape[1]):
            for j in range(x.shape[1]):
                if i != j:
                    delta = x[:, j] - x[:, i]
                    a[:, i] += m[j] * delta / np.linalg.norm(delta) ** 3
        v += a * dt
        x += v * dt
    (frame,) = worker["positions"](steps=steps, dt=dt, stride=steps)
    np.testing.assert_allclose(frame, x.T.ravel(), rtol=1e-12)
