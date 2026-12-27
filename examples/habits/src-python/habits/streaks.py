"""Streak rules. Pure functions: no pywui, easy to test."""

from datetime import date, timedelta


def _days(checkins: list[str]) -> set[date]:
    return {date.fromisoformat(d) for d in checkins}


def current_streak(checkins: list[str], today: date) -> int:
    """Consecutive days ending today. If today is not done yet, the streak is
    still alive when yesterday was done (you have until midnight)."""
    days = _days(checkins)
    day = today if today in days else today - timedelta(days=1)
    n = 0
    while day in days:
        n += 1
        day -= timedelta(days=1)
    return n


def best_streak(checkins: list[str]) -> int:
    best = run = 0
    previous: date | None = None
    for day in sorted(_days(checkins)):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return best


def last_days(checkins: list[str], today: date, count: int = 7) -> list[bool]:
    """Done or not for the last `count` days, oldest first, ending today."""
    days = _days(checkins)
    return [today - timedelta(days=i) in days for i in reversed(range(count))]
