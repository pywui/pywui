import coins
import pytest
from pywui import InvokeException
from pywui.testing import invoke


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    """Each test has its own empty database."""
    monkeypatch.setattr(coins, "data_dir", lambda: tmp_path)


def test_the_month(commands):
    invoke(commands, "spend", {"label": "Coffee", "cents": 250})
    invoke(commands, "spend", {"label": "Book", "cents": 1200})

    month = invoke(commands, "month")
    assert month["total"] == 1450
    assert [e["label"] for e in month["expenses"]] == ["Book", "Coffee"]

    invoke(commands, "forget", {"id": month["expenses"][0]["id"]})
    assert invoke(commands, "month")["total"] == 250


def test_an_amount_is_needed(commands):
    with pytest.raises(InvokeException):
        invoke(commands, "spend", {"label": "Coffee", "cents": 0})
