"""habits: a habit tracker with streaks, for computers and phones (pywui)."""

import uuid
from datetime import date

from pydantic import BaseModel
from pywui import AppHandle, Commands, InvokeException, run
from pywui.store import Store

from .streaks import best_streak, current_streak, last_days

# finds app.toml next to this file
commands = Commands()
store = Store()  # habits.json in the data folder of the app (also on phones)
FILE = "habits.json"


def _load(app_handle: AppHandle) -> list[dict]:
    return store.get(app_handle, FILE, "habits") or []


def _save(app_handle: AppHandle, habits: list[dict]) -> None:
    store.set(app_handle, FILE, "habits", habits)


def _parse(day: str) -> date:
    try:
        return date.fromisoformat(day)
    except ValueError:
        raise InvokeException(f"Invalid date: {day}") from None


class Habit(BaseModel):
    id: str
    name: str
    current: int  # streak, in days
    best: int
    done_today: bool
    week: list[bool]  # last 7 days, oldest first, ending today


class Today(BaseModel):
    today: str  # YYYY-MM-DD, the local date of the device (sent by the page)


class NewHabit(BaseModel):
    name: str


class Toggle(BaseModel):
    id: str
    day: str  # YYYY-MM-DD
    today: str


class HabitId(BaseModel):
    id: str
    today: str


def _view(habit: dict, today: date) -> Habit:
    days = habit["checkins"]
    return Habit(
        id=habit["id"],
        name=habit["name"],
        current=current_streak(days, today),
        best=best_streak(days),
        done_today=today.isoformat() in days,
        week=last_days(days, today),
    )


def _views(habits: list[dict], today: str) -> list[Habit]:
    t = _parse(today)
    return [_view(h, t) for h in habits]


@commands.command()
async def list_habits(body: Today, app_handle: AppHandle) -> list[Habit]:
    return _views(_load(app_handle), body.today)


@commands.command()
async def add_habit(body: NewHabit, app_handle: AppHandle) -> None:
    name = body.name.strip()
    if not name:
        raise InvokeException("Give the habit a name.")
    habits = _load(app_handle)
    habits.append({"id": uuid.uuid4().hex, "name": name[:80], "checkins": []})
    _save(app_handle, habits)


@commands.command()
async def toggle_day(body: Toggle, app_handle: AppHandle) -> list[Habit]:
    """Mark or unmark a day (today or a past day to fix a forgotten check-in)."""
    day, today = _parse(body.day), _parse(body.today)
    if day > today:
        raise InvokeException("You can't check in the future.")
    habits = _load(app_handle)
    habit = next((h for h in habits if h["id"] == body.id), None)
    if habit is None:
        raise InvokeException("Habit not found.")
    key = day.isoformat()
    if key in habit["checkins"]:
        habit["checkins"].remove(key)
    else:
        habit["checkins"].append(key)
    _save(app_handle, habits)
    return _views(habits, body.today)


@commands.command()
async def delete_habit(body: HabitId, app_handle: AppHandle) -> list[Habit]:
    habits = [h for h in _load(app_handle) if h["id"] != body.id]
    _save(app_handle, habits)
    return _views(habits, body.today)


def main() -> int:
    return run(commands)
