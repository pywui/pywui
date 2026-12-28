import pytest
from habits import commands as app_commands

pytest_plugins = ["pywui.testing"]


@pytest.fixture
def commands():
    return app_commands
