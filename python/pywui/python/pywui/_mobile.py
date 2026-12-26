"""`[plugins.device]`, `[plugins.location]`... of `app.toml`. Not a public API.

They have no command for the page: Python uses the module `pywui.<name>`. The table
adds the Kotlin side to the Android app, with its permissions (`_plugins/*/android`).
"""

from typing import Any


class Enabled:
    """What an entry point of `pywui.plugins` returns."""

    def __init__(self, **_config: Any) -> None:
        """The configuration is read by `pywui android`."""

    def install(self, _commands: Any) -> None:
        """Nothing to add."""
