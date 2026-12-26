"""Pick the precompiled extension module among the workspace apps."""

import os

os.environ.setdefault("_PYWUI_DIST", "pywui")

pytest_plugins = ["pywui.testing"]
