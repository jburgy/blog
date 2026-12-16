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
    img = SimpleNamespace(src="", hidden=True)
    play_button, pause_button, rewind_button = [
        SimpleNamespace(disabled=True) for _ in range(3)
    ]
    seek = SimpleNamespace(value="0", max="0", disabled=True)
    document = Mock()
    document.querySelector.side_effect = [
        status,
        img,
        play_button,
        pause_button,
        rewind_button,
        seek,
    ]
    handlers = {}

    def when(event, selector):
        def register(handler):
            handlers[selector] = handler
            return handler

        return register

    pyworker = Mock(return_value=worker)
    pyscript = SimpleNamespace(PyWorker=pyworker, document=document, when=when)
    html = Path(__file__).with_name("nbody.html").read_text()

    with patch.dict(sys.modules, {"pyscript": pyscript}):
        exec(html.split('<script type="mpy">')[1].split("</script>")[0], {})

    config = json.loads(pyworker.call_args.kwargs["config"])
    assert config["sync_main_only"] is True
    messages = []
    polyscript = SimpleNamespace(xworker=SimpleNamespace(postMessage=messages.append))
    demo = SimpleNamespace(
        FRAME_STRIDE=200,
        integrate=lambda: range(400),
        frames=lambda xs: iter([b"png1", b"png2"]),
    )
    with patch.dict(sys.modules, {"polyscript": polyscript, "nbody_demo": demo}):
        runpy.run_path(str(Path(__file__).with_name("nbody_worker.py")))

    assert messages == [
        "status:integrating\u2026",
        "frames:2",
        "frame:cG5nMQ==",
        "status:drawing frame 1\u2026",
        "frame:cG5nMg==",
        "status:drawing frame 2\u2026",
        "ready",
        "status:400 steps",
    ]
    with patch("asyncio.create_task", lambda coro: coro.close()):
        for data in messages[:5]:
            worker.onmessage(SimpleNamespace(data=data))
        assert img.src == "data:image/png;base64,cG5nMg=="
        assert seek.value == "1"
        assert seek.max == "1"
        assert play_button.disabled
        assert pause_button.disabled
        handlers["#nbody-rewind"](None)
        for data in messages[5:]:
            worker.onmessage(SimpleNamespace(data=data))
    worker.onmessage(SimpleNamespace(data="unrelated"))
    worker.onmessage(SimpleNamespace(data=None))
    assert status.textContent == "400 steps"
    assert img.src == "data:image/png;base64,cG5nMQ=="
    assert not img.hidden
    assert not rewind_button.disabled
    assert not seek.disabled
    assert seek.max == "1"
    assert not play_button.disabled
    assert pause_button.disabled

    handlers["#nbody-pause"](None)
    assert not play_button.disabled
    assert pause_button.disabled
    seek.value = "1"
    handlers["#nbody-seek"](None)
    assert img.src == "data:image/png;base64,cG5nMg=="
    handlers["#nbody-rewind"](None)
    assert seek.value == "0"
    assert img.src == "data:image/png;base64,cG5nMQ=="
    handlers["#nbody-play"](None)
    assert play_button.disabled
    assert not pause_button.disabled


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
