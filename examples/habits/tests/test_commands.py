"""The app's commands, called the way the frontend calls them, without a window."""

from datetime import date

from habits.streaks import best_streak, current_streak, last_days
from pywui.testing import invoke as _invoke

TODAY = date(2026, 12, 27)


def test_streak_counts_consecutive_days():
    assert current_streak(["2026-12-27", "2026-12-26", "2026-12-25"], TODAY) == 3


def test_streak_alive_until_midnight():
    assert current_streak(["2026-12-26", "2026-12-25"], TODAY) == 2


def test_streak_broken_after_a_missed_day():
    assert current_streak(["2026-12-25"], TODAY) == 0


def test_best_streak_and_week():
    days = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-10", "2026-12-27"]
    assert best_streak(days) == 3
    assert last_days(days, TODAY) == [False] * 6 + [True]


class MemoryStore:
    """Stands in for the file store: keeps the values in a dict."""

    def __init__(self):
        self.data = {}

    def get(self, _app, _file, key):
        return self.data.get(key)

    def set(self, _app, _file, key, value):
        self.data[key] = value


def test_add_toggle_delete(commands, app_handle, monkeypatch):
    monkeypatch.setattr("habits.store", MemoryStore())

    def invoke(*args):
        return _invoke(*args, app_handle=app_handle)

    body = {"today": "2026-12-27"}
    invoke(commands, "add_habit", {"name": "  Read  "})
    [habit] = invoke(commands, "list_habits", body)
    assert habit["name"] == "Read" and habit["current"] == 0

    [habit] = invoke(commands, "toggle_day", {"id": habit["id"], "day": "2026-12-27", **body})
    assert habit["done_today"] and habit["current"] == 1

    [habit] = invoke(commands, "toggle_day", {"id": habit["id"], "day": "2026-12-27", **body})
    assert not habit["done_today"]

    assert invoke(commands, "delete_habit", {"id": habit["id"], **body}) == []
