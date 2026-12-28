"""habits: a habit tracker with streaks, for desktop and mobile."""

import uuid
from datetime import date

from pydantic import BaseModel
from pywui import AppHandle, Commands, InvokeException, run
from pywui.store import Store

from .streaks import best_streak, current_streak, last_days

commands = Commands()
store = Store()  # a small file in the data folder of the app
FILE, KEY = "habits.json", "habits"
HISTORY = 28


class Stored(BaseModel):
    id: str
    name: str
    days: list[date] = []


class Habit(BaseModel):
    id: str
    name: str
    done_today: bool
    streak: int
    best: int
    total: int
    history: list[bool]  # the last 28 days, oldest first


class Habits(BaseModel):
    today: date
    habits: list[Habit]


def _load(app_handle: AppHandle) -> list[Stored]:
    return [Stored(**h) for h in store.get(app_handle, FILE, KEY) or []]


def _save(app_handle: AppHandle, items: list[Stored]) -> None:
    store.set(app_handle, FILE, KEY, [h.model_dump(mode="json") for h in items])


def _view(items: list[Stored]) -> Habits:
    today = date.today()
    out = []
    for h in items:
        days = set(h.days)
        out.append(
            Habit(
                id=h.id,
                name=h.name,
                done_today=today in days,
                streak=current_streak(days, today),
                best=best_streak(days),
                total=len(days),
                history=last_days(days, today, HISTORY),
            )
        )
    return Habits(today=today, habits=out)


@commands.command()
async def list_habits(app_handle: AppHandle) -> Habits:
    return _view(_load(app_handle))


class NewHabit(BaseModel):
    name: str


@commands.command()
async def add_habit(body: NewHabit, app_handle: AppHandle) -> Habits:
    name = body.name.strip()
    if not name:
        raise InvokeException("A habit needs a name.")
    items = _load(app_handle)
    items.append(Stored(id=uuid.uuid4().hex, name=name[:60]))
    _save(app_handle, items)
    return _view(items)


class HabitId(BaseModel):
    id: str


@commands.command()
async def toggle_today(body: HabitId, app_handle: AppHandle) -> Habits:
    """Check or uncheck a habit for today."""
    items = _load(app_handle)
    today = date.today()
    for h in items:
        if h.id == body.id:
            h.days = [d for d in h.days if d != today] if today in h.days else [*h.days, today]
    _save(app_handle, items)
    return _view(items)


@commands.command()
async def delete_habit(body: HabitId, app_handle: AppHandle) -> Habits:
    items = [h for h in _load(app_handle) if h.id != body.id]
    _save(app_handle, items)
    return _view(items)


def main() -> int:
    return run(commands)
