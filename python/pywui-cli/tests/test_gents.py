"""The files of the typed client, and those that a page imported before 0.12.5."""

from pathlib import Path

import pytest
from pywui_cli import _gents


@pytest.fixture
def made(tmp_path: Path) -> Path:
    """What `gen_ts` of pywui-core writes."""
    folder = tmp_path / "made"
    folder.mkdir()
    (folder / "apiClient.ts").write_text(
        'import type { Commands } from "./_apiTypes.d.ts";\n', "utf-8"
    )
    (folder / "_apiTypes.d.ts").write_text("export type Text = string;\n", "utf-8")
    return folder


def test_a_new_project_has_only_the_new_names(made: Path, tmp_path: Path) -> None:
    out = tmp_path / "client"
    _gents._write_client(made, out)
    assert {p.name for p in out.iterdir()} == {"py.ts", "_pyTypes.d.ts"}
    assert '"./_pyTypes.d.ts"' in (out / "py.ts").read_text("utf-8")


def test_a_page_with_the_old_name_goes_on(made: Path, tmp_path: Path) -> None:
    out = tmp_path / "client"
    out.mkdir()
    (out / "apiClient.ts").write_text("old", "utf-8")
    (out / "_apiTypes.d.ts").write_text("old", "utf-8")
    _gents._write_client(made, out)
    assert 'export * from "./py";' in (out / "apiClient.ts").read_text("utf-8")
    types = (out / "_apiTypes.d.ts").read_text("utf-8")
    assert 'export * from "./_pyTypes";' in types
