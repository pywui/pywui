"""Coins: what you spend, on your computer and on your phone."""

import csv
import sqlite3
from datetime import date

from pydantic import BaseModel, Field
from pywui import AppHandle, Commands, Manager, data_dir, device, is_mobile, run

commands = Commands()


def database() -> sqlite3.Connection:
    """One file, in the folder of the app. The table is made the first time."""
    db = sqlite3.connect(data_dir() / "coins.db")
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE IF NOT EXISTS expense"
        " (id INTEGER PRIMARY KEY, day TEXT, label TEXT, cents INTEGER)"
    )
    return db


class NewExpense(BaseModel):
    label: str = Field(min_length=1)
    cents: int = Field(gt=0)


class Expense(NewExpense):
    id: int
    day: str


class Month(BaseModel):
    """What the page shows."""

    total: int
    expenses: list[Expense]


@commands.command()
async def month() -> Month:
    """The expenses of this month, the last one first."""
    with database() as db:
        rows = db.execute(
            "SELECT * FROM expense WHERE day LIKE ? ORDER BY id DESC",
            [date.today().strftime("%Y-%m-%%")],
        ).fetchall()
    expenses = [Expense(**dict(row)) for row in rows]
    return Month(total=sum(e.cents for e in expenses), expenses=expenses)


@commands.command()
async def spend(body: NewExpense) -> None:
    """Add an expense, today."""
    with database() as db:
        db.execute(
            "INSERT INTO expense (day, label, cents) VALUES (?, ?, ?)",
            [date.today().isoformat(), body.label, body.cents],
        )


class ExpenseId(BaseModel):
    id: int


@commands.command()
async def forget(body: ExpenseId) -> None:
    """Remove an expense."""
    with database() as db:
        db.execute("DELETE FROM expense WHERE id = ?", [body.id])


@commands.command()
async def save_file(app_handle: AppHandle) -> str:
    """All the expenses in a file for Excel; returns its name."""
    folder = data_dir() if is_mobile() else Manager.path(app_handle).download_dir()
    path = folder / "coins.csv"
    with database() as db, path.open("w", newline="", encoding="utf-8-sig") as file:
        table = csv.writer(file)
        table.writerow(["Day", "Label", "Amount"])
        for row in db.execute("SELECT day, label, cents FROM expense ORDER BY id"):
            table.writerow([row["day"], row["label"], row["cents"] / 100])
    if is_mobile():
        await device.share(path=path)  # Gmail, Drive, Files...
    return path.name


def main() -> int:
    """Start the app."""
    return run(commands)
