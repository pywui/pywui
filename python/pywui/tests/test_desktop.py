"""Desktop runtime: windows, a second window, a menu and a tray icon.

These need a graphical session (they create real native objects, they do not run
the event loop). Run them with `PYWUI_DESKTOP_TESTS=1 uv run pytest tests/test_desktop.py`.
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from pywui.lib import builder_factory, context_factory
from pywui_core import WebviewUrl
from pywui_core.menu import Menu
from pywui_core.tray import TrayIcon
from pywui_core.webview import WebviewWindow, WebviewWindowBuilder

pytestmark = pytest.mark.skipif(
    os.environ.get("PYWUI_DESKTOP_TESTS") != "1",
    reason="set PYWUI_DESKTOP_TESTS=1 (needs a graphical session)",
)

_TAURI_DIR = Path(__file__).resolve().parents[3] / "tests" / "pywui-test"


@pytest.fixture(scope="module")
def app_handle() -> Iterator[object]:
    app = builder_factory().build(
        invoke_handler=None,
        context=context_factory(_TAURI_DIR),
    )
    yield app.handle()
    del app  # until then: its event loop ends with it


def test_main_window(app_handle: object) -> None:
    win = WebviewWindowBuilder.build(
        app_handle,  # pyright: ignore[reportArgumentType]
        "main-probe",
        WebviewUrl.External("https://example.com"),
        title="main probe",
    )
    assert isinstance(win, WebviewWindow)


def test_second_window_has_its_own_label(app_handle: object) -> None:
    win = WebviewWindowBuilder.build(
        app_handle,  # pyright: ignore[reportArgumentType]
        "second-probe",
        WebviewUrl.External("https://example.com"),
        title="second probe",
    )
    assert win.label() == "second-probe"


def test_menu_and_tray(app_handle: object) -> None:
    assert Menu(app_handle) is not None  # pyright: ignore[reportArgumentType]
    assert TrayIcon(app_handle) is not None  # pyright: ignore[reportArgumentType]
