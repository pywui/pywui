"""`files`, on a computer: the copy, the names, and what `show` refuses."""

import asyncio
import urllib.request
from pathlib import Path

import pytest
from pywui import files


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    downloads = tmp_path / "Downloads"
    monkeypatch.setattr(files, "_folder", lambda: downloads)
    return downloads


def test_a_file_never_replaces_another(tmp_path: Path, folder: Path) -> None:
    source = tmp_path / "report.pdf"
    for text in ("one", "two", "three"):
        source.write_text(text, "utf-8")
        saved = Path(asyncio.run(files.save(source, "May.pdf")))
        assert saved.read_text("utf-8") == text
    assert sorted(p.name for p in folder.iterdir()) == [
        "May (1).pdf",
        "May (2).pdf",
        "May.pdf",
    ]
    assert Path(asyncio.run(files.save(source))).name == "report.pdf"
    assert source.is_file()


@pytest.mark.parametrize("name", ["../May.pdf", "a/b.pdf", "a\\b.pdf", "..", "/etc/x"])
def test_a_name_has_no_folder(tmp_path: Path, folder: Path, name: str) -> None:
    with pytest.raises(ValueError, match="without folder"):
        asyncio.run(files.save(tmp_path / "x", name))
    assert not folder.exists()


def test_a_missing_file_leaves_nothing(tmp_path: Path, folder: Path) -> None:
    with pytest.raises(FileNotFoundError):
        asyncio.run(files.save(tmp_path / "none.pdf"))
    assert list(folder.iterdir()) == []


def test_only_saved_files_are_shown(tmp_path: Path, folder: Path) -> None:
    folder.mkdir()
    secret = tmp_path / "secret.txt"
    secret.write_text("x", "utf-8")
    for path in (str(secret), "../secret.txt", str(folder)):
        with pytest.raises(ValueError, match="not a file of"):
            asyncio.run(files.show(path))
    with pytest.raises(FileNotFoundError):
        asyncio.run(files.show(str(folder / "removed.pdf")))


def test_a_kind_is_checked() -> None:
    with pytest.raises(ValueError, match="any, image, video, not 'pdf'"):
        asyncio.run(files.pick("pdf"))  # pyright: ignore[reportArgumentType]


def test_an_address_for_the_page(tmp_path: Path) -> None:
    clip = tmp_path / "a clip.mp4"
    clip.write_bytes(b"0123")
    url = files.page_url(clip)
    assert files.page_url(str(clip)) == url
    with urllib.request.urlopen(url) as answer:
        assert (answer.read(), answer.headers["Content-Type"]) == (b"0123", "video/mp4")
    with pytest.raises(FileNotFoundError):
        files.page_url(tmp_path / "none.mp4")
