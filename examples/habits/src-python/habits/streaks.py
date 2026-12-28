"""Streak rules, pure functions (no pywui import)."""

from datetime import date, timedelta


def current_streak(days: set[date], today: date) -> int:
    """Consecutive days done, ending today, or yesterday if today is not done yet."""
    day = today if today in days else today - timedelta(days=1)
    n = 0
    while day in days:
        n += 1
        day -= timedelta(days=1)
    return n


def best_streak(days: set[date]) -> int:
    best = run = 0
    prev: date | None = None
    for d in sorted(days):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    return best


def last_days(days: set[date], today: date, n: int) -> list[bool]:
    """Done flags for the n days ending today, oldest first."""
    return [today - timedelta(days=i) in days for i in range(n - 1, -1, -1)]
