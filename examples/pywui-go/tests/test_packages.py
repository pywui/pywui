"""The packages that the phone chooses itself. `uv run pytest`."""

import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any

import pytest
from packaging.specifiers import SpecifierSet
from packaging.tags import Tag
from pywui_go import packages
from pywui_go.client import GoError

INDEX = "https://index.example/"


def _wheel(requires: str = "") -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("x-1.dist-info/METADATA", f"Name: x\n{requires}\nbody")
    return out.getvalue()


@pytest.fixture
def web(monkeypatch: pytest.MonkeyPatch) -> dict[str, bytes]:
    """The pages that exist."""
    pages: dict[str, bytes] = {}

    class NotFoundError(OSError):
        code = 404

    def get(url: str, _headers: Any = None) -> bytes:
        if url not in pages:
            raise NotFoundError
        return pages[url]

    monkeypatch.setattr(packages, "get", get)
    platform = "android_24_arm64_v8a"
    tags = [Tag("cp314", "cp314", platform), Tag("py3", "none", "any")]
    monkeypatch.setattr(packages, "sys_tags", lambda: iter(tags))
    return pages


def _on_pypi(web: dict[str, bytes], package: str, files: dict[str, bytes]) -> None:
    web[f"{packages.PYPI}{package}/"] = json.dumps(
        {
            "files": [
                {
                    "filename": n,
                    "url": f"https://f.example/{n}",
                    "hashes": {"sha256": hashlib.sha256(c).hexdigest()},
                }
                for n, c in files.items()
            ]
        }
    ).encode()
    web.update({f"https://f.example/{n}": c for n, c in files.items()})


def test_what_a_wheel_requires_comes_too(web: dict[str, bytes], tmp_path: Path) -> None:
    site = tmp_path / "site"
    (site / "pywui-0.16.0.dist-info").mkdir(parents=True)
    needs = 'Requires-Dist: lib (==2)\nRequires-Dist: never; sys_platform == "win32"\nRequires-Dist: more; extra == "x"'
    built = _wheel(needs)
    name = "big_one-3-2-cp314-cp314-android_24_arm64_v8a.whl"
    digest = hashlib.sha256(built).hexdigest()
    web[f"{INDEX}big-one/"] = (
        f'<a href="../f/{name}#sha256={digest}" data-requires-python="&gt;=3.10">{name}</a>'.encode()
    )
    web[f"{INDEX}f/{name}"] = built
    # a newer one, but only for computers
    _on_pypi(web, "big-one", {"big_one-9-cp314-cp314-manylinux_2_28_x86_64.whl": b""})
    _on_pypi(
        web, "lib", {"lib-2-py3-none-any.whl": _wheel(), "lib-3-py3-none-any.whl": b""}
    )
    packages.install(["Big_One>=1", "pywui>=0.12"], [INDEX], tmp_path / "out", site)
    assert (tmp_path / "out" / "x-1.dist-info" / "METADATA").is_file()


@pytest.mark.parametrize(
    ("need", "message"),
    [
        ("nothing", "does not exist for this phone"),
        ("pywui>=9", "Pywui Go has pywui 0.16.0"),
        ("a b c", "not the name"),
    ],
)
def test_what_goes_wrong_is_said(
    web: dict[str, bytes], tmp_path: Path, need: str, message: str
) -> None:
    assert not web
    (tmp_path / "pywui-0.16.0.dist-info").mkdir()
    with pytest.raises(GoError, match=message):
        packages.install([need], [], tmp_path / "out", tmp_path)


def test_another_file_is_refused(web: dict[str, bytes], tmp_path: Path) -> None:
    _on_pypi(web, "a", {"a-1-py3-none-any.whl": _wheel()})
    web["https://f.example/a-1-py3-none-any.whl"] = _wheel("Changed: yes")
    with pytest.raises(GoError, match="not the file"):
        packages.install(["a"], [], tmp_path / "out", tmp_path)


def test_the_newest_that_fits() -> None:
    def wheel(name: str, python: str = "") -> packages.Wheel:
        return packages.Wheel(name, "", "x", python)

    all_ = [
        wheel("a-1-py3-none-any.whl"),
        wheel("a-2-py3-none-any.whl"),
        wheel("a-3-py3-none-any.whl", "<3"),
        wheel("a-4rc1-py3-none-any.whl"),
        wheel("bad.whl"),
    ]
    assert packages.best(all_, SpecifierSet()) == all_[1]
    assert packages.best(all_, SpecifierSet("<2")) == all_[0]
    assert packages.best(all_, SpecifierSet(">9")) is None
