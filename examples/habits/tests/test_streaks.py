from datetime import date, timedelta

from habits.streaks import best_streak, current_streak, last_days

T = date(2026, 12, 28)


def d(n):
    return T - timedelta(days=n)


def test_current_counts_through_today():
    assert current_streak({T, d(1), d(2)}, T) == 3


def test_current_survives_until_end_of_today():
    assert current_streak({d(1), d(2)}, T) == 2


def test_current_broken():
    assert current_streak({d(2), d(3)}, T) == 0
    assert current_streak(set(), T) == 0


def test_best():
    assert best_streak({d(10), d(9), d(8), d(1)}) == 3
    assert best_streak(set()) == 0


def test_last_days():
    assert last_days({T, d(2)}, T, 3) == [True, False, True]
