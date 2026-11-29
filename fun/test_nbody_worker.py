import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np


def test_worker_messages():
    worker = SimpleNamespace()
    status = SimpleNamespace(textContent="")
    anim = Mock()
    document = Mock()
    document.querySelector.side_effect = [status, anim]
    document.createElement.return_value = SimpleNamespace(src="")
    pyworker = Mock(return_value=worker)
    pyscript = SimpleNamespace(PyWorker=pyworker, document=document)
    html = Path(__file__).with_name("nbody.html").read_text()

    with patch.dict(sys.modules, {"pyscript": pyscript}):
        exec(html.split('<script type="mpy">')[1].split("</script>")[0], {})

    config = json.loads(pyworker.call_args.kwargs["config"])
    assert config["sync_main_only"] is True
    messages = []
    polyscript = SimpleNamespace(xworker=SimpleNamespace(postMessage=messages.append))
    demo = SimpleNamespace(
        integrate=lambda: range(1234), frames=lambda xs: iter([b"png1", b"png2"])
    )
    with patch.dict(sys.modules, {"polyscript": polyscript, "nbody_demo": demo}):
        runpy.run_path(str(Path(__file__).with_name("nbody_worker.py")))

    assert messages == [
        "status:integrating\u2026",
        "frame:cG5nMQ==",
        "status:drawing frame 1\u2026",
        "frame:cG5nMg==",
        "status:drawing frame 2\u2026",
        "status:1,234 steps",
    ]
    with patch("asyncio.create_task", lambda coro: coro.close()):
        for data in messages:
            worker.onmessage(SimpleNamespace(data=data))
    worker.onmessage(SimpleNamespace(data="unrelated"))
    worker.onmessage(SimpleNamespace(data=None))
    assert status.textContent == "1,234 steps"


def test_frames():
    demo = runpy.run_path(str(Path(__file__).with_name("nbody_demo.py")))
    xs = demo["integrate"](steps=401)
    lines = [Mock() for _ in demo["m"]]
    ax = Mock()
    ax.plot.side_effect = [[line] for line in lines]
    fig = Mock()
    fig.add_subplot.return_value = ax
    fig.savefig.side_effect = lambda buf, format: buf.write(b"png")
    plt = SimpleNamespace(figure=Mock(return_value=fig), close=Mock())

    with patch.dict(sys.modules, {"matplotlib": SimpleNamespace(pyplot=plt)}):
        assert list(demo["frames"](xs)) == [b"png", b"png"]

    fig.add_subplot.assert_called_once_with(projection="3d")
    assert ax.plot.call_count == len(lines)
    for axis, label in enumerate("XYZ"):
        ax.set.assert_any_call(
            **{
                f"{label.lower()}lim3d": (xs[:, axis, :].min(), xs[:, axis, :].max()),
                f"{label.lower()}label": label,
            }
        )
    for i, line in enumerate(lines):
        np.testing.assert_array_equal(
            line.set_data_3d.call_args.args[0], xs[::200][:1, :, i].T
        )
    plt.close.assert_called_once_with(fig)
