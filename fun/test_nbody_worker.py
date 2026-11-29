import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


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
