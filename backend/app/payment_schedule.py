"""UTC recurrence rules for scheduled simulated payments."""
from calendar import monthrange
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

Cadence = Literal["once", "daily", "weekly", "monthly", "yearly", "custom_days"]


def occurrence_at(
    first_due: datetime,
    cadence: Cadence,
    index: int,
    *,
    interval_days: int | None = None,
) -> datetime | None:
    """Return the indexed occurrence. Calendar recurrences retain the original UTC day."""
    if first_due.utcoffset() is None or first_due.microsecond:
        raise ValueError("Use a timezone-aware schedule with whole-second precision.")
    if type(index) is not int or index < 0:
        raise ValueError("Occurrence index must be a nonnegative integer.")
    if cadence == "custom_days":
        if type(interval_days) is not int or not 1 <= interval_days <= 366:
            raise ValueError("Custom intervals must be between 1 and 366 days.")
    elif interval_days is not None:
        raise ValueError("Only custom schedules accept an interval.")

    start = first_due.astimezone(timezone.utc)
    if cadence == "once":
        return start if index == 0 else None
    if cadence in ("daily", "weekly", "custom_days"):
        days = {"daily": 1, "weekly": 7, "custom_days": interval_days}[cadence]
        return start + timedelta(days=days * index)
    if cadence in ("monthly", "yearly"):
        step = 1 if cadence == "monthly" else 12
        year, month_offset = divmod(start.year * 12 + start.month - 1 + step * index, 12)
        month = month_offset + 1
        day = min(start.day, monthrange(year, month)[1])
        return start.replace(year=year, month=month, day=day)
    raise ValueError("Unsupported payment cadence.")


def execution_key(schedule_id: UUID, due_at: datetime) -> str:
    """Build a stable per-occurrence key for the existing payment idempotency path."""
    if due_at.utcoffset() is None or due_at.microsecond:
        raise ValueError("Use a timezone-aware due date with whole-second precision.")
    return f"scheduled:{schedule_id}:{int(due_at.timestamp())}"
