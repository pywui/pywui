"""`pywui.reports`: the errors kept for the developer of the app."""

import json
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pywui.reports import Report, Reports, capture, clear, saved
from pywui.testing import invoke


def _fail(message: str) -> None:
    raise ValueError(message)


def _log_a_failure(n: int) -> None:
    try:
        _fail(f"glass {n}")
    except ValueError:
        logging.getLogger("test-reports").exception("a command failed")


@pytest.fixture
def reports(tmp_path: Path) -> Reports:
    return Reports(
        dir=tmp_path / "reports",
        keep=3,
        app_config={"productName": "Water", "version": "1.2.0", "identifier": "a.b"},
    )


def test_errors_of_python(reports: Reports) -> None:
    logging.getLogger("test-reports").warning("before it")
    for n in range(5):  # the same place in the code: one report
        _log_a_failure(n)
    (report,) = saved()
    assert (report.kind, report.count) == ("python", 4)  # written at 1, 2, 4
    assert report.error == "ValueError: glass 3"
    assert "_fail(" in report.trace
    assert "WARNING test-reports: before it" in report.log
    assert (report.app, report.app_version) == ("Water", "1.2.0")
    assert all((report.python, report.system, report.pywui))

    # a new run adds to the count of the last one
    again = Reports(dir=reports.path, keep=3)
    _log_a_failure(5)
    assert [r.count for r in again.saved()] == [5]


def test_privacy_limits_and_page(
    reports: Reports, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = str(Path.home())
    capture(OSError(f"cannot open {home}/secret.txt"))
    assert "~/secret.txt" in saved()[0].error
    assert home not in (reports.path / f"{saved()[0].id}.json").read_text("utf-8")

    commands = reports.commands
    for n in range(6):
        body = {
            "message": f"TypeError{'x' * n}: no",
            "stack": f"at f{'x' * n} (a.js:1:2)",
        }
        invoke(commands, "reports:page", body)
    found = invoke(commands, "reports:list")
    assert len(found) == 3  # `keep`
    assert {r["kind"] for r in found} == {"page"}
    Report.model_validate(found[0])

    (reports.path / "broken.json").write_text("{", "utf-8")
    assert len(saved()) == 3
    invoke(commands, "reports:clear")
    assert saved() == []
    clear()

    # a disk that refuses: the app goes on
    def full(*_: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_text", full)
    capture(ValueError("lost"))


_APP = """
import faulthandler, logging, sys
from pywui.reports import Reports, saved
logging.basicConfig(format="APP %(message)s")
Reports(dir=sys.argv[1])
logging.warning("in the terminal")
if sys.argv[2] == "crash":
    faulthandler._sigsegv()
if sys.argv[2] == "thread":
    import threading
    thread = threading.Thread(target=lambda: 1 / 0)
    thread.start()
    thread.join()
if sys.argv[2] == "error":
    raise RuntimeError("the end")
print([(r.kind, r.error) for r in saved()])
"""


def test_crash_of_native_code(tmp_path: Path) -> None:
    def run(what: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            [sys.executable, "-c", _APP, str(tmp_path / "reports"), what],
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "PYTHONFAULTHANDLER": ""},
        )

    first = run("fine")
    assert "APP in the terminal" in first.stderr
    assert first.stdout.strip() == "[]"
    assert not list((tmp_path / "reports").iterdir())  # nothing is left behind

    assert run("crash").returncode != 0
    assert "crash" in run("fine").stdout
    assert run("error").returncode == 1
    assert "ZeroDivisionError" in run("thread").stdout
    kinds = sorted(
        json.loads(p.read_text("utf-8"))["kind"]
        for p in (tmp_path / "reports").glob("*.json")
    )
    assert kinds == ["crash", "python", "python"]
