"""A build backend that takes the wheel from `built/`: see `pyproject.toml`."""

import shutil
import sys
from pathlib import Path


def build_wheel(
    wheel_directory: str,
    config_settings: object = None,  # noqa: ARG001
    metadata_directory: object = None,  # noqa: ARG001
) -> str:
    """PEP 517."""
    end = {"android": "x86_64", "ios": "iphonesimulator"}[sys.platform]
    (wheel,) = Path(__file__).with_name("built").glob(f"*_{end}.whl")
    shutil.copy2(wheel, wheel_directory)
    return wheel.name
