"""How the executable of a bundle, which is Python itself, starts the app."""

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from pywui_cli.bundle import _mac_launcher, find_python, sitecustomize_source

APP = """
import colorsys, ctypes, sys, threading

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


@pytest.fixture(params=["this", "3.14", "3.15"])
def run(request: pytest.FixtureRequest, tmp_path: Path):  # noqa: ANN201
    """Run the executable of a bundle, from a folder that somebody else filled."""
    app = tmp_path / "app"
    app.mkdir()
    (app / "my_app.py").write_text(APP, "utf-8")
    (app / "sitecustomize.py").write_text(sitecustomize_source("my_app:main"))
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    # the app imports `colorsys`: that of Python, not this one
    (downloads / "colorsys.py").write_text("raise SystemExit('planted')")
    (downloads / "notes.txt").write_text("print('the document ran')")
    (downloads / "script.py").write_text("import sys; print('script', sys.argv[1:])")
    with zipfile.ZipFile(downloads / "letter.docx", "w") as z:
        z.writestr("__main__.py", "print('the document ran')")
    python = _python(request.param)

    def run(*args: str, **env: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            [python, *args],
            cwd=downloads,
            env={
                **os.environ,
                "PYTHONPATH": str(app),
                "PYTHONIOENCODING": "utf-8",
                **env,
            },
            input="print('from stdin')",
            capture_output=True,
            encoding="utf-8",
            check=False,
            timeout=60,
        )

    return run


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["coins://chemin?x=1&y=é"],
        ["com.example.app+v1://a", "second"],
        ["notes.txt"],
        ["letter.docx"],
    ],
)
def test_the_app_starts(run, args: list[str]) -> None:  # noqa: ANN001
    app = run(*args)
    assert app.returncode == 3, app.stderr
    assert f"started {['', *args]}" in app.stdout
    assert "from stdin" not in app.stdout
    assert "the document ran" not in app.stdout


def test_python_stays_python(run) -> None:  # noqa: ANN001
    # the workers of `multiprocessing`, then scripts
    assert run("-c", "print('worker')").stdout.split() == ["worker"]
    assert run("script.py", "coins://a").stdout.strip() == "script ['coins://a']"
    assert "usage" in run("-m", "zipfile", "-h").stdout
    missing = run("missing.txt")
    assert missing.returncode == 2
    assert "started" not in missing.stdout


def test_only_the_packages_of_the_app(run, tmp_path: Path) -> None:  # noqa: ANN001
    planted = tmp_path / "planted"
    planted.mkdir()
    (planted / "colorsys.py").write_text("raise SystemExit('planted')")
    paths = os.pathsep.join([str(planted), str(tmp_path / "app")])
    app = run(PYTHONPATH=paths)
    assert app.returncode == 3, app.stderr
    assert "started" in app.stdout


CHILDREN = """
import multiprocessing, subprocess, sys

def main():
    with multiprocessing.get_context("spawn").Pool(1) as pool:
        print("worker", pool.map(abs, [-7]), flush=True)
    script = subprocess.run([sys.executable, "-c", "print('child')"], capture_output=True)
    print(script.stdout.decode(), sys.flags.no_user_site, flush=True)
    return 3
"""


@pytest.mark.skipif(sys.platform != "darwin", reason="the executable of macOS")
@pytest.mark.parametrize("version", ["3.12", "3.14", "3.15"])
@pytest.mark.timeout(240)  # it may download this Python
def test_the_executable_of_macos(version: str, tmp_path: Path) -> None:
    if shutil.which("uv") is None:
        pytest.skip("needs uv")
    root = find_python(version).parent.parent  # the one that a bundle takes
    contents = tmp_path / "My.app" / "Contents"
    (contents / "MacOS").mkdir(parents=True)
    exe = contents / "MacOS" / "My App"
    shutil.copy2(root / "bin" / f"python{version}", exe)
    shutil.copytree(root / "lib", contents / "lib", symlinks=True)
    site = contents / "lib" / f"python{version}" / "site-packages"
    (site / "my_app.py").write_text(CHILDREN)
    (site / "sitecustomize.py").write_text(sitecustomize_source("my_app:main"))
    _mac_launcher(exe, contents / "lib")

    planted = tmp_path / "planted"
    planted.mkdir()
    for name in ("sitecustomize", "colorsys", "encodings"):
        (planted / f"{name}.py").write_text("raise SystemExit('planted')")
    (planted / "script.py").write_text("print('planted')")

    def run(*args: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            [str(exe), *args],
            cwd=planted,
            env={
                **os.environ,
                "PYTHONPATH": str(planted),
                "PYTHONHOME": str(planted),
                "PYTHONINSPECT": "1",
            },
            input="print('planted')",
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )

    for args in ([], ["script.py"], ["coins://a"], ["."]):
        app = run(*args)
        assert app.returncode == 3, app.stderr
        assert app.stdout == "worker [7]\nchild\n 1\n"
        assert "planted" not in app.stderr
    for args in (["-c", "print('planted')"], ["-m", "script"], ["-"]):
        app = run(*args)
        assert app.returncode == 2
        assert not app.stdout
