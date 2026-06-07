"""Date helpers for weekly meal-prep scheduling."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional


def week_start(d: date | None = None) -> date:
    """Monday of the ISO week containing *d* (defaults to today)."""
    d = d or date.today()
    return d - timedelta(days=d.weekday())


def week_end(d: date | None = None) -> date:
    """Sunday of the ISO week containing *d*."""
    return week_start(d) + timedelta(days=6)


def next_weekday(target_weekday: int, from_date: date | None = None) -> date:
    """Return the next occurrence of *target_weekday* (0=Mon … 6=Sun)."""
    d = from_date or date.today()
    days_ahead = (target_weekday - d.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    return d + timedelta(days=days_ahead)


def parse_date(value: str | date | datetime | None) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def days_until(target: date) -> int:
    return (target - date.today()).days


def is_past(d: date) -> bool:
    return d < date.today()


WEEKDAY_NAMES = {0: "Monday", 1: "Tuesday", 2: "Wednesday",
                 3: "Thursday", 4: "Friday", 5: "Saturday", 6: "Sunday"}


def weekday_name(d: date) -> str:
    return WEEKDAY_NAMES[d.weekday()]
