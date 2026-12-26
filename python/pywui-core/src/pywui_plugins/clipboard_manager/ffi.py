"""Original FFI interface module.

!!! warning
    All APIs under this module should not be considered stable.
    You should use the re-exported APIs under the top-level module.
"""

from types import ModuleType
from typing import TYPE_CHECKING

from pywui_core.plugin import Plugin

from pywui_plugins import (
    PLUGIN_CLIPBOARD_MANAGER,
    _pywui_plugins_mod,  # pyright: ignore[reportPrivateUsage]
)

__all__ = [
    "init",
]

if PLUGIN_CLIPBOARD_MANAGER:
    _clipboard_manager_mod: ModuleType = _pywui_plugins_mod.clipboard_manager
else:
    raise ImportError(
        "Enable the `plugin-clipboard-manager` feature for `pywui` crate to use this plugin."
    )


if TYPE_CHECKING:

    def init() -> Plugin:
        """[tauri_plugin_clipboard_manager::init](https://docs.rs/tauri-plugin-clipboard-manager/latest/tauri_plugin_clipboard_manager/fn.init.html)"""
        ...

else:
    init = _clipboard_manager_mod.init
