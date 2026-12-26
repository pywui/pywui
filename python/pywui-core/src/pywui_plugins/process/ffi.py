"""Original FFI interface module.

!!! warning
    All APIs under this module should not be considered stable.
    You should use the re-exported APIs under the top-level module.
"""

from types import ModuleType
from typing import TYPE_CHECKING

from pywui_core.plugin import Plugin

from pywui_plugins import (
    PLUGIN_PROCESS,
    _pywui_plugins_mod,  # pyright: ignore[reportPrivateUsage]
)

__all__ = ["init"]

if PLUGIN_PROCESS:
    _process_mod: ModuleType = _pywui_plugins_mod.process
else:
    raise ImportError(
        "Enable the `plugin-process` feature for `pywui` crate to use this plugin."
    )


if TYPE_CHECKING:

    def init() -> Plugin:
        """[tauri_plugin_process::init](https://docs.rs/tauri-plugin-process/latest/tauri_plugin_process/fn.init.html)"""
        ...

else:
    init = _process_mod.init
