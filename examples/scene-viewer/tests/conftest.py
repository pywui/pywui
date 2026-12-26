"""Fixtures of `pywui.testing`: run the tests with `uv run pywui test`."""

import pytest
from pywui import Commands
from scene_viewer.api import commands as app_commands

pytest_plugins = ["pywui.testing"]


@pytest.fixture
def commands() -> Commands:
    return app_commands
