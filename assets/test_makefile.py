import os
from pathlib import Path
import shutil
import subprocess


def test_zig_wasi_output_is_reused_and_rebuilt(tmp_path):
    assets = tmp_path / "assets"
    forth = tmp_path / "forth"
    assets.mkdir()
    (forth / "wasm").mkdir(parents=True)
    shutil.copy(Path(__file__).with_name("Makefile"), assets / "Makefile")
    for path in [
        forth / "6th.zig",
        forth / "build.zig",
        forth / "4th.32.fs",
        *(forth / "wasm" / name for name in (
            "wasi-command.mjs", "wasi-repl.mjs", "wasi-repl-mocha.mjs"
        )),
    ]:
        path.touch()

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    uvx = bin_dir / "uvx"
    uvx.write_text(
        "#!/bin/sh\n"
        "mkdir -p zig-out/web/wasi\n"
        "echo built >> builds\n"
        "echo wasm > zig-out/web/wasi/6th.wasm\n"
    )
    uvx.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}

    def build():
        subprocess.run(["make", "6th-wasi.wasm"], cwd=assets, env=env, check=True)

    build()
    output = forth / "zig-out/web/wasi/6th.wasm"
    assert (assets / "6th-wasi.wasm").read_text() == "wasm\n"
    assert (forth / "builds").read_text().splitlines() == ["built"]

    (assets / "6th-wasi.wasm").unlink()
    output.touch()
    build()
    assert (forth / "builds").read_text().splitlines() == ["built"]

    os.utime(output, (1, 1))
    build()
    assert (forth / "builds").read_text().splitlines() == ["built", "built"]
