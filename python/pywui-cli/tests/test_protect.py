"""`[tool.pywui] protect`: modules compiled to machine code."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from pywui_cli import protect

MODULE = '''
"""A docstring that must not be there."""
import inspect

def price(count: int) -> float:
    return count * 1.5

async def later(count: int) -> float:
    return price(count)

assert inspect.iscoroutinefunction(later) or sys.version_info < (3, 12)
'''.replace("import inspect", "import inspect, sys")


def _site(root: Path) -> Path:
    package = root / "my_app" / "services"
    package.mkdir(parents=True)
    (root / "my_app" / "__init__.py").write_text("")
    (package / "__init__.py").write_text("")
    (package / "price.py").write_text(MODULE)
    (package / "other.py").write_text("x = 1\n")
    return root


def test_find(tmp_path: Path) -> None:
    site = _site(tmp_path)
    assert list(protect.find(site, ["my_app.services.price"])) == [
        "my_app.services.price"
    ]
    assert sorted(protect.find(site, ["my_app.services.*"])) == [
        "my_app.services.other",
        "my_app.services.price",
    ]
    with pytest.raises(protect.ProtectError, match=r"no module `my_app\.nothing`"):
        protect.find(site, ["my_app.nothing"])
    with pytest.raises(protect.ProtectError, match=r"`my_app.services.\*` for all"):
        protect.find(site, ["my_app.services"])
    with pytest.raises(protect.ProtectError, match="does not start with a package"):
        protect.find(site, ["*"])


@pytest.mark.skipif(
    shutil.which("uv") is None
    or shutil.which("cc") is None
    or bool(os.environ.get("PYWUI_OFFLINE_TESTS")),
    reason="needs uv, a C compiler and the network",
)
@pytest.mark.timeout(240)  # it downloads Cython, and a compiler can be slow
def test_for_computer(tmp_path: Path) -> None:
    site = _site(tmp_path)
    python = Path(os.path.realpath(sys.executable))
    assert protect.for_computer(python, site, ["my_app.services.price"]) == [
        "my_app.services.price"
    ]
    package = site / "my_app" / "services"
    assert not (package / "price.py").exists()
    (library,) = package.glob("price.*")
    assert b"must not be there" not in library.read_bytes()
    # a float for an `int`: an annotation is not a check
    code = "from my_app.services import price; print(price.__file__, price.price(2.5))"
    answer = subprocess.run(
        [str(python), "-c", code],
        env={**os.environ, "PYTHONPATH": str(site)},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert answer == [str(library), "3.75"]


def test_a_bad_setting(tmp_path: Path) -> None:
    from pywui_cli.cli import CliError, load_project  # noqa: PLC0415

    (tmp_path / "app.toml").write_text("")
    (tmp_path / "pyproject.toml").write_text(
        '[tool.pywui]\napp = "a:main"\nprotect = "a.b"\n'
    )
    with pytest.raises(CliError, match="is a list"):
        load_project(tmp_path)
