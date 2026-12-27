# Tutorial: A Complete App

We will make **Coins**: you write what you spend, it shows the total of the month, and it makes a file for Excel. One project,
for your computer and your phone. About 30 minutes.

<video class="gif" src="/demo.mp4" autoplay loop muted playsinline disablepictureinpicture poster="/demo.jpg" style="width: 100%; border-radius: 12px"></video>

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and [Node.js](https://nodejs.org). The finished app is in
[`examples/coins`](https://github.com/pywui/pywui/tree/main/examples/coins).

## 1. Create the project

```sh
uvx pywui-cli new coins -m npm -t react-ts --identifier com.example.coins -y
cd coins
npm install
uv sync
uv run pywui dev
```

A window opens, with a small demo. Leave this terminal open: the app changes each time you save a file.

## 2. The Python code

Replace **all** of `src-python/coins/__init__.py` with:

```python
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
```

What to see in it:

- **A command** is a function with `@commands.command()`. The page can call it.
- **`body`** is what the page sends. Pydantic checks it: an expense without a name, or of 0, never reaches your code.
- **The money is in cents**, as whole numbers. `0.1 + 0.2` is not `0.3` for a computer.
- **`data_dir()`** is the folder of the app, on every system. `sqlite3` comes with Python.
- **`is_mobile()`** is the only line about the systems: a phone has no Downloads folder that all apps can write in, so it
  opens the *Share* sheet.

`device.share` needs its plugin. Add at the **end** of `src-python/coins/app.toml`:

```toml
[plugins.device]
```

## 3. The page

The new project has a sidebar on a computer, and tabs on a phone. Coins has two pages. In `src/shell.ts`, change the list:

```ts
export const pages = [
  { id: "home", title: "Month" },
  { id: "settings", title: "Export" },
];
```

(`id` also chooses the icon.) Then replace **all** of `src/App.tsx` with:

```tsx
import { useEffect, useState, type FormEvent } from "react";
import * as api from "./client/apiClient";
import { onPage, pages } from "./shell";

type Expense = { id: number; label: string; cents: number };

const money = new Intl.NumberFormat(undefined, { style: "currency", currency: "EUR" });

export default function App() {
  const [page, setPage] = useState("home");
  const [total, setTotal] = useState(0);
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [label, setLabel] = useState("");
  const [amount, setAmount] = useState("");
  const [message, setMessage] = useState("");

  async function refresh() {
    const month = await api.month();
    setTotal(month.total);
    setExpenses(month.expenses);
  }

  useEffect(() => onPage(setPage), []);
  useEffect(() => void refresh(), []);

  async function add(e: FormEvent) {
    e.preventDefault();
    const cents = Math.round(Number(amount.replace(",", ".")) * 100);
    try {
      await api.spend({ label: label.trim(), cents });
    } catch {
      return setMessage("Write what you bought, and an amount.");
    }
    setLabel("");
    setAmount("");
    setMessage("");
    refresh();
  }

  async function remove(id: number) {
    await api.forget({ id });
    refresh();
  }

  return (
    <div className="app">
      <nav>
        {pages.map((p) => (
          <a key={p.id} href={`#/${p.id}`} aria-current={page === p.id ? "page" : undefined}>
            <i className={`icon ${p.id}`} />
            {p.title}
          </a>
        ))}
      </nav>

      {page === "home" && (
        <main>
          <h1>{money.format(total / 100)}</h1>
          {expenses.length === 0 && <p className="empty">Nothing spent this month.</p>}
          <ul className="list">
            {expenses.map((expense) => (
              <li key={expense.id}>
                <span>{expense.label}</span>
                <span className="quiet">{money.format(expense.cents / 100)}</span>
                <button className="remove" aria-label={`Remove ${expense.label}`} onClick={() => remove(expense.id)} />
              </li>
            ))}
          </ul>
          <p role="status">{message}</p>
          <form className="composer" onSubmit={add}>
            <input value={label} onChange={(e) => setLabel(e.target.value)} placeholder="Coffee" aria-label="What" />
            <input value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="2.50" aria-label="Amount" inputMode="decimal" />
            <button>Add</button>
          </form>
        </main>
      )}

      {page === "settings" && (
        <main>
          <h1>Export</h1>
          <button onClick={async () => setMessage(`Saved: ${await api.saveFile()}`)}>Make a file for Excel</button>
          <p role="status">{message}</p>
        </main>
      )}
    </div>
  );
}
```

`src/client/apiClient.ts` is written by Pywui from your Python code: `api.spend` knows its arguments and their types. When Python
refuses something, the promise is rejected: that is the `catch`.

At the end of `src/index.css`, put the amounts next to the button that removes:

```css
/* the amount, next to the button that removes */
.list li > :first-child {
  flex: 1;
}
```

Save, and use it: add a coffee, close the window, start `pywui dev` again. The coffee is still there.

## 4. Test it

Replace `tests/test_commands.py` with:

```python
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
```

```sh
uv run pywui test
```

The tests call your commands as the page does, without a window.

## 5. On your phone

Install [Pywui Go](android-go.md) on an Android phone, then:

```sh
uv run pywui go
```

Scan the code. The same app opens, with tabs at the bottom. On a Mac, `uv run pywui ios dev` opens it in the iPhone simulator.

## 6. Make the files to share

For the computer that you use:

```sh
uv run pywui build
```

| On | In `target/bundle/` |
|---|---|
| macOS | `coins.app`, and `coins_0.1.0.dmg` (21 MB) |
| Windows | an installer, `-setup.exe` |
| Linux | an `.AppImage` and a `.deb` |

For Android, with [its tools](android-install.md):

```sh
uv run pywui android keystore      # your key, once: keep it
uv run pywui android build --apk   # 22 MB
```

You have only one computer? GitHub builds for the others. Make an empty repository on [GitHub](https://github.com/new), then, with its address:

```sh
uv run pywui ci --github      # writes the file that GitHub follows
git init -b main
git add -A
git commit -m "My first app"
git remote add origin https://github.com/YOU/coins.git
git push -u origin main
uv run pywui release 0.1.0    # the version 0.1.0, for every system
```

After some minutes, the files are in a draft, in the *Releases* page of the repository. More: [Release from GitHub or GitLab](ci.md).

## And now

- Your name, your icon: [Name, Icon, Colors](android-customize.md).
- Installed apps that update themselves: [Tutorial: Release](tutorial.md).
- A reminder in the evening: [Notifications](android-notifications.md).
