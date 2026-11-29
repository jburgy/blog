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
    document.createRange.return_value.createContextualFragment.side_effect = (
        lambda html: html
    )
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
        integrate=lambda: range(1234), animate=lambda xs: "<script>player</script>"
    )
    with patch.dict(sys.modules, {"polyscript": polyscript, "nbody_demo": demo}):
        runpy.run_path(str(Path(__file__).with_name("nbody_worker.py")))

    assert messages == [
        "status:integrating\u2026",
        "status:drawing\u2026",
        "html:<script>player</script>",
        "status:1,234 steps",
    ]
    for data in messages[:2]:
        worker.onmessage(SimpleNamespace(data=data))
        assert status.textContent == data[7:]
    worker.onmessage(SimpleNamespace(data=messages[2]))
    worker.onmessage(SimpleNamespace(data=messages[3]))
    worker.onmessage(SimpleNamespace(data="unrelated"))
    worker.onmessage(SimpleNamespace(data=None))
    assert status.textContent == "1,234 steps"
    anim.replaceChildren.assert_called_once_with()
    anim.appendChild.assert_called_once_with("<script>player</script>")


def test_animation():
    demo = runpy.run_path(str(Path(__file__).with_name("nbody_demo.py")))
    xs = demo["integrate"](steps=201)
    lines = [Mock() for _ in demo["m"]]
    ax = Mock()
    ax.plot.side_effect = [[line] for line in lines]
    fig = Mock()
    fig.add_subplot.return_value = ax
    plt = SimpleNamespace(figure=Mock(return_value=fig), close=Mock(), rcParams={})
    animation = SimpleNamespace(FuncAnimation=Mock())
    animation.FuncAnimation.return_value.to_jshtml.return_value = "<div>animation</div>"

    with patch.dict(
        sys.modules, {"matplotlib": SimpleNamespace(animation=animation, pyplot=plt)}
    ):
        assert demo["animate"](xs) == "<div>animation</div>"

    assert plt.rcParams["animation.html"] == "jshtml"
    fig.add_subplot.assert_called_once_with(projection="3d")
    assert ax.plot.call_count == len(lines)
    for axis, label in enumerate("XYZ"):
        ax.set.assert_any_call(
            **{
                f"{label.lower()}lim3d": (xs[:, axis, :].min(), xs[:, axis, :].max()),
                f"{label.lower()}label": label,
            }
        )
    kwargs = animation.FuncAnimation.call_args.kwargs
    assert kwargs["fig"] is fig
    assert kwargs["frames"] == 2
    assert kwargs["interval"] == 30
    assert kwargs["func"](2, *kwargs["fargs"]) == lines
    for i, line in enumerate(lines):
        np.testing.assert_array_equal(
            line.set_data_3d.call_args.args[0], xs[::100][:2, :, i].T
        )
    plt.close.assert_called_once_with()
