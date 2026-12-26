"""Fixtures of `pywui.testing`: run the tests with `uv run pywui test`."""

import pytest
from phone import commands as app_commands
from pywui import Commands

pytest_plugins = ["pywui.testing"]  # `app_handle` (a stand-in) and `e2e_run`


@pytest.fixture
def commands() -> Commands:
    """The app's commands, called without a window by `pywui.testing.invoke`."""
    return app_commands
