"""How the executable of a bundle starts the app."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from pywui_cli.bundle import sitecustomize_source

APP = """
import ctypes, sys, threading

def main():
    # a native module needs an initialized Python: not the case in `sitecustomize`, since 3.15
    assert ctypes.pythonapi.Py_IsInitialized()
    threading.Thread(target=print, args=("thread",)).start()
    print("started", sys.argv, flush=True)
    return 3
"""


def _python(version: str) -> str:
    uv = shutil.which("uv")
    if version == "this" or uv is None:
        return sys.executable
    found = subprocess.run(
        [uv, "python", "find", version], capture_output=True, text=True, check=False
    )
    if found.returncode != 0:
        pytest.skip(f"needs Python {version}")
    return found.stdout.strip()


@pytest.mark.parametrize("version", ["this", "3.14", "3.15"])
def test_the_app_starts_without_arguments(tmp_path: Path, version: str) -> None:
    (tmp_path / "my_app.py").write_text(APP)
    (tmp_path / "sitecustomize.py").write_text(sitecustomize_source("my_app:main"))
    env = {**os.environ, "PYTHONPATH": str(tmp_path)}

    def run(*args: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            [_python(version), *args],
            env=env,
            input="print('from stdin')",
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )

    app = run()
    assert app.returncode == 3, app.stderr
    assert "started ['']" in app.stdout
    assert "from stdin" not in app.stdout
    # the workers of `multiprocessing`, and the scripts
    worker = run("-c", "print('worker')")
    assert worker.stdout.split() == ["worker"]
