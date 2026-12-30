"""`pywui startup`: the slow imports, and what the user reads."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from pywui_cli import startup
from pywui_cli.startup import report, slow_imports

TEXT = """\
import time: self [us] | cumulative | imported package
import time:      1000 |     300000 | pandas
Traceback, or what the app prints
import time:    100000 |     100000 |     numpy.core
import time:      1000 |     101000 |   numpy
import time:      1000 |     200000 |     cv2
import time:      1000 |     201000 |   my_app.vision
import time:       100 |        100 |   json
import time:      1000 |     303000 | my_app
"""


def test_slow_imports() -> None:
    # pandas is not imported by the app, json is fast
    assert slow_imports(TEXT, "my_app") == [
        ("cv2", 200.0, "my_app.vision"),
        ("numpy", 101.0, "my_app"),
    ]


def test_report() -> None:
    marks = {"python": 30.0, "pywui": 200.0, "app": 500.0, "window": 700.0}
    text = report(marks, [("cv2", 200.0, "my_app.vision")])
    assert "import the app       300 ms" in text
    assert "total                700 ms" in text
    assert "the page did not answer" in text
    assert "cv2                200 ms  in my_app.vision" in text
    text = report({**marks, "page": 800.0, "drawn": 900.0}, [])
    assert "total                900 ms" in text
    assert "No slow import" in text
    text = report({**marks, "page": 693.0, "drawn": 760.0}, [])  # Windows
    assert "-" not in text
    assert "total                760 ms" in text


def test_a_real_import(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """What Python really prints, for an app of two modules and a slow package."""
    (tmp_path / "pywui").mkdir()
    (tmp_path / "pywui" / "__init__.py").touch()
    (tmp_path / "pywui" / "lib.py").touch()
    (tmp_path / "my_app").mkdir()
    (tmp_path / "my_app" / "__init__.py").write_text("from my_app import stats")
    (tmp_path / "my_app" / "stats.py").write_text("import slow_one")
    (tmp_path / "slow_one.py").write_text("import time; time.sleep(0.1)")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    project = cast("Any", SimpleNamespace(app="my_app:main", root=tmp_path))
    found = slow_imports(startup._imports(project), "my_app")
    assert [(name, where) for name, _, where in found] == [("slow_one", "my_app.stats")]

    (tmp_path / "slow_one.py").write_text("raise ValueError('broken')")
    with pytest.raises(startup.StartupError, match="broken"):
        startup._imports(project)
