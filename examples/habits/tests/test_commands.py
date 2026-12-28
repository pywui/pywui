import habits
from pywui.store import Store
from pywui.testing import invoke


def test_add_toggle_delete(commands, app_handle, monkeypatch, tmp_path):
    monkeypatch.setattr(habits, "store", Store(base_dir=tmp_path))
    state = invoke(commands, "add_habit", {"name": "  Read "}, app_handle=app_handle)
    h = state["habits"][0]
    assert h["name"] == "Read" and not h["done_today"] and h["streak"] == 0

    state = invoke(commands, "toggle_today", {"id": h["id"]}, app_handle=app_handle)
    assert state["habits"][0]["done_today"] and state["habits"][0]["streak"] == 1

    state = invoke(commands, "toggle_today", {"id": h["id"]}, app_handle=app_handle)
    assert not state["habits"][0]["done_today"]

    state = invoke(commands, "delete_habit", {"id": h["id"]}, app_handle=app_handle)
    assert state["habits"] == []
